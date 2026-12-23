# Lab 1: First conversations

**Session:** 1, Fundamentals · **Time:** 25 minutes

You meet a project you have never seen, and you get to know it by asking Claude. You practise the habits from the session: show Claude the right code, check its answers, and decide yourself which changes to keep. You write the questions in your own words.

You write three short lines into a notes file. The check runs the real code and compares.

## At a glance

| Step | You practise | Where | You write into the notes |
|---|---|---|---|
| [1](#1-ask-about-one-file) | asking about a file | VS Code chat panel | |
| [2](#2-show-claude-the-exact-code) | selecting the code you mean | VS Code chat panel | |
| [3](#3-find-the-entry-point) | pointing at a file with `@` | Claude in a terminal | `entry_point` |
| [4](#4-run-a-command-yourself) | running a command with `!` | Claude in a terminal | `test_count` |
| [5](#5-make-claude-check-not-guess) | making Claude run the code | Claude in a terminal | `first_file_rows` |
| [6](#6-accept-reject-or-refine) | saying No to a change | Claude in Manual mode | |

**Where to type.** Every command block has a label:

- **Terminal:** type it in a VS Code terminal, without the `$`.
- **Claude:** type it into Claude Code.

## Before you start

**Terminal**

```
$ git switch main
$ git switch -c lab1
$ mkdir -p notes
```

Create the file `notes/lab1.md`. Every answer in this lab is one line in it, in the form `key: value`.

## Steps

### 1. Ask about one file

> **Goal:** get a first picture of a file, and check Claude's answer against the file itself.

1. In VS Code, open `pipeline/transform.py`.
2. Click the Claude icon at the top right to open the chat panel.
3. **Task:** ask Claude what this file does.
4. Read the top of the file yourself (the docstrings).

Does Claude's answer match what you read?

### 2. Show Claude the exact code

> **Goal:** see that Claude answers about the code you select.

1. Select the function `parse_date` in the editor, only that function. Claude sees the text you select.
2. **Task:** ask Claude to explain it step by step.

Compare with step 1: one answer is about the file, the other about one function.

### 3. Find the entry point

> **Goal:** point Claude at a file with `@`, and find out where the pipeline starts.

1. Open a terminal in VS Code and start Claude there.

   **Terminal**

   ```
   $ claude
   ```

2. You point at a file by typing `@` and its path, for example `@pipeline/run.py`.
3. **Task:** find out which module starts the pipeline, and how you start it.
4. Write it into `notes/lab1.md`:

   ```
   entry_point: <the module that starts the pipeline>
   ```

### 4. Run a command yourself

> **Goal:** run a command without leaving Claude, so that Claude sees the output too.

A line that starts with `!` runs in your shell, and Claude sees the output.

1. Type:

   **Claude**

   ```
   ! python3 -m unittest
   ```

2. The last lines say how many tests ran. Write the number into `notes/lab1.md`:

   ```
   test_count: <the number of tests>
   ```

### 5. Make Claude check, not guess

> **Goal:** get an answer that comes from running the code, not from reading it.

1. **Task:** find out how many rows `load_file` reads from the first file in `data/incoming/`. Ask in a way that makes Claude run the code instead of guessing.
2. Watch Claude run a command before it answers.
3. Write the number into `notes/lab1.md`:

   ```
   first_file_rows: <the number of rows>
   ```

### 6. Accept, reject, or refine

> **Goal:** see that in Manual mode nothing changes without your Yes, and that a No with a reason makes Claude try again.

1. Leave Claude with `/exit` and start it in Manual mode, where Claude asks before every change.

   **Terminal**

   ```
   $ claude --permission-mode manual
   ```

2. **Task:** ask Claude to add a docstring example to `parse_amount()` in `pipeline/transform.py`.
3. Claude shows the change and asks you. Choose **No** and tell it what to do differently. Claude tries again: this is iterating.
4. When it asks the second time, choose **No** again, so that the code stays as it was.
5. Look at the result.

   **Terminal**

   ```
   $ git status
   ```

> **You should see:** no changed file in `pipeline/`.

> **If Claude shows a list of choices instead of a change:** your request was too wide. Name the function, and say what you want added.

## Check

**Terminal**

```
$ python3 labs/check.py 1
```

PASS means the three facts in your notes are true for the code as it is now.

## Save your work

There is nothing to commit in this lab: the code is unchanged, and your notes are in `notes/`, which git ignores. They stay on your machine.

## If you finish early

- Press `Ctrl+O` in Claude to see every file it read and every command it ran.
- Find out what happens to a row when its date cannot be read, and where in the code Claude found the answer.
- Press `Shift+Tab` a few times and watch the mode name change under the prompt box.
