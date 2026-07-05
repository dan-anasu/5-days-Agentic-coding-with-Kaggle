import json
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from expense_agent.agent import root_agent

def debug_run():
    session_service = InMemorySessionService()
    session = session_service.create_session_sync(user_id="test_user", app_name="expense_agent")
    runner = Runner(agent=root_agent, session_service=session_service, app_name="expense_agent")

    payload = {
        "amount": 50.0,
        "submitter": "alice",
        "category": "Meals",
        "description": "Team lunch",
        "date": "2026-06-29"
    }
    message = types.Content(
        role="user",
        parts=[types.Part.from_text(text=json.dumps({"data": payload}))]
    )

    print("Running workflow...")
    events = list(runner.run(
        new_message=message,
        user_id="test_user",
        session_id=session.id
    ))

    print(f"Total events yielded: {len(events)}")
    for i, e in enumerate(events):
        print(f"\nEvent {i}:")
        print(f"  Author: {e.author}")
        print(f"  Output: {e.output}")
        print(f"  Content: {e.content}")
        print(f"  Node info: {getattr(e, 'node_info', 'No node info')}")

if __name__ == "__main__":
    debug_run()
