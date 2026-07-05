import json
import requests

BASE_URL = "http://127.0.0.1:8080"

def send_test_expense():
    user_id = "alice_test"
    
    # 1. Create a session
    session_url = f"{BASE_URL}/apps/expense_agent/users/{user_id}/sessions"
    print(f"Creating session at {session_url}...")
    session_resp = requests.post(
        session_url,
        headers={"Content-Type": "application/json"},
        json={"state": {}},
        timeout=10
    )
    if session_resp.status_code != 200:
        print(f"Failed to create session: {session_resp.status_code} - {session_resp.text}")
        return
        
    session_id = session_resp.json()["id"]
    print(f"Created session: {session_id}")

    # 2. Send the expense payload to /run_sse
    run_url = f"{BASE_URL}/run_sse"
    print(f"Sending expense to run URL {run_url}...")
    
    expense_data = {
        "amount": 150.0,
        "submitter": "alice@company.com",
        "category": "software",
        "description": "IDE License",
        "date": "2026-06-06"
    }
    
    payload = {
        "appName": "expense_agent",
        "userId": user_id,
        "sessionId": session_id,
        "newMessage": {
            "role": "user",
            "parts": [{"text": json.dumps({"data": expense_data})}],
        },
        "streaming": True,
    }
    
    response = requests.post(
        run_url,
        headers={"Content-Type": "application/json"},
        json=payload,
        stream=True,
        timeout=30
    )
    
    if response.status_code != 200:
        print(f"Failed to run workflow: {response.status_code} - {response.text}")
        return

    print("\n--- Stream Response ---")
    for line in response.iter_lines():
        if line:
            decoded_line = line.decode('utf-8')
            if decoded_line.startswith("data: "):
                try:
                    event_data = json.loads(decoded_line[6:])
                    # Check for output, content, or error
                    if "content" in event_data and event_data["content"]:
                        parts = event_data["content"].get("parts", [])
                        for part in parts:
                            if "text" in part:
                                print(f"[Content/Text]: {part['text']}")
                            elif "functionCall" in part:
                                print(f"[Function Call (Interrupt)]: {part['functionCall']}")
                            elif "function_call" in part:
                                print(f"[Function Call (Interrupt)]: {part['function_call']}")
                    elif "output" in event_data and event_data["output"] is not None:
                        print(f"[Output]: {event_data['output']}")
                except Exception as e:
                    print(f"Failed to parse line: {decoded_line}. Error: {e}")

if __name__ == "__main__":
    send_test_expense()
