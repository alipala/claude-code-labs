# Claude Code labs

The hands-on part of a two-day Claude Code seminar: one lab per session, done on your own machine. Every lab ends with a check script that tells you whether you are done.

All labs work on the same small project, an **orders pipeline**. Daily order files (CSV) are read, cleaned and written to a table, and a daily sales summary is built from that table. File, table, report; or in data-warehouse words: source, staging, target. It is plain Python with SQLite: no packages, no virtual environment, no database server. It has a few bugs on purpose. Finding them is part of the work.

## Setup in three commands

You need Python 3.11 or newer, Git, and [Claude Code](https://code.claude.com/docs/en/setup) with a paid Claude plan or a Console account. The details are in [labs/lab0/README.md](labs/lab0/README.md).

```
$ git clone https://github.com/alipala/claude-code-labs.git
$ cd claude-code-labs
$ python3 labs/check.py 0
```

## The labs

| Lab | Session | Title | Time |
|---|---|---|---|
| [0](labs/lab0/README.md) | Before the course | Setup | 10 min |
| [1](labs/lab1/README.md) | Fundamentals | First conversations | 25 min |
| [2](labs/lab2/README.md) | Prompt Engineering | Bug hunt | 35 min |
| [3](labs/lab3/README.md) | Context Engineering | Write the instructions | 35 min |
| [4](labs/lab4/README.md) | Skills, Hooks, and Automation | Skills, hooks, and automation, in three parts | 45 min |
| [5](labs/lab5/README.md) | Agentic Workflows | A gate and two parallel changes | 35 min |
| [6](labs/lab6/README.md) | MCP Servers & External Tools | Connect and delegate | 30 min |
| [7](labs/lab7/README.md) | Development Workflows | One feature, end to end | 40 min |
| [8](labs/lab8/README.md) | SDD with GitHub Spec Kit | A feature, specified | 40 min |

The lab number is the session number. Lab 4 has three parts, A, B and C, each with its own README and check (`python3 labs/check.py 4a`).

## How a lab works

Every lab is independent and starts from a clean `main`. Open `labs/labN/README.md` and follow it.

```
$ git switch main
$ git switch -c lab3              a branch for this lab
  ... do the tasks ...
$ python3 labs/check.py 3         PASS, or a list of what is still missing
$ git add -A
$ git commit -m "Lab 3"           your work stays on its branch; main stays clean
```

- **Predict first (Labs 5 to 8).** These labs start with a prediction. Write it into `notes/labN.md` before you start. Being wrong is fine.
- **Shell or Claude.** In the lab texts, a line that starts with `$` is typed in a shell, without the `$`. Many blocks also have a label, **Terminal** or **Claude**, that says where to type. Any other line in a code block, such as `/context` or `! python3 -m unittest`, and a quoted block, are typed into Claude Code.
- **Your own prompts.** A step marked **Task** says what to achieve, not what to type. You write the prompt yourself, with the techniques from the session. Lab 4 is the exception: its steps come with a prompt you can use.
- **Notes.** Your predictions and answers go into `notes/labN.md` as lines of the form `key: value`. Git ignores the `notes/` folder.
- **The check.** `python3 labs/check.py N` runs on your machine and reads your files. It never calls Claude, never uses the network, and writes nothing outside this folder.
- **Nothing is pushed.** Your work stays on your machine, on local branches. You never push to this repository.
- **Something broke.** Commit or throw away your changes, `git switch main`, and start a new branch. Nothing on other branches is lost.

## Where things are

```
pipeline/          the project you work on
  run.py             python3 -m pipeline.run [--date YYYY-MM-DD] [--db PATH]
  extract.py         load_file: one CSV file -> stg_orders, as raw text
  transform.py       parse_date, parse_amount, and stg_orders -> orders
  report.py          orders -> daily_sales
  db.py              the connection, the schema, and every SQL statement
sql/               schema.sql (the three tables) and daily_sales.sql (the summary query)
data/incoming/     five daily order files
data/private/      made-up customer data; the pipeline never reads it
docs/mapping.md    how a source column becomes a target column, and the business rules
docs/team-rules.md the team's rules for code changes
tests/             the main test suite: python3 -m unittest
tools/             mcp_sqlite.py, a read-only MCP server for one SQLite file (Lab 6)
labs/              check.py, and one folder per lab with its README and starter files
notes/             your predictions and answers (you create it; git ignores it)
```

Run the project:

```
$ python3 -m pipeline.run         load all files in data/incoming/ into data/pipeline.db
$ python3 -m unittest             the main test suite
```

## Where to put the repository

- **Where to clone:** any folder where you keep code, for example `~/code`. Not inside another git repository, and not in a folder that a cloud service syncs (iCloud Drive, OneDrive, Dropbox): syncing and git get in each other's way.
- **Windows:** use WSL and clone inside it (under `~`), not under `C:\`. Install Claude Code inside WSL as well.
- **Where your work goes:** everything a lab creates stays inside this folder: notes in `notes/`, skills, hooks and agents in `.claude/`, code changes in `pipeline/`, `sql/` and `tests/`.

Not affiliated with Anthropic. If a lab text disagrees with the official documentation at https://code.claude.com/docs, the documentation is right.
