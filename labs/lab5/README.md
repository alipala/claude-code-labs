# Lab 5: A gate and two parallel changes

**Session:** 5, Agentic Workflows · **Time:** 35 minutes

## Goal

Run Claude without watching: first as a review gate where a script decides, then as two sessions working at the same time. In both parts, your job is to decide what counts as a result you can trust.

## Start here

```
$ git switch main
$ git switch -c lab5
```

## Predict first

The gate asks Claude for a verdict: ALLOW or BLOCK. What should happen when the gate returns no verdict at all? Write one line into `notes/lab5.md`:

```
prediction: <what the script should do when there is no verdict>
```

## Tasks

**Part 1: the gate (15 minutes)**

1. Read `docs/team-rules.md` and `labs/lab5/sample.diff`.

   **Done when:** you can name the two team rules that the sample diff breaks.

2. Fill the three blanks in `labs/lab5/gate.py`. Each one is marked `TODO`. Do it yourself or with Claude, and delete the word `TODO` from a comment when its blank is filled.

   - `SCHEMA`: a JSON Schema for an object with `verdict` (exactly `"ALLOW"` or `"BLOCK"`) and `reasons` (a list of strings). Both are required.
   - `ALLOWED_TOOLS`: the tools Claude may use, as one string. A reviewer reads; it does not edit and it does not run shell commands.
   - `MAX_TURNS`: a small number, 10 at most.

   ```
   $ python3 labs/lab5/gate.py --dry-run
   ```

   **Done when:** the dry run prints a `claude -p` command with `--output-format json`, `--json-schema`, `--allowedTools` and `--max-turns`.

3. Run the gate on the sample diff.

   ```
   $ python3 labs/lab5/gate.py --diff labs/lab5/sample.diff; echo "exit code: $?"
   ```

   **Done when:** you see a verdict and an exit code, and the run is saved as a JSON file in `labs/lab5/runs/`. Open the file and find `structured_output`.

**Part 2: two changes at the same time (20 minutes)**

4. Build two independent changes in two worktrees. Open two terminals in the repository folder.

   Terminal 1:

   ```
   $ claude --worktree top-categories
   ```

   > Add top_categories(conn, date, n) to pipeline/report.py. It returns the n categories with the highest revenue on that date, highest first, as a list of dicts with the keys category and revenue. Follow docs/team-rules.md. Add tests in tests/, run python3 -m unittest, then commit.

   Terminal 2:

   ```
   $ claude --worktree skip-loaded-files
   ```

   > Change pipeline/extract.py so that load_file records the name of each loaded file in a new table load_log. A file that is already recorded is skipped: load_file loads nothing and returns 0. Follow docs/team-rules.md. Add tests in tests/, run python3 -m unittest, then commit.

   Each session works in its own copy of the code, on its own branch. If Claude asks about the worktree when you leave a session, keep it: its branch holds the commit you need.

   **Done when:** both sessions report passing tests and a commit.

5. Merge both branches into `lab5` and run the tests. `git branch` shows the names of the two new branches.

   ```
   $ git branch
   $ git merge worktree-top-categories
   $ git merge worktree-skip-loaded-files
   $ python3 -m unittest
   ```

   If git reports a conflict, both sessions changed the same place in a file. Ask Claude:

   > Resolve the merge conflict. Keep both changes. Then run python3 -m unittest.

   **Done when:** both changes are on your branch and the tests pass.

6. Run the gate on the result. With no `--diff`, it reviews your branch against `main`.

   ```
   $ python3 labs/lab5/gate.py; echo "exit code: $?"
   ```

   **Done when:** you have a verdict for your own work. If it is BLOCK, read the reasons and decide whether the gate is right.

## Check

```
$ python3 labs/check.py 5
```

PASS means: the gate has no blank left, its dry run prints a correct command, the schema allows only ALLOW or BLOCK, the tool list cannot edit or run commands, the turn limit is small, one real run with a verdict is saved, both changes behave as described on a fresh database, and the main test suite passes.

When the check says PASS, save your work on this branch, so that the next lab starts from a clean `main`:

```
$ git add -A
$ git commit -m "Lab 5"
```

## If you have time

Set `MAX_TURNS` to 1 and run the gate on the sample diff again. Which verdict do you get, and which exit code? Compare this with your prediction, then set the number back.
