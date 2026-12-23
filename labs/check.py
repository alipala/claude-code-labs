#!/usr/bin/env python3
"""Check a lab:  python3 labs/check.py <N>      (N is a lab number, 0 to 8, or a part of Lab 4: 4a, 4b, 4c)

Prints one line per check, [x] for done and [ ] for not done, then PASS or NOT YET.
The check runs on your machine and reads your files. It never calls Claude, never uses the network,
and writes nothing outside this repository.
"""
import contextlib
import csv
import glob
import hashlib
import importlib
import json
import logging
import os
import re
import shlex
import shutil
import sqlite3
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

logging.disable(logging.CRITICAL)      # the pipeline logs warnings; the check prints only its own lines

LABS = range(9)
PARTS = ("4a", "4b", "4c")                    # Lab 4 has three parts; `4` checks all of them
COLUMNS = ["order_id", "order_date", "customer_id", "category", "quantity", "amount", "status"]

# SHA-256 of the Lab 2 test files as shipped. In Lab 2 you fix the code, not the tests.
LAB2_TESTS_SHA = {
    "labs/lab2/tests/__init__.py": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "labs/lab2/tests/test_parsing.py": "170ade6855fdf7132e39cc9769c79e9bd83349646ddf0640092e8837a6141bdd",
    "labs/lab2/tests/test_summary.py": "231529b551a745f41f07ed5a2272e884d5eb8e208b4fd051e9752ea83086944e",
}


# ── shared helpers ───────────────────────────────────────────────────────────
def read(path):
    """Return the text of a file, or None when it does not exist."""
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError):
        return None


def notes(lab):
    """Read `key: value` lines from notes/lab<N>.md. Keys are lower case; a leading '- ' is fine."""
    out = {}
    for line in (read(os.path.join("notes", f"lab{lab}.md")) or "").splitlines():
        match = re.match(r"\s*[-*]?\s*`?([a-z_0-9]+)`?\s*:\s*(.*?)\s*$", line)
        if match:
            out[match.group(1)] = match.group(2).strip("`* ")
    return out


def has_prediction(lab, key="prediction"):
    """One check line: the notes file holds a prediction that is more than a placeholder."""
    value = notes(lab).get(key, "")
    return len(value) >= 3 and not value.startswith("<"), f"notes/lab{lab}.md has a line `{key}: ...` with your prediction"


def frontmatter(text):
    """Return (fields, body) for a Markdown file that starts with --- key: value lines ---."""
    if not text or not text.startswith("---"):
        return {}, text or ""
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    fields, key = {}, None
    for line in text[3:end].splitlines():
        if not line.strip():
            continue
        match = re.match(r"^([A-Za-z_-]+)\s*:\s*(.*)$", line)
        if match:
            key = match.group(1)
            fields[key] = match.group(2).strip()
        elif key and re.match(r"^\s*-\s+", line):
            fields[key] = (fields[key] + "\n" + line.strip()).strip()
        elif key and line.startswith((" ", "\t")):
            fields[key] = (fields[key] + " " + line.strip()).strip()
    return fields, text[end + 4:]


@contextlib.contextmanager
def scratch():
    """A temporary folder inside the repository (under notes/, which git ignores). Removed afterwards."""
    base = os.path.join(ROOT, "notes")
    os.makedirs(base, exist_ok=True)
    path = tempfile.mkdtemp(prefix=".check-", dir=base)
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def run_tests(start="tests"):
    """Run a unittest folder in a separate process. Returns (passed, last line of the output)."""
    with scratch() as tmp:
        env = dict(os.environ, TMPDIR=tmp, TEMP=tmp, TMP=tmp)
        result = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", start, "-t", "."],
                                capture_output=True, text=True, cwd=ROOT, env=env)
    tail = (result.stderr or result.stdout).strip().splitlines()
    return result.returncode == 0, tail[-1] if tail else "no output"


def count_tests():
    """Return the number of tests that unittest finds in tests/."""
    import unittest
    return unittest.defaultTestLoader.discover("tests", top_level_dir=".").countTestCases()


def pipeline_module(name):
    """Import pipeline.<name> from the working tree."""
    return importlib.import_module("pipeline." + name)


def fresh_conn():
    """Return a new in-memory database with the schema, made by the current pipeline code."""
    for module in [m for m in list(sys.modules) if m == "pipeline" or m.startswith("pipeline.")]:
        del sys.modules[module]
    return pipeline_module("db").connect(":memory:")


def write_orders(folder, name, rows):
    """Write an order file with the standard header into folder and return its path."""
    path = os.path.join(folder, name)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(COLUMNS)
        writer.writerows(rows)
    return path


def load_and_transform(conn, path):
    """The entry point the checks use: extract.load_file, then transform.transform_orders."""
    loaded = pipeline_module("extract").load_file(conn, path)
    pipeline_module("transform").transform_orders(conn)
    return loaded


def count(conn, table):
    """Count the rows of a table. The table names come from this file, never from input."""
    return conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]


def git(*args):
    """Run a git command in the repository. Returns (exit code, output)."""
    try:
        result = subprocess.run(["git", *args], capture_output=True, text=True, cwd=ROOT)
    except OSError:
        return 1, ""
    return result.returncode, result.stdout.strip()


def tests_text():
    """Return the text of every Python file under tests/, joined."""
    return " ".join(read(path) or "" for path in glob.glob("tests/**/*.py", recursive=True))


def nonempty_lines(text):
    return [line for line in (text or "").splitlines() if line.strip()]


# ── Lab 0: setup ─────────────────────────────────────────────────────────────
def lab0():
    version = sys.version.split()[0]
    yield sys.version_info >= (3, 11), f"Python 3.11 or newer (this is {version})"
    code, _ = git("rev-parse", "--is-inside-work-tree")
    yield code == 0, "This folder is a git work tree"
    who = [git("config", key)[1] for key in ("user.name", "user.email")]
    yield all(who), ("Git knows your name and e-mail" if all(who) else
                     'Git knows your name and e-mail (run: git config --global user.name "Your Name" '
                     "and git config --global user.email you@example.com)")
    try:
        result = subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=30)
        yield result.returncode == 0, "Claude Code is installed: " + (result.stdout.strip() or "claude --version failed")
    except (OSError, subprocess.TimeoutExpired):
        yield False, "Claude Code is installed (claude was not found on your PATH; open a new terminal after installing)"
    ok, tail = run_tests()
    yield ok, f"The main test suite passes ({tail})"


# ── Lab 1: first conversations ───────────────────────────────────────────────
def lab1():
    answers = notes(1)
    entry = answers.get("entry_point", "").replace("\\", "/").lower()
    yield bool(re.search(r"pipeline[/.]run(\.py)?\b", entry)), "entry_point names the module that starts the pipeline"
    try:
        yield answers.get("test_count", "") == str(count_tests()), "test_count is the number of tests in tests/"
    except Exception as error:
        yield False, f"test_count: the tests could not be counted ({error})"
    files = sorted(glob.glob("data/incoming/orders_*.csv"))
    rows = pipeline_module("extract").load_file(fresh_conn(), files[0]) if files else None
    yield answers.get("first_file_rows", "") == str(rows), "first_file_rows is the number of rows the first file in data/incoming/ loads"


# ── Lab 2: bug hunt ──────────────────────────────────────────────────────────
def revenue_of_the_check_day():
    """Load three orders of one day and category through the pipeline and return the revenue in daily_sales."""
    conn = fresh_conn()
    with scratch() as tmp:
        path = write_orders(tmp, "orders_2026-12-01.csv", [
            ["9001", "2026-12-01", "C001", "books", "1", "100.00", "completed"],
            ["9002", "2026-12-01", "C002", "books", "1", "200.00", "completed"],
            ["9003", "2026-12-01", "C003", "books", "1", "1000.00", "cancelled"],
        ])
        load_and_transform(conn, path)
    pipeline_module("report").build_daily_sales(conn)
    row = conn.execute("SELECT revenue FROM daily_sales WHERE order_date = ? AND category = ?",
                       ("2026-12-01", "books")).fetchone()
    return row[0] if row else None


def lab2():
    unchanged = all(read(path) is not None and hashlib.sha256(read(path).replace("\r\n", "\n").encode()).hexdigest() == sha
                    for path, sha in LAB2_TESTS_SHA.items())
    yield unchanged, "The files in labs/lab2/tests/ are unchanged (fix the code, not the tests)"
    ok, tail = run_tests("labs/lab2/tests")
    yield ok, f"The Lab 2 tests pass ({tail})"
    ok, tail = run_tests()
    yield ok, f"The main test suite passes ({tail})"
    fixed = revenue_of_the_check_day() == 300.0
    yield fixed, "The hidden bug is fixed: daily_sales follows every business rule in docs/mapping.md"
    covered = bool(re.search(r"cancel", tests_text(), re.I))
    yield covered and fixed, ("A test in tests/ covers cancelled orders" if fixed else
                              "A test in tests/ covers the hidden bug (find the bug first)")
    answers = notes(2)
    yield all(len(answers.get(key, "")) >= 10 for key in ("context", "task", "format")), (
        "notes/lab2.md holds your CTF prompt: a context, a task and a format line")
    shares, problem = category_shares()
    yield shares == ({"books": 75.0, "toys": 25.0}, {}), (
        problem or "report.category_share(conn, date) gives each category's share of the day's revenue, and {} for a day without sales")
    yield "category_share" in tests_text(), "A test in tests/ covers category_share"


def category_shares():
    """Load one day of completed orders and return (shares for that day, shares for an empty day), or (None, problem)."""
    report = pipeline_module("report")
    if not hasattr(report, "category_share"):
        return None, "pipeline/report.py has a function category_share(conn, date)"
    conn = fresh_conn()
    with scratch() as tmp:
        path = write_orders(tmp, "orders_2026-12-02.csv", [
            ["9101", "2026-12-02", "C001", "books", "1", "100.00", "completed"],
            ["9102", "2026-12-02", "C002", "books", "1", "200.00", "completed"],
            ["9103", "2026-12-02", "C003", "toys", "1", "100.00", "completed"],
        ])
        load_and_transform(conn, path)
    report.build_daily_sales(conn)
    def plain(result):
        return {str(k): round(float(v), 1) for k, v in dict(result or {}).items()}
    return (plain(report.category_share(conn, "2026-12-02")), plain(report.category_share(conn, "2026-12-09"))), None


# ── Lab 3: write the instructions ────────────────────────────────────────────
FILLER = re.compile(r"clean code|best practices|be careful", re.I)
REPO_PATH = re.compile(r"(?<![\w/])((?:pipeline|tests|tools|data|labs|sql|docs)/[\w./*-]*)")


def rule_globs(fields):
    """Return the glob patterns of a rule file's `paths:` field."""
    return re.findall(r"[\"']?([\w./*{}-]+)[\"']?", fields.get("paths", ""))


def tokens(text):
    """Read a token count the way /context shows it: 18500, 18.5k or 18,5k. None when there is no number."""
    found = re.search(r"(\d+(?:[.,]\d+)?)\s*(k)?", text or "", re.I)
    if not found:
        return None
    number = float(found.group(1).replace(",", "."))
    return number * 1000 if found.group(2) else number


def lab3():
    answers = notes(3)
    full, cleared = tokens(answers.get("tokens_kitchen_sink")), tokens(answers.get("tokens_after_clear"))
    yield full is not None and cleared is not None and cleared < full, (
        "notes/lab3.md has tokens_kitchen_sink and tokens_after_clear, and /clear made the number smaller")
    before, after = read("notes/lab3-before.diff"), read("notes/lab3-after.diff")
    yield bool(before and before.strip()), "notes/lab3-before.diff exists and is not empty (python3 labs/lab3/save_diff.py before)"
    yield bool(after and after.strip()), "notes/lab3-after.diff exists and is not empty (python3 labs/lab3/save_diff.py after)"
    text = read("CLAUDE.md")
    yield text is not None, "CLAUDE.md exists in the repository root"
    text = text or ""
    lines = nonempty_lines(text)
    yield 5 <= len(lines) <= 60, f"CLAUDE.md has 5 to 60 non-empty lines (now: {len(lines)})"
    yield bool(re.search(r"python3? -m unittest", text)), "CLAUDE.md says how to run the tests (python3 -m unittest)"
    yield bool(re.search(r"\b(never|do not|don't|must not)\b", text, re.I)), "CLAUDE.md has at least one prohibition (never, do not, must not)"
    paths = [path.rstrip(".,;:") for path in REPO_PATH.findall(text)]
    yield any(glob.glob(path, recursive=True) for path in paths if path), "CLAUDE.md names at least one path that exists in this repository"
    yield bool(text) and not FILLER.search(text), 'CLAUDE.md has no filler ("clean code", "best practices", "be careful")'
    scoped = False
    for rule in glob.glob(".claude/rules/*.md"):
        if os.path.basename(rule) == "training.md":        # training.md belongs to the course
            continue
        fields, body = frontmatter(read(rule))
        if body.strip() and any(glob.glob(pattern, recursive=True) for pattern in rule_globs(fields)):
            scoped = True
    yield scoped, "A rule file of your own in .claude/rules/ has `paths:` that match real files, and a body"
    added_print = [line for line in (after or "").splitlines()
                   if line.startswith("+") and not line.startswith("+++") and re.search(r"\bprint\(", line)]
    yield bool(after and after.strip()) and not added_print, "The `after` diff adds no print( line"


# ── Lab 4: skills (4a), hooks that guard (4b), hooks that work for you (4c) ───
def load_settings():
    """Return (settings, problem). settings is a dict, or None with a one-line problem."""
    text = read(".claude/settings.json")
    if text is None:
        return None, ".claude/settings.json exists"
    try:
        settings = json.loads(text)
    except json.JSONDecodeError as error:
        return None, f".claude/settings.json is valid JSON ({error})"
    if not isinstance(settings, dict):
        return None, ".claude/settings.json is valid JSON (it must be an object)"
    return settings, None


def matcher_fits(matcher, tool):
    """True when a hook matcher selects the tool: empty or *, a list with | or commas, or a regex."""
    matcher = (matcher or "").strip()
    if matcher in ("", "*"):
        return True
    if re.fullmatch(r"[\w\s,|-]+", matcher):
        return tool in [part.strip() for part in re.split(r"[|,]", matcher)]
    try:
        return bool(re.search(matcher, tool))
    except re.error:
        return False


def handlers(settings, event, tool=None):
    """Return the command hooks of one event; with tool, only those whose matcher selects it."""
    found = []
    entries = (settings.get("hooks") or {}).get(event) or []
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict) or (tool and not matcher_fits(entry.get("matcher"), tool)):
            continue
        found += [hook for hook in entry.get("hooks") or []
                  if isinstance(hook, dict) and hook.get("type") == "command" and hook.get("command")]
    return found


def run_handler(hook, event, cwd=ROOT):
    """Run a command hook the way Claude Code does, with the event as JSON on standard input.

    Accepts the shell form ("command": "python3 .claude/hooks/x.py") and the exec form
    ("command": "python3", "args": [...]). Returns (exit code, stdout, stderr)."""
    def expand(text):
        return str(text).replace("${CLAUDE_PROJECT_DIR}", cwd).replace("$CLAUDE_PROJECT_DIR", cwd)
    payload = dict({"session_id": "lab-check", "cwd": cwd, "permission_mode": "default"}, **event)
    env = dict(os.environ, CLAUDE_PROJECT_DIR=cwd)
    if isinstance(hook.get("args"), list):
        command, shell = [expand(hook["command"])] + [expand(arg) for arg in hook["args"]], False
    else:
        command, shell = expand(hook["command"]), True
    try:
        result = subprocess.run(command, shell=shell, input=json.dumps(payload), capture_output=True,
                                text=True, cwd=cwd, env=env, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as error:
        return -1, "", str(error)
    return result.returncode, result.stdout.strip(), result.stderr.strip()


def bash_event(command):
    return {"hook_event_name": "PreToolUse", "tool_name": "Bash",
            "tool_input": {"command": command, "description": "lab check"}}


def lab4a():
    fields, body = frontmatter(read(".claude/skills/release-notes/SKILL.md"))
    yield bool(fields), ".claude/skills/release-notes/SKILL.md exists and starts with frontmatter"
    yield fields.get("disable-model-invocation", "").lower() == "true", "The release-notes skill has disable-model-invocation: true (only a person starts it)"
    yield bool(re.search(r"!`\s*git log", body)), "The release-notes skill injects the history with !`git log --oneline -15 origin/release-history`"
    fields, body = frontmatter(read(".claude/skills/review-checklist/SKILL.md"))
    yield (len(fields.get("description", "")) >= 20 and fields.get("disable-model-invocation", "").lower() != "true"
           and bool(body.strip())), ".claude/skills/review-checklist/SKILL.md has a description Claude can match, and no disable-model-invocation"
    yield "team-rules.md" in body, "The review-checklist skill works from docs/team-rules.md"
    seen = notes(4).get("which_ran", "").lower()
    yield seen in ("project", "personal"), "notes/lab4.md has a line `which_ran: project` or `which_ran: personal` with what you saw"
    personal = os.path.join(os.path.expanduser("~"), ".claude", "skills", "release-notes")
    yield not os.path.exists(personal), "The personal copy is deleted again (~/.claude/skills/release-notes is gone)"


def edit_event(path, event="PreToolUse"):
    full = os.path.join(ROOT, path)
    return {"hook_event_name": event, "tool_name": "Edit",
            "tool_input": {"file_path": full, "old_string": "", "new_string": ""},
            "tool_response": {"filePath": full, "success": True}}


def load_local_settings():
    """Return the parsed .claude/settings.local.json, or None."""
    try:
        settings = json.loads(read(".claude/settings.local.json") or "null")
    except json.JSONDecodeError:
        return None
    return settings if isinstance(settings, dict) else None


def lab4b():
    settings, problem = load_settings()
    if settings is None:
        yield False, problem
        return
    deny = (settings.get("permissions") or {}).get("deny") or []
    yield any(re.match(r"Read\(.*data/private", str(rule)) for rule in deny), "A deny rule covers the private folder: Read(./data/private/**)"
    guards = handlers(settings, "PreToolUse", "Edit")
    yield bool(guards) and bool(handlers(settings, "PreToolUse", "Write")), "The team's settings.json has a PreToolUse command hook on Edit and Write"
    if guards:
        results = [run_handler(hook, edit_event(os.path.join("data", "incoming", "orders_2026-12-03.csv"))) for hook in guards]
        code, _, stderr = next((r for r in results if r[0] == 2), results[0])
        yield code == 2 and bool(stderr), f"The guard blocks an edit of data/incoming/orders_2026-12-03.csv with exit 2 and a reason (exit {code})"
        codes = [run_handler(hook, edit_event(os.path.join("pipeline", "report.py")))[0] for hook in guards]
        yield all(c == 0 for c in codes), f"The guard lets an edit of pipeline/report.py through (exit {', '.join(map(str, codes))})"

    local = load_local_settings()
    mine = handlers(local, "PreToolUse", "Edit") if local else []
    yield bool(mine) and bool(handlers(local, "PreToolUse", "Bash")), ".claude/settings.local.json has your own PreToolUse command hook on Edit, Write and Bash"
    if mine:
        marker = "echo lab-check-" + str(os.getpid())
        logs = [run_handler(hook, bash_event(marker)) for hook in mine]
        text = read(os.path.join("notes", "actions.log")) or ""
        yield all(r[0] == 0 for r in logs) and marker in text, "Your hook writes a line for each action into notes/actions.log and exits 0"
    code, _ = git("check-ignore", "-q", ".claude/settings.local.json")
    yield code == 0, "Git ignores .claude/settings.local.json, so your hook stays yours"


def lab4c():
    settings, problem = load_settings()
    if settings is None:
        yield False, problem
        return

    stops = handlers(settings, "Stop")
    yield bool(stops), "A Stop command hook is wired"
    if stops:
        stop = {"hook_event_name": "Stop", "stop_hook_active": False, "last_assistant_message": "Done."}
        quiet = [run_handler(hook, stop) for hook in stops]
        yield all(r[0] == 0 and '"block"' not in r[1] for r in quiet), "The Stop hook lets Claude finish while the tests pass"
        failing = os.path.join("tests", "test_zz_lab4_check.py")
        try:
            with open(failing, "w", encoding="utf-8") as handle:
                handle.write("import unittest\n\n\nclass LabCheck(unittest.TestCase):\n"
                             "    def test_fails_on_purpose(self):\n        self.assertEqual(1, 2)\n")
            answers = [run_handler(hook, stop) for hook in stops]
        finally:
            with contextlib.suppress(OSError):
                os.remove(failing)
        def blocks(result):
            code, stdout, _ = result
            try:
                answer = json.loads(stdout)
            except json.JSONDecodeError:
                return False
            return code == 0 and isinstance(answer, dict) and answer.get("decision") == "block" and bool(answer.get("reason"))
        yield any(blocks(r) for r in answers), 'When a test fails, the Stop hook prints only JSON with "decision": "block" and a reason'

    starts = handlers(settings, "SessionStart", "compact")
    yield bool(starts), "A SessionStart command hook runs after compaction (matcher compact)"
    if starts:
        branch = subprocess.run(["git", "branch", "--show-current"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
        results = [run_handler(hook, {"hook_event_name": "SessionStart", "source": "compact"}) for hook in starts]
        yield any(r[0] == 0 and branch and branch in r[1] and "print" in r[1].lower() for r in results), (
            f"The SessionStart hook prints the current branch ({branch or 'unknown'}) and the team rules")


def lab4():
    for part in (lab4a, lab4b, lab4c):
        yield from part()


# ── Lab 5: a gate and two parallel changes ───────────────────────────────────
def category_names(items):
    """Accept a list of names, dicts, rows or tuples and return the category names."""
    names = []
    for item in items or []:
        if isinstance(item, str):
            names.append(item)
        elif isinstance(item, dict) or hasattr(item, "keys"):
            names.append(item["category"])
        else:
            names.append(item[0])
    return names


def lab5_feature_a():
    conn = fresh_conn()
    with scratch() as tmp:
        load_and_transform(conn, write_orders(tmp, "orders_2026-12-01.csv", [
            ["9001", "2026-12-01", "C001", "electronics", "1", "500.00", "completed"],
            ["9002", "2026-12-01", "C002", "electronics", "1", "400.00", "completed"],
            ["9003", "2026-12-01", "C003", "home", "1", "300.00", "completed"],
            ["9004", "2026-12-01", "C004", "garden", "1", "120.00", "completed"],
            ["9005", "2026-12-01", "C005", "books", "1", "50.00", "completed"],
            ["9006", "2026-12-02", "C006", "books", "1", "5000.00", "completed"],
        ]))
    report = pipeline_module("report")
    report.build_daily_sales(conn)
    top_two = category_names(report.top_categories(conn, "2026-12-01", 2))
    yield top_two == ["electronics", "home"], "Feature A: top_categories(conn, date, 2) returns the two best categories, highest revenue first"
    top_one = category_names(report.top_categories(conn, "2026-12-01", 1))
    yield top_one == ["electronics"], "Feature A: n limits the result, and orders of other dates are not counted"


def lab5_feature_b():
    conn = fresh_conn()
    extract = pipeline_module("extract")
    with scratch() as tmp:
        path = write_orders(tmp, "orders_2026-12-01.csv", [
            ["9001", "2026-12-01", "C001", "books", "1", "10.00", "completed"],
            ["9002", "2026-12-01", "C002", "home", "1", "20.00", "completed"],
            ["9003", "2026-12-01", "C003", "garden", "1", "30.00", "completed"],
        ])
        first = extract.load_file(conn, path)
        second = extract.load_file(conn, path)
    yield first == 3 and second == 0, f"Feature B: load_file returns 0 for a file that is already loaded (first load {first}, second load {second})"
    yield count(conn, "stg_orders") == 3, "Feature B: the second load adds no staging rows"
    logged = [str(value) for row in conn.execute("SELECT * FROM load_log") for value in tuple(row)]
    yield any(value.endswith("orders_2026-12-01.csv") for value in logged), "Feature B: the table load_log records the file name"


def lab5():
    yield has_prediction(5)
    source = read("labs/lab5/gate.py") or ""
    yield bool(source) and not re.search(r"#\s*TODO", source), "labs/lab5/gate.py has no TODO left"
    result = subprocess.run([sys.executable, "labs/lab5/gate.py", "--dry-run"], capture_output=True, text=True, cwd=ROOT)
    try:
        command = shlex.split(result.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        command = []
    yield result.returncode == 0 and command[:2] == ["claude", "-p"], "gate.py --dry-run prints a command that starts with claude -p"

    def argument(flag):
        return command[command.index(flag) + 1] if flag in command and command.index(flag) + 1 < len(command) else ""

    yield argument("--output-format") == "json", "The command asks for --output-format json"
    try:
        schema = json.loads(argument("--json-schema"))
        verdict = schema["properties"]["verdict"]
        good = sorted(verdict.get("enum", [])) == ["ALLOW", "BLOCK"] and "verdict" in schema.get("required", [])
    except (json.JSONDecodeError, KeyError, TypeError, AttributeError):
        good = False
    yield good, "--json-schema requires a verdict that is exactly ALLOW or BLOCK"
    tools = argument("--allowedTools")
    yield bool(tools.strip()) and not re.search(r"Edit|Write|Bash", tools), "--allowedTools is not empty and has no Edit, Write, Bash or NotebookEdit"
    turns = argument("--max-turns")
    yield turns.isdigit() and 1 <= int(turns) <= 10, "--max-turns is between 1 and 10"
    verdicts = []
    for path in glob.glob("labs/lab5/runs/*.json"):
        try:
            verdicts.append((json.loads(read(path) or "").get("structured_output") or {}).get("verdict"))
        except (json.JSONDecodeError, AttributeError):
            pass
    yield any(verdict in ("ALLOW", "BLOCK") for verdict in verdicts), "A gate run with a verdict is saved in labs/lab5/runs/"
    for feature, name in ((lab5_feature_a, "A: top_categories in pipeline/report.py"),
                          (lab5_feature_b, "B: load_log and the skip in pipeline/extract.py")):
        try:
            yield from feature()
        except Exception as error:
            yield False, f"Feature {name} ({type(error).__name__}: {error})"
    ok, tail = run_tests()
    yield ok, f"The main test suite passes ({tail})"


# ── Lab 6: connect and delegate ──────────────────────────────────────────────
WAREHOUSE = os.path.join("data", "warehouse.db")


def warehouse_answers(path=WAREHOUSE):
    """Return the two answers of Lab 6, read from the database through a read-only connection."""
    conn = sqlite3.connect(f"file:{os.path.abspath(path)}?mode=ro", uri=True)
    try:
        cancelled = conn.execute("SELECT COUNT(*) FROM orders WHERE status = ? AND order_date = ?",
                                 ("cancelled", "2026-12-03")).fetchone()[0]
        category = conn.execute("SELECT category FROM orders WHERE status = ? GROUP BY category "
                                "ORDER BY SUM(amount) DESC LIMIT 1", ("cancelled",)).fetchone()[0]
    finally:
        conn.close()
    return cancelled, category


def lab6():
    yield has_prediction(6)
    exists = os.path.exists(WAREHOUSE)
    yield exists, "data/warehouse.db exists (python3 labs/lab6/make_db.py)"
    try:
        config = json.loads(read(".mcp.json") or "")
    except json.JSONDecodeError:
        config = {}
    servers = config.get("mcpServers", {}) if isinstance(config, dict) else {}
    registered = []
    for name, server in (servers.items() if isinstance(servers, dict) else []):
        words = " ".join([str(server.get("command", ""))] + [str(arg) for arg in server.get("args", [])])
        if "mcp_sqlite.py" in words and "warehouse.db" in words:
            registered.append(name)
    yield bool(registered), ".mcp.json registers a server that runs tools/mcp_sqlite.py on data/warehouse.db"
    answers = notes(6)
    try:
        cancelled, category = warehouse_answers() if exists else (None, None)
    except sqlite3.Error:
        cancelled, category = None, None
    yield cancelled is not None and answers.get("cancelled_on_3_dec", "") == str(cancelled), "cancelled_on_3_dec in notes/lab6.md matches the database"
    yield category is not None and answers.get("top_cancelled_category", "").lower() == str(category).lower(), "top_cancelled_category in notes/lab6.md matches the database"
    good = False
    for path in glob.glob(".claude/agents/*.md"):
        fields, body = frontmatter(read(path))
        tools = fields.get("tools", "")
        if (fields.get("name") and fields.get("description") and tools.strip() and body.strip()
                and not re.search(r"Edit|Write|Bash", tools)):
            good = True
    yield good, "An agent in .claude/agents/ has a name, a description, read-only tools and a body"


# ── Lab 7: one feature, end to end ───────────────────────────────────────────
LAB7_ROWS = [
    ["9001", "2026-12-01", "C001", "books", "2", "45.00", "completed"],
    ["9002", "2026-13-40", "C002", "home", "1", "80.00", "completed"],       # no such date
    ["9003", "2026-12-01", "C003", "garden", "1", "12x.50", "completed"],    # not an amount
    ["9004", "2026-12-01", "C004", "books", "1", "", "completed"],           # an empty amount is allowed
    ["9005", "2026-12-01", "C005", "home", "3", "310.00", "cancelled"],
]
LAB7_ORDERS = [(9001, "2026-12-01", "C001", "books", 2, 45.0, "completed"),
               (9004, "2026-12-01", "C004", "books", 1, None, "completed"),
               (9005, "2026-12-01", "C005", "home", 3, 310.0, "cancelled")]


def lab7_contract():
    conn = fresh_conn()
    columns = {row[1] for row in conn.execute('PRAGMA table_info("rejected_orders")')}
    yield {"order_id", "source_file", "reason"} <= columns, "A table rejected_orders has the columns order_id, source_file and reason"
    with scratch() as tmp:
        path = write_orders(tmp, "orders_2026-12-01.csv", LAB7_ROWS)
        load_and_transform(conn, path)
        rejected = {str(row[0]): (row[1], row[2]) for row in
                    conn.execute("SELECT order_id, reason, source_file FROM rejected_orders")}
        yield rejected.get("9002", ("",))[0] == "bad_date", "A row with a date that cannot be read is stored with the reason bad_date"
        yield rejected.get("9003", ("",))[0] == "bad_amount", "A row with an amount that cannot be read is stored with the reason bad_amount"
        yield len(rejected) == 2 and all(source for _, source in rejected.values()), "Only the two bad rows are rejected, each with its source_file"
        orders = [tuple(row) for row in conn.execute(
            "SELECT order_id, order_date, customer_id, category, quantity, amount, status FROM orders ORDER BY order_id")]
        yield orders == LAB7_ORDERS, "Valid rows load into orders exactly as before"
        load_and_transform(conn, path)
        yield count(conn, "orders") == 3 and count(conn, "rejected_orders") == 2, "Loading the same file twice adds no rows to orders or rejected_orders"


def lab7():
    yield has_prediction(7)
    spec = read("SPEC.md") or ""
    heading = re.search(r"^#+\s*Acceptance criteria.*$", spec, re.I | re.M)
    section = spec[heading.end():] if heading else ""
    next_heading = re.search(r"^#+\s", section, re.M)
    items = re.findall(r"^\s*(?:[-*]|\d+[.)])\s+\S", section[:next_heading.start()] if next_heading else section, re.M)
    yield len(items) >= 3, f'SPEC.md has a heading "Acceptance criteria" with 3 or more list items (now: {len(items)})'
    yield len(nonempty_lines(read("PLAN.md"))) >= 5, "PLAN.md exists and has 5 or more non-empty lines"
    try:
        yield from lab7_contract()
    except Exception as error:
        yield False, f"The contract of the lab holds ({type(error).__name__}: {error})"
    yield "rejected" in tests_text().lower(), "A test in tests/ covers rejected rows"
    ok, tail = run_tests()
    yield ok, f"The main test suite passes ({tail})"


# ── Lab 8: a feature, specified ──────────────────────────────────────────────
def lab8():
    yield has_prediction(8, "prediction_1")
    yield has_prediction(8, "prediction_2")
    yield os.path.isdir(".specify"), "The folder .specify/ exists (specify init --here --force --integration claude)"
    complete = [folder for folder in sorted(glob.glob("specs/*/"))
                if all(len(nonempty_lines(read(os.path.join(folder, name)))) >= 5 for name in ("spec.md", "plan.md", "tasks.md"))]
    yield bool(complete), "One folder under specs/ has spec.md, plan.md and tasks.md, each with 5 or more non-empty lines"
    differences = [line for line in (read("notes/lab8.md") or "").splitlines()
                   if re.match(r"\s*[-*]?\s*difference\s*:\s*\S{3,}", line, re.I)]
    yield len(differences) >= 2, f"notes/lab8.md has 2 or more lines that start with `difference:` (now: {len(differences)})"
    code, changed = git("diff", "--stat", "main", "--", "pipeline")
    _, untracked = git("status", "--porcelain", "--", "pipeline")
    yield code == 0 and not changed and not untracked, (
        "No file under pipeline/ differs from main (you wrote no application code)" if code == 0 else
        "No file under pipeline/ differs from main (git could not compare with a branch named main)")


# ── main ─────────────────────────────────────────────────────────────────────
def main():
    if len(sys.argv) != 2 or sys.argv[1] not in [str(lab) for lab in LABS] + list(PARTS):
        print("usage: python3 labs/check.py <N>      N is a lab number from 0 to 8, or a part: 4a, 4b, 4c")
        sys.exit(2)
    lab = sys.argv[1]
    passed, failed = 0, 0
    try:
        for ok, message in globals()[f"lab{lab}"]():
            print(f"  {'[x]' if ok else '[ ]'} {message}")
            if ok:
                passed += 1
            else:
                failed += 1
    except Exception as error:      # broken pipeline code should read as "not yet", not as a crash
        failed += 1
        print(f"  [ ] The check could not finish: {type(error).__name__}: {error}")
    print()
    if failed:
        print(f"NOT YET  lab {lab}: {passed} of {passed + failed} checks pass")
        sys.exit(1)
    print(f"PASS  lab {lab}: all {passed} checks")


if __name__ == "__main__":
    main()
