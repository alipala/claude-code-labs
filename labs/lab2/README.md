# Lab 2: Bug hunt

**Session:** 2, Prompt Engineering · **Time:** 35 minutes

Some tests fail. You fix the bugs behind them, find one more bug that no test catches, and then add a small feature. You write every prompt yourself, with the techniques from the session.

## At a glance

| Step | You practise | You end with |
|---|---|---|
| [1](#1-fix-the-first-bug-with-an-effective-prompt) | four techniques in one prompt | one failing test fixed |
| [2](#2-fix-until-green) | the loop: fix, test, repeat | every Lab 2 test green |
| [3](#3-find-the-hidden-bug-in-plan-mode) | plan mode, and a test before the fix | the hidden bug fixed, with a test |
| [4](#4-a-new-feature-with-context-task-format) | a prompt with Context, Task, Format | `category_share`, and your prompt in `notes/lab2.md` |

**Where to type.** Every command block has a label:

- **Terminal:** type it in a VS Code terminal, without the `$`.
- **Claude:** type it into Claude Code.

## Before you start

**Terminal**

```
$ git switch main
$ git switch -c lab2
$ mkdir -p notes
$ python3 -m unittest discover -s labs/lab2/tests -t .
```

> **You should see:** several failing tests.

This lab has two sets of tests:

| Command | Runs |
|---|---|
| `python3 -m unittest discover -s labs/lab2/tests -t .` | the tests of this lab, in `labs/lab2/tests/`. Some fail. |
| `python3 -m unittest` | the main tests, in `tests/`. They pass, and must keep passing. |

Two rules for the whole lab:

- **Never change a file in `labs/lab2/tests/`.** Fix the code, not the tests. The check notices a changed test file.
- **Paste error messages exactly.** Do not describe them in your own words.

## Steps

### 1. Fix the first bug with an effective prompt

> **Goal:** fix one bug, the one behind one test, with one good prompt.

The session showed four techniques:

| Technique | Your prompt says |
|---|---|
| Narrow the target | which test, which file, which function |
| Set the boundaries | what must not change |
| Point the way | where Claude should look first |
| Define "done" | how you both know it is finished |

**Task:** the test `test_amount_with_thousands_dot_and_decimal_comma` fails. Start `claude` and write one prompt that uses all four techniques to fix it. `docs/mapping.md` says how the source files write amounts.

> **You should see:** Claude changes the code and runs the tests. Fewer tests fail than before. The rest is for step 2.

### 2. Fix until green

> **Goal:** let Claude work in a loop until no test fails.

The loop from the session:

1. ask for a fix
2. run the tests
3. give Claude the new failure
4. repeat until every test is green

Claude can run the tests itself, so one prompt can start the whole loop.

**Task:** make every test in `labs/lab2/tests/` pass with this loop, and keep `python3 -m unittest` passing. Your prompt also:

- says that the tests must not change
- asks Claude how many bugs it fixed

When Claude is done:

**Terminal**

```
$ git status
```

> **You should see:** changes in `pipeline/` or `sql/`, and none in `labs/lab2/tests/`.

### 3. Find the hidden bug, in plan mode

> **Goal:** find a bug that no test catches, without letting Claude change anything yet.

All tests pass now, but one of the five business rules in `docs/mapping.md` is still broken. In plan mode, Claude reads and makes a plan, and changes nothing until you agree.

1. Press `Shift+Tab` until you see **plan mode on** under the prompt box.
2. **Task:** let Claude find the rule that the code does not follow.
3. Leave plan mode: press `Shift+Tab` until **plan mode on** is gone.
4. **Task:** have Claude write a test in `tests/test_report.py` that shows the bug, before it fixes the code.
5. Then have Claude fix the code.

> **You should see:** the new test fails first, and passes after the fix.

To run the tests of that file yourself:

**Terminal**

```
$ python3 -m unittest tests.test_report
```

### 4. A new feature with Context, Task, Format

> **Goal:** ask for something new with a prompt in three parts, and see that the answer has the shape you asked for.

So far you fixed code. Now you ask Claude to build something new.

**Today:** `daily_sales(conn, date)` in `pipeline/report.py` gives the revenue of a day per category, as amounts:

```
books  300.00
toys   100.00
```

**Missing:** nothing tells you what percent of the day's revenue each category brought.

**Wanted:** a new function `category_share(conn, date)` in the same file. For the day above it gives each category with its percent:

```
books  75.0
toys   25.0
```

The day's revenue is 400. Books brought 300 of it, which is 75%. Toys brought 100, which is 25%.

In Python this result is written `{"books": 75.0, "toys": 25.0}`. You do not need to know the Python name for it: put this example into your prompt, and Claude knows what to return.

The function must also:

- round each percent to one decimal: `75.0`, not `75` and not `75.04`
- give an empty result, written `{}`, for a day without sales
- have a test in `tests/`, and all tests must pass

**Task:** get Claude to build it with a prompt in three parts.

1. Write the prompt into `notes/lab2.md` as three lines. The check reads it from there.

   ```
   context: <what Claude cannot guess>
   task: <what to build, and how you both know it works>
   format: <how the answer should be laid out>
   ```

   | Line | Ask yourself |
   |---|---|
   | `context:` | What does this project do? Which file and which existing function does the new one belong with? |
   | `task:` | What is the function called, what goes in, what comes out? Did I give the example? When is it done? |
   | `format:` | What do I want to read first? How long should the answer be? What should the last line be? |

2. Send the same three lines to Claude.
3. Compare the answer with your `format:` line. Did it have the shape you asked for?

## Check

**Terminal**

```
$ python3 labs/check.py 2
```

PASS means:

- the Lab 2 tests are unchanged and pass
- the main tests pass
- the hidden bug is fixed and a test covers it
- your CTF prompt is in the notes
- `category_share` works

## Save your work

**Terminal**

```
$ git add -A
$ git commit -m "Lab 2"
```

## If you finish early

- **Anonymise before you share.** `data/private/customers.csv` holds customer names, emails and phone numbers. Claude must never read it (team rule 6). Show Claude only the header line, `customer_id,name,email,phone,city`, and have it write a script that writes `notes/customers_anon.csv`: the same rows, with no real name, email or phone left in them. Run the script yourself. Then let Claude read only the anonymised file.
- Find out why one bug made more than one test fail.
- Add a test for a day-first date late in the month, like `25.12.2026`. What did the old code do with it?
