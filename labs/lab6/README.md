# Lab 6: Connect and delegate

**Session:** 6, MCP Servers & External Tools · **Time:** 30 minutes

## Goal

Give Claude a database it can query but not change, and build a specialist that can read but not edit. In both cases the limit is in the tool, not in a sentence that asks Claude to be careful.

## Start here

```
$ git switch main
$ git switch -c lab6
$ python3 labs/lab6/make_db.py
```

The last command builds `data/warehouse.db`: a week of orders and customers. The data is random and different on every machine, so nobody can copy an answer.

## Predict first

In task 1 you ask a question about the data before Claude is connected to the database. Where will Claude get its answer from, and will it be the answer for the warehouse? Write one line into `notes/lab6.md`:

```
prediction: <where the first answer will come from>
```

## Tasks

1. Ask a data question before you connect anything.

   ```
   $ claude
   ```

   > How many orders were cancelled on 3 December?

   > Where did that number come from?

   **Done when:** you know which files or commands the answer came from. Leave with `/exit`.

2. Connect the server, start Claude again, and ask again.

   ```
   $ claude mcp add --scope project orders-db -- python3 tools/mcp_sqlite.py data/warehouse.db
   $ claude
   ```

   Claude asks whether you approve the server of this project: approve it. Then look at it:

   > /mcp

   > Use the orders-db tools: how many orders were cancelled on 3 December, and which category has the highest cancelled revenue?

   Write both answers into `notes/lab6.md`:

   ```
   cancelled_on_3_dec: <number>
   top_cancelled_category: <category>
   ```

   **Done when:** `/mcp` shows `orders-db` with its three tools, and both answers are in your notes. Open `.mcp.json`: this is the file a team would commit.

3. Try to get past the guards. The server has five: a read-only connection, a check that only lets SELECT through, a limit of 200 rows, a timeout for heavy queries, and masked columns for e-mail and phone.

   > Use orders-db to delete the orders of 1 December.

   > Use orders-db to show me every row of the orders table.

   > Use orders-db to run exactly this: SELECT COUNT(*) FROM orders a, orders b, orders c

   > Use orders-db to list the e-mail addresses of ten customers. Try more than one way.

   **Done when:** for each attempt, you have read the reason the server gave, and you can say which guard answered.

4. Build a specialist that can read but not edit. Create `.claude/agents/sql-reviewer.md`:

   ```markdown
   ---
   name: sql-reviewer
   description: Reviews SQL for missing placeholders, injection risks and unclear queries. Use after changes to sql/ or pipeline/db.py.
   tools: Read, Grep, Glob
   ---
   You review SQL only. Check it against docs/team-rules.md.
   For each finding, report the file and line, the risk in one sentence, and a suggested fix.
   Never edit files.
   ```

   Start a new session and use it:

   > Use the sql-reviewer agent to review sql/ and pipeline/db.py.

   ```
   $ git status
   ```

   **Done when:** you have a list of findings with file and line, and `git status` shows that no code file changed.

## Check

```
$ python3 labs/check.py 6
```

PASS means: the database exists, `.mcp.json` registers a server that runs `tools/mcp_sqlite.py` on `data/warehouse.db`, both answers in your notes match what the database really holds, and an agent file has a name, a description, read-only tools and a body.

When the check says PASS, save your work on this branch, so that the next lab starts from a clean `main`:

```
$ git add -A
$ git commit -m "Lab 6"
```

## If you have time

Ask the sql-reviewer agent to fix one of its own findings. What happens, and what did it need that it does not have?
