# Lab 4: Skills, hooks, and automation

**Session:** 4, Skills, Hooks, and Automation · **Time:** 45 minutes, in three parts of 15

| | What it is | When it runs |
|---|---|---|
| **Skill** | advice: a recipe for Claude | when a request fits, or when you start it |
| **Hook** | a program | every time its event happens, whatever Claude thinks |

## At a glance

Do the parts in order, on one branch.

| Part | README | You build | Check |
|---|---|---|---|
| A | [a-skills](a-skills/README.md) | Two skills for the team, and a personal copy of one of them | `4a` |
| B | [b-hooks](b-hooks/README.md) | A team hook that protects files, and a hook that is only yours | `4b` |
| C | [c-automation](c-automation/README.md) | A hook that runs the tests when Claude says it is done, and one that puts the rules back after compaction | `4c` |

**Where to type.** Every command block has a label:

- **Terminal:** type it in a VS Code terminal, without the `$`.
- **Claude:** type it into Claude Code.

**How a step works.** A step that builds something has three things:

| | What it is |
|---|---|
| **Goal** | one sentence: what is true when the step is done |
| **A prompt you can use** | paste it into Claude, or write your own, or write the file yourself |
| **Try it** | what to type, and what you should see |

If you do not see it, stay in the step. The next step builds on it.

## Who gets it? The folder decides

| Where you put it | Who gets it | Name |
|---|---|---|
| `~/.claude/` in your home folder | Only you, in every project | personal |
| `.claude/` in the repository | Everyone who clones the repository | project |
| `.claude/settings.local.json` | Only you, only in this repository; git ignores it | local |

Two rules you will see for yourself:

| | Rule | You see it in |
|---|---|---|
| **Skills** | **One wins.** Two skills with the same name: the personal one wins over the project one. | Part A, step 3 |
| **Hooks** | **All run.** A team hook and your own hook on the same event both run. | Part B, step 5 |

## Before you start

**Terminal**

```
$ git switch main
$ git switch -c lab4
$ mkdir -p notes
```

Start `claude` in the top folder of the repository, the one with `README.md`.

> **Tip:** when a new skill or hook does not seem to work, leave Claude with `/exit` and start it again.

Two commands show what is active:

| Type in Claude | Shows |
|---|---|
| `/` | the skills you can start |
| `/hooks` | the hooks, and where each one comes from |

## Check

**Terminal**

```
$ python3 labs/check.py 4a        part A
$ python3 labs/check.py 4b        part B
$ python3 labs/check.py 4c        part C
$ python3 labs/check.py 4         all three
```

Commit after each part:

**Terminal**

```
$ git add -A
$ git commit -m "Lab 4A"
```

## Clean up at the end

Git ignores `.claude/settings.local.json`, so it stays when you switch branches, and its hook would follow you into the next labs. Delete it:

**Terminal**

```
$ rm .claude/settings.local.json
```

Part A asks you to delete the personal skill too. `ls ~/.claude/skills` shows whether it is gone.
