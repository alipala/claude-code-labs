# Lab 8: A feature, specified

**Session:** 8, SDD with GitHub Spec Kit · **Time:** 40 minutes

## Goal

Specify a feature with Spec Kit, and check what it wrote against reality. You write no application code. Your work is to read each document and find where it does not match the real project.

The feature:

> A weekly sales summary per category, with the change against the week before.

## Start here

This lab needs **uv** and **GitHub Spec Kit**. Install uv from https://docs.astral.sh/uv/, then Spec Kit:

```
$ uv tool install specify-cli
$ specify version
```

Start on a new branch with a clean working tree:

```
$ git switch main
$ git switch -c lab8
$ git status
$ specify init --here --force --integration claude
```

On Windows, add `--script py` to the last command if PowerShell 7 is not installed.

After this, the Spec Kit commands are available in Claude Code as skills. Their names have hyphens: `/speckit-specify`, `/speckit-clarify`, `/speckit-plan`, `/speckit-tasks`, and the optional `/speckit-analyze`.

## Predict first

This is task 1. Before you run anything in Claude: name two things the spec will leave open or get wrong. Write two lines into `notes/lab8.md`:

```
prediction_1: <something the spec will leave open or get wrong>
prediction_2: <another one>
```

## Tasks

2. Write the spec, then let Spec Kit ask its questions.

   ```
   $ claude
   ```

   > /speckit-specify A weekly sales summary per category, with the change against the week before.

   > /speckit-clarify

   When you answer a question and you do not really know the answer, put the word "guess" into your answer. A guess that looks like a decision is the most expensive kind of mistake in a spec.

   **Done when:** a folder `specs/001-...` holds `spec.md`, and every answer that was a guess is marked with the word "guess".

3. Create the plan, then check its claims against the real code.

   > /speckit-plan

   Read `plan.md` in the same folder. For every table name, function name and file path it mentions, check that it exists in this repository. Write each difference as its own line into `notes/lab8.md`:

   ```
   difference: <what the plan says> / <what the code really has>
   difference: <the next one>
   ```

   If the plan gets every name right, look for what it assumes without saying so, for example on which day a week starts.

   **Done when:** `notes/lab8.md` has at least two `difference:` lines, and you have checked each one in the code yourself.

4. Create the tasks, then check the ones that are marked as parallel.

   > /speckit-tasks

   Read `tasks.md`. For every group of tasks that is marked as parallel: do they really not edit the same file?

   **Done when:** you have checked every parallel group and can name one pair that is safe, or one that is not.

Stop here. Do not build the feature: the check fails if a file under `pipeline/` has changed.

## Check

```
$ python3 labs/check.py 8
```

PASS means: `.specify/` exists, one folder under `specs/` holds `spec.md`, `plan.md` and `tasks.md`, your notes have two predictions and at least two differences, and no file under `pipeline/` differs from `main`.

When the check says PASS, save your work on this branch, so that the next lab starts from a clean `main`:

```
$ git add -A
$ git commit -m "Lab 8"
```

## If you have time

Run the optional consistency check and compare its findings with your own list:

> /speckit-analyze
