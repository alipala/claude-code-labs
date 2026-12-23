# Lab 4A: Skills

**Part A of Lab 4** · **Time:** 15 minutes · Back to [Lab 4](../README.md)

You build two skills for the team: one that only a person starts, and one that Claude starts by itself. Then you make a personal copy of one of them, and find out which copy runs.

## What a skill is

A skill is a folder with a file called `SKILL.md` in it. The folder name is the skill name:

```markdown
---
description: <what the skill is for>
---
<the recipe: what Claude does>
```

| Part | Where | Means |
|---|---|---|
| Header | between the `---` lines | what the skill is for, and who may start it |
| Recipe | the rest of the file | the steps Claude follows |

**The prompts.** Steps 1 and 2 have a prompt you can use. Paste it into Claude, or write your own, or write the file yourself. Claude's file will not look the same for everybody. What counts is what you see in **Try it**.

## At a glance

| Step | You build | Who starts it |
|---|---|---|
| [1](#1-a-skill-that-you-start-release-notes) | `.claude/skills/release-notes/SKILL.md` | only you, with `/release-notes` |
| [2](#2-a-skill-that-claude-starts-review-checklist) | `.claude/skills/review-checklist/SKILL.md` | Claude, when a request fits |
| [3](#3-a-personal-copy-which-one-wins) | a personal copy of `release-notes` | you find out which copy runs |

## Steps

### 1. A skill that you start: `/release-notes`

> **Goal:** a skill that runs only when a person types its name.

You create `.claude/skills/release-notes/SKILL.md`.

What the skill does:

- It drafts release notes from the last 15 commits of the sample history.
- It groups them under Added, Changed and Fixed.
- It writes one plain line per commit, with no commit hashes.

Two things it needs:

| So that | Put this in `SKILL.md` |
|---|---|
| only a person can start it | in the header: `disable-model-invocation: true` |
| Claude gets the real list of commits | in the recipe: `` !`git log --oneline -15 origin/release-history` `` |

> **Note:** a `!` with a command in backticks runs before Claude reads the skill, and its output takes the place of the line.

> **Where the commits are:** `main` has one commit. The sample history of the project is on its own branch, `release-history`, and your clone has it as `origin/release-history`. You stay on your `lab4` branch. To see the list yourself, run `git log --oneline -15 origin/release-history` in a terminal. If git answers "unknown revision", run `git fetch` first.

**A prompt you can use**

**Claude**

```
Create the skill .claude/skills/release-notes/SKILL.md.
It drafts release notes from the last 15 commits of
the sample history. The recipe has this line:
!`git log --oneline -15 origin/release-history`
Group the commits under Added, Changed and Fixed,
one plain line each, with no commit hashes.
Only a person may start it: put
disable-model-invocation: true in the header.
```

**Try it.** Leave Claude (`/exit`), start it again, and type `/release-notes`.

> **You should see:** release notes made from the real commits, without hashes.

### 2. A skill that Claude starts: `review-checklist`

> **Goal:** a skill that Claude loads by itself, because the request fits its description.

You create `.claude/skills/review-checklist/SKILL.md`.

What the skill does:

- It reviews files against `docs/team-rules.md`.
- It answers as a table with the columns Rule, Result and Where.
- It changes no file.

Two things it needs:

| So that | Put this in `SKILL.md` |
|---|---|
| Claude can start it | no `disable-model-invocation` in the header |
| Claude starts it at the right moment | a `description` with the words people use when they ask for a review |

Claude loads a skill when a request matches its `description`. The description is the only part Claude sees before it decides.

**A prompt you can use**

**Claude**

```
Create the skill .claude/skills/review-checklist/SKILL.md.
It reviews the files I name against docs/team-rules.md
and answers as a table with the columns Rule, Result
and Where. It changes no file.
Claude should load it by itself when someone asks to
review, check or look over code: write the description
with those words.
```

**Try it.**

1. Type `/clear`.
2. Ask for a review of `pipeline/report.py` in your own words, without the skill name. For example:

   **Claude**

   ```
   Can you look over pipeline/report.py?
   ```

> **You should see:** a table with one row per team rule.

> **If not:** find out whether the skill was used, improve its description, and try again.

### 3. A personal copy: which one wins?

> **Goal:** see which skill runs when two have the same name.

1. Copy the skill to your personal folder.

   **Terminal**

   ```
   $ mkdir -p ~/.claude/skills
   $ cp -R .claude/skills/release-notes ~/.claude/skills/
   ```

2. Open the copy, `~/.claude/skills/release-notes/SKILL.md`. Find the line that says to leave out the commit hashes, and turn it round: "Start each line with the commit hash." Save the file. Now the two copies differ in one line.
3. Leave Claude (`/exit`), start it again, and type `/release-notes`. Hashes or no hashes? Hashes mean the personal copy ran. No hashes mean the project copy ran.
4. Write what you saw into `notes/lab4.md`:

   ```
   which_ran: <project or personal>
   ```

5. Delete the personal copy.

   **Terminal**

   ```
   $ rm -r ~/.claude/skills/release-notes
   ```

## Check

**Terminal**

```
$ python3 labs/check.py 4a
```

Then commit:

**Terminal**

```
$ git add -A
$ git commit -m "Lab 4A"
```

Then go on with [Lab 4B: Hooks](../b-hooks/README.md).

## If you finish early

- Let Claude interview you about a task your team repeats every week, and turn the answers into a skill in `.claude/skills/`.
- Add `context: fork` to the header of `review-checklist`. It now runs in a separate helper, and only its answer comes back. Compare `/context` before and after.
- `labs/lab4/a-skills/profile.py` profiles the order files. Make a skill `profile-file` that runs it on the file the user names. Put the script inside the skill folder, in `scripts/`.
