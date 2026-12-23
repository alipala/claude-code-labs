"""Try the guard hook by hand:  python3 labs/lab4/b-hooks/try_hook.py <file>

Sends .claude/hooks/protect_files.py the event that Claude Code sends
before an edit of <file>, and shows what the hook answers. No file is changed."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
HOOK = os.path.join(".claude", "hooks", "protect_files.py")
MEANING = {0: "Claude Code lets the edit through", 2: "Claude Code blocks the edit"}

if len(sys.argv) != 2:
    sys.exit("usage: python3 labs/lab4/b-hooks/try_hook.py <file>")
if not os.path.exists(os.path.join(ROOT, HOOK)):
    sys.exit(f"{HOOK} does not exist yet. Create it first (step 1).")

full = os.path.join(ROOT, sys.argv[1])
event = {"hook_event_name": "PreToolUse", "tool_name": "Edit", "cwd": ROOT,
         "tool_input": {"file_path": full, "old_string": "", "new_string": ""}}
result = subprocess.run([sys.executable, HOOK], input=json.dumps(event), capture_output=True,
                        text=True, cwd=ROOT, env=dict(os.environ, CLAUDE_PROJECT_DIR=ROOT))

print("The event the hook gets:")
print(f"  tool_name: {event['tool_name']}")
print(f"  tool_input.file_path: {full}")
print("The hook wrote to standard error:")
print(f"  {result.stderr.strip() or '(nothing)'}")
print(f"Exit code: {result.returncode}  ({MEANING.get(result.returncode, 'not 0 and not 2: the hook has an error')})")
