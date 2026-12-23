# Lab 3: Write the instructions

**Session:** 3, Context Engineering · **Time:** 35 minutes

First you watch a "kitchen sink" session fill the context window. Then you give Claude the same small task twice: once with no instructions, and once after you wrote a `CLAUDE.md`. You compare the two results.

The team has made three decisions. Claude does not know them yet:

| # | Decision |
|---|---|
| 1 | SQL uses `?` placeholders, and lives only in `sql/` or `pipeline/db.py`. |
| 2 | Code logs with `logging`, never with `print()`. |
| 3 | New tests build their database with `tests/helpers.make_db()`. |

## At a glance

| Step | You do | You end with |
|---|---|---|
| [1](#1-a-kitchen-sink-session) | Fill one session with unrelated questions, then `/clear` | two numbers in `notes/lab3.md` |
| [2](#2-run-the-task-without-instructions) | Give Claude a task, with no instructions | `notes/lab3-before.diff` |
| [3](#3-write-claudemd) | Write a short `CLAUDE.md` | `CLAUDE.md` |
| [4](#4-add-a-rule-that-loads-only-for-sql) | Write a rule that loads only for SQL | `.claude/rules/sql.md` |
| [5](#5-run-the-same-task-again) | Give Claude the same task again, and compare | `notes/lab3-after.diff` |

**Where to type.** Every command block has a label:

- **Terminal:** type it in a VS Code terminal, without the `$`.
- **Claude:** type it into Claude Code.

## Before you start

**Terminal**

```
$ git switch main
$ git switch -c lab3
$ mkdir -p notes
```

There is no `CLAUDE.md` yet. You write it in this lab.

> **Important:** do not commit until the end of the lab.

## Steps

### 1. A kitchen sink session

> **Goal:** see how unrelated tasks fill the context window, and how `/clear` empties it.

A kitchen sink session piles unrelated tasks into one chat. Everything stays in the context window, and the old tasks compete for attention with the new one.

1. Start `claude` and type `/context`. It shows how many tokens are in use, and what fills them.
2. **Task:** in the same session, ask Claude three things that have nothing to do with each other:
   - what `pipeline/extract.py` does
   - a summary of `docs/team-rules.md`
   - which file in `tests/` has the most tests
3. Type `/context` again. Write the number of tokens in use into `notes/lab3.md`:

   ```
   tokens_kitchen_sink: <tokens in use, as /context shows it>
   ```

4. Type `/clear`, which starts the conversation fresh, and `/context` once more. Write the second number:

   ```
   tokens_after_clear: <tokens in use>
   ```

> **You should see:** the second number is smaller than the first.

> **In real work:** type `/clear` between unrelated tasks.

### 2. Run the task without instructions

> **Goal:** save what Claude writes when it knows none of the three decisions.

You are in a clean session now, and there is no `CLAUDE.md`.

1. Type this task exactly. It is the same task in step 5, so that you can compare.

   **Claude**

   ```
   Add a function top_customers(conn, date, n) to pipeline/report.py that returns the n customers with the highest revenue on that date, with a test.
   ```

2. When Claude is done, leave with `/exit`.
3. Save what it changed.

   **Terminal**

   ```
   $ python3 labs/lab3/save_diff.py before
   ```

> **You should see:** "Saved notes/lab3-before.diff". The script saves the changes in that file and puts the code back as it was.

### 3. Write CLAUDE.md

> **Goal:** a short file that tells Claude what it cannot find in the code.

1. Start `claude` and type `/init`. Claude writes a first `CLAUDE.md`.
2. **Task:** open it in VS Code and make it short, 10 to 30 lines.

| It must have | Example |
|---|---|
| the test command | `python3 -m unittest` |
| the three team decisions, with at least one **never** line | "Never use `print()`." |
| real paths | `pipeline/db.py`, `tests/helpers.make_db()` |

Delete:

- every line Claude could find in the code by itself
- every line that says nothing, like "write clean code"

### 4. Add a rule that loads only for SQL

> **Goal:** a rule that takes no room in the context until Claude works on SQL.

A rule file in `.claude/rules/` with a `paths` header loads only when Claude works on a matching file:

```markdown
---
paths:
  - "<a file pattern>"
---
<the rule>
```

**Task:** create `.claude/rules/sql.md`. It:

- loads only for the files in `sql/` and for `pipeline/db.py`
- says how SQL is written in this team

> **Note:** you only write this one file. `pipeline/db.py` stays as it is: you name it in `paths`.

### 5. Run the same task again

> **Goal:** see what loads when, then run the task with instructions and compare.

#### 5a. What is loaded?

1. Leave Claude with `/exit` and start `claude` again. A new session reads `CLAUDE.md` from the start.
2. Type `/context all` and look under **Memory files**. That is where Claude lists the instruction files it loaded.

| File | In the list? | Why |
|---|---|---|
| `CLAUDE.md` | yes | It loads at the start of every session. |
| `.claude/rules/sql.md` | no | It loads later, when Claude reads or changes a matching file. The list shows only what loads at the start. |

3. See the rule load. Ask Claude:

   **Claude**

   ```
   Which rules about SQL do you have, and from which file? Do not open any file.
   ```

   It names only `CLAUDE.md`. Now ask:

   **Claude**

   ```
   Read @sql/daily_sales.sql. Which rules about SQL do you have now, and from which file?
   ```

> **You should see:** this time Claude also names `.claude/rules/sql.md`. The rule loaded when it was needed.

#### 5b. The same task

1. Type `/clear`, so that the task starts in a clean session, as in step 2.
2. Type exactly the same task as in step 2.
3. When Claude is done, leave with `/exit` and save.

   **Terminal**

   ```
   $ python3 labs/lab3/save_diff.py after
   ```

> **You should see:** "Saved notes/lab3-after.diff".

#### 5c. Compare

1. In the VS Code Explorer, click `notes/lab3-before.diff`.
2. Right-click `notes/lab3-after.diff` and choose **Open to the Side**. The two files are now side by side.
3. Search each file with `Ctrl+F` (Mac: `Cmd+F`):

| Decision | Search for | Followed when |
|---|---|---|
| 1 SQL | `SELECT` | it is in `pipeline/db.py` or `sql/`, with `?` |
| 2 Logging | `print(` | there is no added `print(` line |
| 3 Test database | `make_db` | the new test calls `make_db()` |

For each of the three decisions: did Claude follow it before? And now?

## Check

**Terminal**

```
$ python3 labs/check.py 3
```

PASS means:

- `/clear` made the context smaller
- both diffs are saved
- `CLAUDE.md` is short and specific: a test command, a "never", a real path, no filler
- your rule file matches real files
- the `after` diff has no `print(`

> **If a diff line fails:** the check reads `notes/lab3-before.diff` and `notes/lab3-after.diff`. Run `save_diff.py` after Claude finished the task, not before.

## Save your work

**Terminal**

```
$ git add -A
$ git commit -m "Lab 3"
```

## If you finish early

- Delete one line of `CLAUDE.md` that you think changes nothing. Run the task once more: were you right?
- Type `/memory` to see which instruction files Claude loaded.
