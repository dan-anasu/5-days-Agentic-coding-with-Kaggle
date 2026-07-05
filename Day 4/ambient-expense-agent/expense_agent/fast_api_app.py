# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import base64
import json
import logging
from typing import Any
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Request, HTTPException

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from expense_agent.agent import root_agent

# Initialize logging using standard Python logging library for console output
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("ambient-expense-agent")

app = FastAPI(
    title="ambient-expense-agent",
    description="Local web service that accepts Pub/Sub trigger messages and drives the expense-approval workflow."
)

session_service = InMemorySessionService()
runner = Runner(
    agent=root_agent,
    session_service=session_service,
    app_name="expense_agent",
    auto_create_session=True
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy"}


@app.post("/")
async def handle_pubsub_event(request: Request) -> dict[str, Any]:
    """Accepts a Pub/Sub trigger message and feeds it into the workflow."""
    try:
        payload = await request.json()
    except Exception as e:
        logger.error(f"Failed to parse request JSON: {e}")
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    logger.info(f"Received Pub/Sub payload: {payload}")

    message = payload.get("message")
    subscription = payload.get("subscription")

    if not message or not isinstance(message, dict):
        raise HTTPException(status_code=400, detail="Missing or invalid 'message' field")

    if not subscription or not isinstance(subscription, str):
        raise HTTPException(status_code=400, detail="Missing or invalid 'subscription' field")

    # 1. Normalize the subscription path to keep session records readable
    # Example: "projects/my-project/subscriptions/my-sub" -> "my-sub"
    normalized_sub = subscription.split("/")[-1]
    message_id = message.get("messageId", "default-id")
    
    # Session ID is built using the normalized subscription name and message ID to group / make readable
    session_id = f"{normalized_sub}-{message_id}"

    pubsub_data = message.get("data")
    if pubsub_data is None:
        raise HTTPException(status_code=400, detail="Missing 'data' field in Pub/Sub message")

    # Construct the user message
    user_message = types.Content(
        role="user",
        parts=[types.Part.from_text(text=json.dumps({"data": pubsub_data}))]
    )

    logger.info(f"Feeding event into workflow. Session ID: {session_id}, Subscription: {normalized_sub}")

    try:
        events = []
        async for event in runner.run_async(
            new_message=user_message,
            user_id="pubsub_trigger",
            session_id=session_id
        ):
            events.append(event)
            if event.output is not None:
                logger.info(f"[Workflow Output] Node event: {event.output}")
            if event.content is not None:
                logger.info(f"[Workflow Content] UI output: {event.content}")

        # Retrieve the session to check for any pending interrupts
        session = await session_service.get_session(
            user_id="pubsub_trigger",
            app_name="expense_agent",
            session_id=session_id
        )

        is_paused = False
        last_fc = None
        for event in session.events:
            fcs = event.get_function_calls()
            if fcs:
                for fc in fcs:
                    if fc.name == "adk_request_input" and fc.id == "decision":
                        is_paused = True
                        last_fc = fc
                        break
            if is_paused:
                break

        if is_paused:
            logger.info(f"Workflow paused at human approval step for session: {session_id}")
            return {
                "status": "PAUSED",
                "session_id": session_id,
                "subscription": normalized_sub,
                "detail": "Workflow paused waiting for human approval decision.",
                "message": last_fc.args.get("message") if last_fc else ""
            }

        # Otherwise it completed successfully (auto-approved)
        # Find the final outcome event
        final_outcome = None
        for event in reversed(events):
            if event.output is not None and event.node_info is not None and "record_outcome" in getattr(event.node_info, "path", ""):
                final_outcome = event.output
                break

        return {
            "status": "COMPLETED",
            "session_id": session_id,
            "subscription": normalized_sub,
            "detail": "Workflow completed successfully without requiring human approval.",
            "outcome": final_outcome
        }

    except Exception as e:
        logger.error(f"Error during workflow execution: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
