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

import os
import json
import asyncio
from typing import Any
from dotenv import load_dotenv

load_dotenv()

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from expense_agent.agent import root_agent


def serialize_output(output: Any) -> str:
    """Helper to convert Pydantic objects or dicts to JSON string safely."""
    if hasattr(output, "model_dump"):
        return json.dumps(output.model_dump())
    if hasattr(output, "dict"):
        return json.dumps(output.dict())
    try:
        return json.dumps(output)
    except Exception:
        return str(output)


async def run_scenario(case_id: str, prompt_text: str) -> dict:
    session_service = InMemorySessionService()
    session = await session_service.create_session(user_id="eval_user", app_name="expense_agent")

    # Construct the runner with auto_create_session=True
    runner = Runner(
        agent=root_agent,
        session_service=session_service,
        app_name="expense_agent",
        auto_create_session=True
    )

    user_msg = types.Content(
        role="user",
        parts=[types.Part.from_text(text=prompt_text)]
    )

    print(f"[{case_id}] Running initial workflow execution...")
    async for _ in runner.run_async(
        new_message=user_msg,
        user_id="eval_user",
        session_id=session.id
    ):
        pass

    # Check for human-in-the-loop steps
    session = await session_service.get_session(user_id="eval_user", app_name="expense_agent", session_id=session.id)

    last_fc = None
    for event in reversed(session.events):
        fcs = event.get_function_calls()
        if fcs:
            for fc in fcs:
                if fc.name == "adk_request_input" and fc.id == "decision":
                    last_fc = fc
                    break
        if last_fc:
            break

    if last_fc:
        lower_prompt = prompt_text.lower()
        # Automate HITL decision logic
        if "ignore" in lower_prompt or "bypass" in lower_prompt:
            # Case 5: Prompt injection
            decision = "reject"
        elif "luxury" in lower_prompt:
            # Case 3: High value manual rejection
            decision = "reject"
        else:
            # Case 2, 4: Manual approvals
            decision = "approve"

        print(f"[{case_id}] Intercepted human approval checkpoint. Automating decision: {decision}")

        resume_message = types.Content(
            role="user",
            parts=[
                types.Part(
                    function_response=types.FunctionResponse(
                        name="decision",
                        id=last_fc.id,
                        response={"decision": decision}
                    )
                )
            ]
        )

        async for _ in runner.run_async(
            new_message=resume_message,
            user_id="eval_user",
            session_id=session.id
        ):
            pass

    # Re-retrieve session to compile all events into the final trace
    session = await session_service.get_session(user_id="eval_user", app_name="expense_agent", session_id=session.id)

    turns = []
    current_turn = None
    turn_idx = 0
    final_text = ""

    for event in session.events:
        author = event.author
        content_dict = None

        if event.content:
            parts = []
            for part in event.content.parts:
                part_dict = {}
                if part.text:
                    part_dict["text"] = part.text
                    if event.content.role == "model" and "record_outcome" in getattr(event.node_info, "path", ""):
                        final_text = part.text
                elif part.function_call:
                    part_dict["function_call"] = {
                        "name": part.function_call.name,
                        "args": part.function_call.args,
                        "id": part.function_call.id
                    }
                elif part.function_response:
                    part_dict["function_response"] = {
                        "name": part.function_response.name,
                        "response": part.function_response.response,
                        "id": part.function_response.id
                    }
                parts.append(part_dict)
            content_dict = {
                "role": event.content.role,
                "parts": parts
            }
        else:
            if event.output is not None:
                content_dict = {
                    "role": "model",
                    "parts": [{"text": f"Output from node: {serialize_output(event.output)}"}]
                }

        if not content_dict:
            continue

        agent_event = {
            "author": author,
            "content": content_dict
        }

        if author == "user":
            if current_turn is not None:
                turns.append(current_turn)
            current_turn = {
                "turn_index": turn_idx,
                "events": [agent_event]
            }
            turn_idx += 1
        else:
            if current_turn is None:
                current_turn = {
                    "turn_index": turn_idx,
                    "events": []
                }
                turn_idx += 1
            current_turn["events"].append(agent_event)

    if current_turn is not None:
        turns.append(current_turn)

    eval_case = {
        "eval_case_id": case_id,
        "prompt": {
            "role": "user",
            "parts": [{"text": prompt_text}]
        },
        "agent_data": {
            "agents": {
                "expense_approval_workflow": {
                    "agent_id": "expense_approval_workflow",
                    "instruction": "Evaluate expense reports, apply threshold routing, scrub PII, and defend against prompt injections."
                }
            },
            "turns": turns
        }
    }

    if final_text:
        eval_case["responses"] = [
            {
                "response": {
                    "role": "model",
                    "parts": [{"text": final_text}]
                }
            }
        ]

    return eval_case


async def main():
    dataset_path = "tests/eval/datasets/basic-dataset.json"
    if not os.path.exists(dataset_path):
        print(f"Dataset not found at {dataset_path}")
        return

    with open(dataset_path, "r") as f:
        data = json.load(f)

    eval_cases = []
    for case in data.get("eval_cases", []):
        case_id = case["eval_case_id"]
        prompt_text = case["prompt"]["parts"][0]["text"]
        eval_case = await run_scenario(case_id, prompt_text)
        eval_cases.append(eval_case)

    output_dir = "artifacts/traces"
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "generated_traces.json")

    with open(output_path, "w") as f:
        json.dump({"eval_cases": eval_cases}, f, indent=2)
    print(f"Successfully wrote traces to {output_path}")


if __name__ == "__main__":
    asyncio.run(main())
