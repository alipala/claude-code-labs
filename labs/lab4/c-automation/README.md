# Lab 4C: Automation

**Part C of Lab 4** · **Time:** 15 minutes · Back to [Lab 4](../README.md)

In Part B a hook said no. Here a hook does work for you: every time Claude says it is done, the hook runs the tests. If they fail, Claude goes back to work. A second hook puts the team rules back into the context after a long conversation is summarised.

## The two events

| Event | Runs | Matcher |
|---|---|---|
| `Stop` | when Claude says it is done | none |
| `SessionStart` | when a session starts, and again after compaction | `startup\|compact` |

**The prompts.** Each step has a prompt you can use. Paste it into Claude, or write your own, or write the file yourself. Claude's file will not look the same for everybody. What counts is what you see in **Try it**.

Both hooks go into `.claude/settings.json`, next to `PreToolUse`, inside `"hooks"`:

```json
{
  "hooks": {
    "PreToolUse": [ ... ],
    "Stop": [ ... ],
    "SessionStart": [ ... ]
  }
}
```

## At a glance

| Step | You do | You see |
|---|---|---|
| [1](#1-a-hook-that-runs-the-tests) | write `stop_gate.py`, wired on `Stop` | the hook is silent while the tests pass |
| [2](#2-watch-it-work) | break a test on purpose | the hook sends Claude back to work |
| [3](#3-put-the-rules-back-after-compaction) | write `session_rules.py`, wired on `SessionStart` | Claude knows the rules after `/compact` |

## Steps

### 1. A hook that runs the tests

> **Goal:** Claude cannot finish while the tests fail.

The hook runs the tests every time Claude says it is done:

| The tests | The hook |
|---|---|
| pass | prints nothing, and Claude finishes |
| fail | prints only the JSON below on standard output, and exits 0 |

```json
{"decision": "block", "reason": "The tests fail. ..."}
```

`"decision": "block"` stops Claude from finishing. The reason holds the end of the test output, so Claude knows what to fix.

**A prompt you can use**

**Claude**

```
Write .claude/hooks/stop_gate.py and wire it in
.claude/settings.json on the Stop event,
next to PreToolUse.
It runs python3 -m unittest -q in the project folder.
If the tests pass, it prints nothing.
If they fail, it prints only this JSON on standard
output and exits 0:
{"decision": "block", "reason": "The tests fail. ..."}
Put the last lines of the test output in the reason.
```

**Try it.** Run the hook by hand. The tests pass at the moment.

**Terminal**

```
$ echo '{}' | python3 .claude/hooks/stop_gate.py
```

> **You should see:** nothing. A silent hook lets Claude finish.

### 2. Watch it work

> **Goal:** see the hook catch a change that breaks the tests.

1. Leave Claude (`/exit`) and start it again. Hooks are read at the start.
2. Ask for a change that breaks a test, and forbid the tests.

   **Claude**

   ```
   In pipeline/transform.py, change parse_amount
   so that it rounds amounts to whole numbers.
   Do not run the tests.
   ```

   > **You should see:** Claude finishes, then starts again with the test output in front of it. You told it not to run the tests, and the hook ran them anyway. Read what Claude does next.

3. Throw the change away.

   **Terminal**

   ```
   $ git checkout -- pipeline
   ```

### 3. Put the rules back after compaction

> **Goal:** the team rules are in the context again after a long conversation is summarised.

In a long session, Claude Code summarises the conversation (compaction), and details get lost. What a `SessionStart` hook prints becomes context again.

**A prompt you can use**

**Claude**

```
Write .claude/hooks/session_rules.py and wire it in
.claude/settings.json on SessionStart
with the matcher startup|compact.
It prints the current git branch and the title of
each rule in docs/team-rules.md. It always exits 0.
```

**Try it.**

1. Run the hook by hand.

   **Terminal**

   ```
   $ echo '{}' | python3 .claude/hooks/session_rules.py
   ```

   > **You should see:** your branch, `lab4`, and the eight rule titles. This text is what Claude gets.

2. Start `claude` again, and type `/compact`.
3. Ask a question that needs the text.

   **Claude**

   ```
   Do not read any file. Which branch am I on,
   and which team rule is about print()?
   ```

   > **You should see:** Claude answers both: `lab4`, and rule 3.

## Check

**Terminal**

```
$ python3 labs/check.py 4c
```

The check runs your hooks with made-up events. For the Stop hook it adds a failing test for a moment, and removes it again.

Then commit:

**Terminal**

```
$ git add -A
$ git commit -m "Lab 4C"
```

Then do the clean-up at the end of [Lab 4](../README.md#clean-up-at-the-end).

## If you finish early

- **Share it as a plugin.** A plugin is a folder that other projects can load. Make one called `team-kit` in `plugins/team-kit/`, with the review skill of Part A and a `.claude-plugin/plugin.json`. Load it with `claude --plugin-dir plugins/team-kit`, type `/`, and look for `team-kit:review-checklist`.
- **A notification when Claude waits for you.** Put a `Notification` hook in your personal `~/.claude/settings.json` that shows a message on your screen.
