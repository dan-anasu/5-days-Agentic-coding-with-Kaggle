import json
import re
import sys


def main():
    try:
        input_data = sys.stdin.read()
        if not input_data:
            sys.exit(0)

        payload = json.loads(input_data)

        # Determine command argument
        tool_input = payload.get("tool_input", {})
        command = ""
        if isinstance(tool_input, dict):
            command = tool_input.get("CommandLine") or tool_input.get("command") or ""
        elif isinstance(tool_input, str):
            command = tool_input

        # Check for destructive patterns (e.g. rm -rf / or similar)
        destructive_patterns = [
            r"rm\s+-rf\s+/",
            r"rm\s+-f\s+/",
            r"rm\s+-r\s+/",
            r"rm\s+-[a-zA-Z]*rf[a-zA-Z]*\s+/",
            r"rm\s+-[a-zA-Z]*f\s+/",
        ]

        is_destructive = False
        for pattern in destructive_patterns:
            if re.search(pattern, command):
                is_destructive = True
                break

        if is_destructive:
            error_msg = f"Security Alert: Blocked execution of dangerous destructive command: {command}"
            # Output error to stderr for standard hook display
            print(error_msg, file=sys.stderr)
            # Output structured JSON decision to stdout
            output = {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": error_msg,
                }
            }
            print(json.dumps(output))
            sys.exit(2)

        # Allow command to proceed
        output = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "allow",
            }
        }
        print(json.dumps(output))
        sys.exit(0)

    except Exception as e:
        print(f"Hook Script Error: {e!s}", file=sys.stderr)
        sys.exit(0)


if __name__ == "__main__":
    main()
