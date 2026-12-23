#!/usr/bin/env python3
"""A review gate. Claude judges a diff against the team rules; this script decides what the verdict means.

    python3 labs/lab5/gate.py                               your branch against main
    python3 labs/lab5/gate.py --diff labs/lab5/sample.diff  a prepared diff
    python3 labs/lab5/gate.py --dry-run                     print the command, do not run Claude

Exit code 0 means ALLOW. Exit code 1 means BLOCK. No verdict counts as BLOCK: the gate fails closed.
Every run is saved as JSON in labs/lab5/runs/.

Three parts are left for you. Each is marked with the word TODO in a comment. The script refuses to run
until all three are done.
"""
import json
import os
import shlex
import subprocess
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(HERE, "runs")
RULES = "docs/team-rules.md"
TIMEOUT_SECONDS = 300

# TODO 1: the JSON Schema that Claude's answer must follow.
# An object with "verdict" (exactly "ALLOW" or "BLOCK") and "reasons" (a list of strings). Both are required.
SCHEMA = None

# TODO 2: the tools Claude may use, as one comma-separated string. A reviewer only needs to read.
ALLOWED_TOOLS = None

# TODO 3: the largest number of turns, so that a confused run stops early. Choose a small number.
MAX_TURNS = None

PROMPT = (f"You are a review gate. The diff on standard input is a proposed change. Read {RULES} and decide "
          "whether the diff breaks any rule. Answer BLOCK if it breaks at least one rule, ALLOW otherwise. "
          "Each reason names the rule and the file.")


def build_command() -> list:
    """Return the claude command as a list of arguments. Stops with a message while a blank is still open."""
    missing = [name for name, value in (("SCHEMA", SCHEMA), ("ALLOWED_TOOLS", ALLOWED_TOOLS), ("MAX_TURNS", MAX_TURNS))
               if value is None]
    if missing:
        sys.exit(f"gate.py: fill in the three blanks first ({', '.join(missing)} not set). See labs/lab5/README.md")
    return ["claude", "-p", PROMPT, "--output-format", "json", "--json-schema", json.dumps(SCHEMA),
            "--allowedTools", ALLOWED_TOOLS, "--max-turns", str(MAX_TURNS)]


def read_diff(args: list) -> str:
    """Return the diff to review: the file after --diff, or this branch compared with main."""
    if "--diff" in args:
        with open(args[args.index("--diff") + 1], encoding="utf-8") as handle:
            return handle.read()
    return subprocess.run(["git", "diff", "main...HEAD"], capture_output=True, text=True).stdout


def ask_claude(command: list, diff: str) -> str:
    """Run the command with the diff on standard input and return what it printed. Problems give empty text."""
    try:
        return subprocess.run(command, input=diff, capture_output=True, text=True, timeout=TIMEOUT_SECONDS).stdout
    except (OSError, subprocess.TimeoutExpired) as error:
        sys.stderr.write(f"gate.py: Claude did not answer ({error})\n")
        return ""


def save_run(output: str) -> str:
    """Save the raw output of one run in labs/lab5/runs/ and return the path."""
    os.makedirs(RUNS, exist_ok=True)
    path = os.path.join(RUNS, datetime.now().strftime("%Y%m%d-%H%M%S") + ".json")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(output)
    return path


def read_verdict(output: str) -> tuple:
    """Return (verdict, reasons) from the output. The verdict is None unless it is exactly ALLOW or BLOCK."""
    try:
        answer = json.loads(output).get("structured_output") or {}
    except (json.JSONDecodeError, AttributeError):
        return None, []
    verdict = answer.get("verdict")
    return (verdict if verdict in ("ALLOW", "BLOCK") else None), list(answer.get("reasons") or [])


def main() -> None:
    args = sys.argv[1:]
    command = build_command()
    if "--dry-run" in args:
        sys.stdout.write(shlex.join(command) + "\n")
        return
    diff = read_diff(args)
    if not diff.strip():
        sys.exit("gate.py: the diff is empty. Commit a change on your branch, or use --diff labs/lab5/sample.diff")
    output = ask_claude(command, diff)
    saved = save_run(output)
    verdict, reasons = read_verdict(output)
    for reason in reasons:
        sys.stdout.write(f"  - {reason}\n")
    sys.stdout.write(f"Verdict: {verdict or 'none, which counts as BLOCK'}   saved: {os.path.relpath(saved)}\n")
    sys.exit(0 if verdict == "ALLOW" else 1)


if __name__ == "__main__":
    main()
