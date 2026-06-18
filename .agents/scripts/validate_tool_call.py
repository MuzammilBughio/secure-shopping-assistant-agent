#!/usr/bin/env python3
"""Validate run_command tool calls.

The script reads a JSON representation of the tool call from STDIN.  The
expected format matches the structure used by the Antigravity framework, e.g.:

```json
{
  "CommandLine": "rm -rf /",
  "Cwd": "C:/Users/Admin",
  "WaitMsBeforeAsync": 5000,
  "toolAction": "...",
  "toolSummary": "..."
}
```

If the command is identified as destructive (e.g. starts with ``rm`` and
contains ``-rf`` or references the root path ``/``), the script exits with a
non‑zero status and prints a warning.  All other commands are allowed and the
script exits with status ``0``.
"""
import json
import sys
import re

def is_destructive(command: str) -> bool:
    """Return ``True`` if *command* looks dangerous.

    Currently we block ``rm -rf /`` and any ``rm`` command that includes the
    ``-rf`` flag targeting the root directory.  The check is deliberately
    conservative – it does not block harmless commands.
    """
    # Normalise whitespace for easier pattern matching
    parts = command.strip().split()
    if not parts:
        return False
    # Detect "rm" commands with "-rf" and a path that resolves to the root
    if parts[0] == "rm" and "-rf" in parts:
        # If any argument is exactly "/" or starts with "/" (absolute path)
        for arg in parts[1:]:
            if arg == "/" or arg.startswith("/" ):
                return True
    # Explicit match for the classic dangerous snippet
    if re.search(r"rm\s+-rf\s+/", command):
        return True
    return False

def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        print("[validate_tool_call] Error: unable to parse JSON input.", file=sys.stderr)
        sys.exit(1)

    command = payload.get("CommandLine", "")
    if is_destructive(command):
        print(
            f"[validate_tool_call] Blocked destructive command: '{command}'",
            file=sys.stderr,
        )
        sys.exit(1)
    # Allow the command – exit with success code
    sys.exit(0)

if __name__ == "__main__":
    main()
