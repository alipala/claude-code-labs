# Lab 7: One feature, end to end

**Session:** 7, Development Workflows · **Time:** 40 minutes

## Goal

Take one feature from a vague request to reviewed code: interview, spec, plan, build, review. Every step leaves a file that you can read and correct before the next step starts.

The request, as it arrived:

> Rows that fail validation should not just disappear.

Today a row with an unreadable date or amount is skipped with a warning in the log. Part of the solution is already decided, so that every team's result can be checked. This is the fixed contract:

- A table `rejected_orders` with at least the columns `order_id`, `source_file` and `reason`.
- A row whose date cannot be read is stored there with the reason `bad_date`.
- A row whose amount cannot be read is stored there with the reason `bad_amount`.
- Valid rows load into `orders` exactly as before.
- Loading the same file twice adds no rows to `orders` or to `rejected_orders`.

The check script creates a fresh database with `pipeline.db.connect()`, then calls `extract.load_file(conn, path)` and `transform.transform_orders(conn)`. So the new table belongs in `sql/schema.sql`, and those two functions must fill it. Everything else is yours to decide in the spec.

## Start here

```
$ git switch main
$ git switch -c lab7
```

## Predict first

This is task 1. Write down one question that the request does not answer. Put it into `notes/lab7.md`:

```
prediction: <one question the request leaves open>
```

## Tasks

2. Let Claude interview you, then write the spec.

   ```
   $ claude
   ```

   > Read labs/lab7/README.md for a request and its fixed contract. Interview me until you could write the spec, then write it to SPEC.md. The spec needs a heading "Acceptance criteria" with at least three items that a test can check.

   **Done when:** `SPEC.md` exists, it has the heading "Acceptance criteria", and your question from task 1 has an answer in it.

3. Plan in plan mode, and edit the plan before you approve it.

   > /plan implement SPEC.md

   Press `Ctrl+G` to open the plan in your editor. Change at least one thing: remove a step you do not want, or add one that is missing. Ask Claude to save the plan before it starts:

   > Save this plan as PLAN.md. Then wait for my approval.

   **Done when:** `PLAN.md` exists, holds at least one change of yours, and you have approved it.

4. Build until the acceptance tests pass, then ask for a review.

   > Implement PLAN.md. Write a test in tests/ for every acceptance criterion in SPEC.md, and work until python3 -m unittest passes. Then load labs/lab7/orders_with_errors.csv into a temporary database and show me what is in orders and in rejected_orders.

   > /code-review

   **Done when:** the tests pass, and for every review finding you have decided: fix it, or leave it and say why.

## Check

```
$ python3 labs/check.py 7
```

PASS means: `SPEC.md` has acceptance criteria, `PLAN.md` has real steps, the five points of the contract hold on a fresh database, a test in `tests/` covers rejected rows, and the main test suite passes. The check loads its own file with good and bad rows, so it tests your code, not your notes.

When the check says PASS, save your work on this branch, so that the next lab starts from a clean `main`:

```
$ git add -A
$ git commit -m "Lab 7"
```

## If you have time

- Order 2009 in `labs/lab7/orders_with_errors.csv` has a bad date and a bad amount. Which reason did your code store, and does the spec say so?
- Ask Claude to log the number of rejected rows at the end of a run.
