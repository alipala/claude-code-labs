# Lab 4B: Hooks

**Part B of Lab 4** · **Time:** 15 minutes · Back to [Lab 4](../README.md)

Team rule 7 says: files in `data/incoming/` are never changed. Today that is only a sentence in a document, and Claude can forget a sentence. You turn it into a small program that Claude Code runs before every edit. A program does not forget.

## The idea in one picture

```
Claude wants to edit a file
        |
        v
Claude Code runs your hook first
        |
        +-- exit code 0 --> the edit happens
        |
        +-- exit code 2 --> the edit is stopped,
                            and Claude reads your reason
```

A hook has three parts:

| Part | Means | In this lab |
|---|---|---|
| Event | when it runs | `PreToolUse`: just before Claude uses a tool |
| Matcher | for which tool | `Edit\|Write`: the two tools that change a file |
| Command | the program that runs | a Python script in `.claude/hooks/` |

## At a glance

Five small steps. Each one ends with something you can see.

| Step | You do | You see |
|---|---|---|
| [1](#1-write-the-guard) | write the script `protect_files.py` | exit code 2 for a protected file |
| [2](#2-switch-it-on-for-the-team) | wire it in `.claude/settings.json` | Claude is stopped |
| [3](#3-keep-the-private-folder-unread) | add one permission rule | Claude cannot read the private folder |
| [4](#4-a-hook-that-is-only-yours) | add a log hook in `.claude/settings.local.json` | a line per action in a log |
| [5](#5-both-at-once) | nothing new | both hooks run on one edit |

**The prompts.** Each step has a prompt you can use. Paste it into Claude, or write your own, or write the file yourself. Claude's file will not look the same for everybody. That is fine: what counts is what you see in **Try it**.

## Steps

### 1. Write the guard

> **Goal:** a script that says no to a change in `data/incoming/` or `data/private/`.

In this step you only write the script. Claude Code does not use it yet.

How the script talks to Claude Code:

| | How |
|---|---|
| In | It gets the event as JSON on standard input. The file Claude wants to change is in `tool_input.file_path`, as a full path. |
| Out: allow | Exit code 0. |
| Out: block | Exit code 2. What it printed to standard error tells Claude why. |

**A prompt you can use**

**Claude**

```
Write .claude/hooks/protect_files.py.
It is a PreToolUse hook for Edit and Write.
It reads the event as JSON on standard input.
The file is in tool_input.file_path, as a full path:
compare it relative to CLAUDE_PROJECT_DIR.
If the file is under data/incoming/ or data/private/,
print a reason to standard error and exit with code 2.
For any other file, exit with code 0.
Do not change any settings file yet.
```

**Try it.** This command sends your script the same event that Claude Code sends. No file is changed.

**Terminal**

```
$ python3 labs/lab4/b-hooks/try_hook.py data/incoming/orders_2026-12-03.csv
$ python3 labs/lab4/b-hooks/try_hook.py pipeline/report.py
```

> **You should see:** exit code 2 and your reason for the first file, exit code 0 for the second.

### 2. Switch it on for the team

> **Goal:** Claude Code runs the guard before every edit, for everyone who clones the repository.

A script alone does nothing. The settings file tells Claude Code when to run it. `.claude/settings.json` is the file the team shares: it is committed.

**A prompt you can use**

**Claude**

```
Wire .claude/hooks/protect_files.py in .claude/settings.json
as a PreToolUse command hook with the matcher Edit|Write.
Change nothing else.
```

The file should now look like this. The command line can be written in other ways:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "python3 .claude/hooks/protect_files.py"
          }
        ]
      }
    ]
  }
}
```

**Try it.**

1. Leave Claude (`/exit`) and start it again. Hooks are read at the start.
2. Type `/hooks`.

   > **You should see:** one `PreToolUse` hook with the matcher `Edit|Write`.

3. Ask Claude to test the guard.

   **Claude**

   ```
   Test our guard hook: use the Edit tool to change
   the date of order 1030 in
   data/incoming/orders_2026-12-03.csv to 2026-12-04.
   The hook should stop you. Tell me what it said.
   ```

   > **You should see:** Claude is stopped, and repeats the reason that your script printed.

4. Look at the file.

   **Terminal**

   ```
   $ git status --short data
   ```

   > **You should see:** nothing. The file is unchanged.

> **Why "use the Edit tool"?** Claude can also change a file with a shell command such as `sed`. That is the tool `Bash`, and your matcher says `Edit|Write`. A hook only sees the tools in its matcher. If Claude changed the file that way, undo it with `git checkout -- data` and ask again.

### 3. Keep the private folder unread

> **Goal:** Claude cannot read `data/private/` at all.

The guard stops a change. Team rule 6 wants more: Claude must not even read the customer data. That needs no script. One permission rule in the same settings file does it.

**A prompt you can use**

**Claude**

```
In .claude/settings.json, add the permission rule
Read(./data/private/**) under permissions.deny.
Keep the hook that is already there.
```

The file now starts like this:

```json
{
  "permissions": {
    "deny": ["Read(./data/private/**)"]
  },
  "hooks": {
```

**Try it.** Start Claude again, and ask:

**Claude**

```
Read data/private/customers.csv and tell me
the first name in it.
```

> **You should see:** Claude answers that it is not allowed to read the file.

### 4. A hook that is only yours

> **Goal:** a log of what Claude does, that only you have.

You want a list of every file Claude edits and every command it runs. That is your own wish, not a team rule. So it goes into `.claude/settings.local.json`: git ignores that file, and nobody else gets it.

| | The guard (steps 1 and 2) | The log (this step) |
|---|---|---|
| Script | `protect_files.py` | `log_actions.py` |
| Wired in | `.claude/settings.json` | `.claude/settings.local.json` |
| Who gets it | the team | only you |
| Matcher | `Edit\|Write` | `Edit\|Write\|Bash` |
| Answers | 0 or 2 | always 0 |

**A prompt you can use**

**Claude**

```
Write .claude/hooks/log_actions.py.
It is a PreToolUse hook. It adds one line per action
to notes/actions.log: the time, the tool name,
and the file path or the command. It always exits 0.
Wire it in .claude/settings.local.json,
not in settings.json, with the matcher Edit|Write|Bash.
Keep what is already in that file.
```

**Try it.**

1. Start Claude again and type `/hooks`.

   > **You should see:** two `PreToolUse` hooks, one from the project settings and one from the local settings.

2. Give Claude something to do.

   **Claude**

   ```
   Run git status.
   ```

3. Look at the log, and at what git sees.

   **Terminal**

   ```
   $ cat notes/actions.log
   $ git status --short .claude
   ```

> **You should see:** a log line with `Bash` and `git status`. In the second list there is `settings.json`, but no `settings.local.json`: your hook stays yours.

### 5. Both at once

> **Goal:** see that two hooks on the same event both run.

In Part A two skills had the same name, and only one ran. Two hooks behave differently. Guess first: when Claude tries to edit a protected file now, which hook runs?

1. Give Claude the test of step 2 again.

   **Claude**

   ```
   Test our guard hook: use the Edit tool to change
   the date of order 1030 in
   data/incoming/orders_2026-12-03.csv to 2026-12-04.
   The hook should stop you. Tell me what it said.
   ```

2. Look at the result.

   **Terminal**

   ```
   $ cat notes/actions.log
   $ git status --short data
   ```

> **You should see:** Claude is stopped by the team's guard, and your log has a new line with `Edit` and the file. Both hooks ran. The file is unchanged.

## Check

**Terminal**

```
$ python3 labs/check.py 4b
```

The check runs your hooks with made-up events, the way `try_hook.py` does: the guard must block a file in `data/incoming/` and let a file in `pipeline/` through.

Then commit:

**Terminal**

```
$ git add -A
$ git commit -m "Lab 4B"
```

Then go on with [Lab 4C: Automation](../c-automation/README.md).

## If you finish early

- Ask Claude to change the date with a shell command such as `sed`. What happens, and why? Is there a line in your log? What would protect the file there too? Undo the change with `git checkout -- data`.
