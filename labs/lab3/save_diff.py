#!/usr/bin/env python3
"""Save what Claude changed, then put the working tree back.

    python3 labs/lab3/save_diff.py before     writes notes/lab3-before.diff
    python3 labs/lab3/save_diff.py after      writes notes/lab3-after.diff

The diff holds every changed file and every new file, compared with the last commit. After saving,
the changes are undone, so the next run of the same task starts from the same code.
Three places are never touched: notes/, CLAUDE.md and .claude/.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KEEP = ("notes/", "CLAUDE.md", ".claude/")
PATHS = ["--", ".", ":(exclude)notes", ":(exclude)CLAUDE.md", ":(exclude).claude"]


def git(*args: str) -> str:
    """Run one git command in the repository and return what it printed. A failure stops the script."""
    result = subprocess.run(["git", *args], capture_output=True, text=True, cwd=ROOT)
    if result.returncode != 0:
        sys.exit(f"save_diff.py: git {' '.join(args[:2])} failed: {result.stderr.strip()}")
    return result.stdout


def new_files() -> list:
    """Return the files git does not know yet, without ignored files and without the places we keep."""
    listed = git("ls-files", "--others", "--exclude-standard", "-z").split("\0")
    return [path for path in listed if path and not path.startswith(KEEP)]


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in ("before", "after"):
        sys.exit("usage: python3 labs/lab3/save_diff.py before|after")
    name = sys.argv[1]
    created = new_files()
    if created:
        git("add", "--intent-to-add", "--", *created)      # so that new files show up in the diff
    diff = git("diff", "--no-color", "--no-ext-diff", "HEAD", *PATHS)
    if not diff.strip():
        sys.exit("save_diff.py: there is nothing to save. Did Claude change a file? "
                 "If Claude committed its work, undo the commit with: git reset --soft HEAD~1")

    os.makedirs(os.path.join(ROOT, "notes"), exist_ok=True)
    target = os.path.join("notes", f"lab3-{name}.diff")
    with open(os.path.join(ROOT, target), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(diff)

    git("reset", "--quiet", "HEAD", *PATHS)                 # forget staged changes
    git("checkout", "HEAD", *PATHS)                         # put changed and deleted files back
    for path in created:                                    # remove the files Claude created
        full = os.path.join(ROOT, path)
        if os.path.exists(full):
            os.remove(full)
        folder = os.path.dirname(full)
        while folder != ROOT and os.path.isdir(folder) and not os.listdir(folder):
            os.rmdir(folder)
            folder = os.path.dirname(folder)

    changed = diff.count("\ndiff --git ") + diff.startswith("diff --git ")
    sys.stdout.write(f"Saved {target}: {changed} files, {len(diff.splitlines())} lines.\n"
                     "The working tree is back at the last commit. notes/, CLAUDE.md and .claude/ were not touched.\n")


if __name__ == "__main__":
    main()
