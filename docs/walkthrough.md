# Task and code walkthrough

## 1. What the brief requires

The goal is a small Python CLI for text notes. Each note needs an ID, title and
content. There are five required operations:

| Command | What it must do | Implementation |
| --- | --- | --- |
| `add "Title" "Content"` | Save a note with a unique ID | `KnowledgeBase.add` |
| `list` | Show all IDs and titles | `KnowledgeBase.list_items` |
| `show 2` | Show a full note | `KnowledgeBase.show` |
| `search "text"` | Find title or content matches | `KnowledgeBase.search` |
| `delete 2` | Remove a note | `KnowledgeBase.delete` |

The brief also requires persistent storage, separation of CLI and core logic,
clear error messages, at least two automated tests, setup/run/test instructions,
design explanations and a meaningful Git history. It allows AI assistance, with
an explanation of how it was used and checked. One extra feature is optional.

Submission is a public repository link containing code, tests, README and full
history. The brief does not state a calendar deadline; use the deadline supplied
by the person who assigned it. This repository does not send a submission.

## 2. Run a short demo

After setup in the README, run these from the repository root. The examples use
`python -m knowledge`, which does not require installation. On Windows you can
replace `python` with `.\.venv\Scripts\python.exe`.

Choose a fresh database filename to get IDs 1 and 2:

```sh
python -m knowledge --db ./walkthrough.db add "Python" "A programming language."
python -m knowledge --db ./walkthrough.db add "Docker" "Packages applications into containers."
python -m knowledge --db ./walkthrough.db list
python -m knowledge --db ./walkthrough.db show 2
python -m knowledge --db ./walkthrough.db search "CONTAINER"
python -m knowledge --db ./walkthrough.db delete 2
python -m knowledge --db ./walkthrough.db list
```

Each line starts a new application process. The list still sees the previous
additions because they were committed to SQLite. The final list contains only
Python. The database file is ignored by Git.

Try two errors:

```sh
python -m knowledge --db ./walkthrough.db show 999
python -m knowledge --db ./walkthrough.db add "" "Content"
```

These print clear errors and return exit code 1. An invalid ID such as `abc`
is an argument-parsing error and returns 2. In PowerShell, inspect
`$LASTEXITCODE` immediately after running the command.

## 3. Follow one command through the code

For `python -m knowledge add "Docker" "Containers"`:

1. Python executes `knowledge/__main__.py`, which calls `cli.main()`.
2. `argparse` recognizes `add` and extracts the title, content and database path.
3. The CLI creates `KnowledgeBase` and calls `base.add(...)`.
4. The core rejects blank values and trims the title.
5. `_connection()` creates missing directories and the table, opens a
   transaction, and closes the connection when the operation finishes.
6. The `INSERT` uses placeholders to pass text safely as SQL values. SQLite
   assigns an ID, and the transaction commits before the method returns.
7. The core returns an immutable `Item`; the CLI prints a confirmation.

For expected errors, the core raises a `KnowledgeError` subclass. The CLI
turns it into a readable stderr message and nonzero exit status. This keeps
printing and process behavior out of the application logic.

The installed `knowledge` command reaches the same `main()` function through
the entry point in `pyproject.toml`.

## 4. Explain the decisions

Read the implementation before using these points in an interview:

- **Why SQLite?** It provides persistence and atomic writes with little code.
  JSON is readable, but writes would need whole-file replacement and careful
  handling of partial or concurrent writes.
- **Why two modules?** Parsing/output change for different interfaces; validation
  and storage should be reusable. A separate repository abstraction would add
  machinery without a second storage implementation.
- **Why scan for search?** The collection is small. `casefold()` handles Unicode
  case matching, and a literal substring avoids SQL wildcard surprises. The cost
  is loading all notes, so this approach would need revisiting at larger scale.
- **Why not reuse IDs?** A deleted note's ID should not later identify a different
  note. SQLite's `AUTOINCREMENT` supplies that behavior; IDs need not be gapless.
- **How are writes safe?** Bound parameters keep values out of SQL syntax. The
  connection context commits on success and rolls back failed transactions.
  `closing()` separately ensures the connection is released, including on Windows.
- **Why these tests?** Core tests check rules and storage directly. Subprocess
  tests check the actual interface, restarts and exit codes. Temporary databases
  isolate tests from personal data.
- **Why no optional feature?** The required behavior, tests and clear explanations
  are enough to complete the brief. An edit command could be a small future addition.
- **Where was AI used?** Codex assisted across implementation and setup; the README
  records this and the checks performed. Do not claim independent authorship or
  review of code you have not personally reviewed.

## 5. Work with the repository

The local repository's `origin` points to its GitHub repository, and `main`
tracks `origin/main`. For your next change, start from the project directory:

```sh
git status
git pull --ff-only
git switch -c codex/describe-your-change
```

After editing, run the tests, review your diff, then commit and push the branch:

```sh
python -m unittest discover -s tests -v
git diff
git add knowledge tests README.md
git commit -m "Describe the behavior changed"
git push -u origin HEAD
```

Stage the actual paths you changed. GitHub Actions runs the tests on pushes and
pull requests. No database or virtual environment needs to be pushed.

## 6. Before handing it in

Run the README setup and demo yourself, read `core.py` and `cli.py`, and make sure
you can explain the decisions above. Check the repository opens while signed
out and that the Actions run passes. Send the repository URL through the channel
specified by the person who assigned the task.
