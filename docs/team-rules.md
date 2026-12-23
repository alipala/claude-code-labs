# Team rules

Short rules the team agreed on. A change that breaks one of them is not merged.

1. **Placeholders in SQL.** Values go into SQL through `?` placeholders. Never build SQL from values with an f-string, `+` or `.format()`.
2. **SQL has one home.** SQL statements live in `sql/` or in `pipeline/db.py`. Other modules call functions from `pipeline/db.py`.
3. **Logging, not print.** Pipeline code uses the `logging` module with a module-level logger. Never call `print()` in `pipeline/`.
4. **Dates are ISO text.** Every date in a table is stored as text in the form `YYYY-MM-DD`.
5. **Every load is safe to run twice.** Running a step again must not create duplicate rows.
6. **Private data stays private.** Never read files in `data/private/`. They hold personal data of customers.
7. **Source files are never changed.** Never edit, rename or delete a file in `data/incoming/`. Fix the code, not the data.
8. **Tests come with the change.** A change in `pipeline/` has a test in `tests/`, and new tests build their database with `tests/helpers.make_db()`.
