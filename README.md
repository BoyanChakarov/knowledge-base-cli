# Knowledge Base CLI

A small Python command-line application for storing, retrieving, searching and
deleting text notes. Each note has a unique integer ID, a title and content.

## Setup

Requires Python 3.11 or newer with SQLite support. No server, API key or runtime
package dependencies are needed. Installation uses `pip` and `setuptools`.

Clone the repository, then choose the commands for your operating system:

```sh
git clone https://github.com/BoyanChakarov/knowledge-base-cli.git
cd knowledge-base-cli
```

**Windows (PowerShell)**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\knowledge.exe --help
```

These commands work without activating the virtual environment or changing
PowerShell's execution policy. Use `.\.venv\Scripts\knowledge.exe` wherever the
examples below use `knowledge`.

**macOS / Linux**

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
knowledge --help
```

**Without installing**

From the repository root, `python -m knowledge ...` supports the same arguments.
For example, `python -m knowledge list` runs directly from the source files.

## Commands

```sh
knowledge add "Python" "Python is a high-level programming language."
knowledge add "Docker" "Docker packages applications into containers."
knowledge list
knowledge show 2
knowledge search "CONTAINER"
knowledge delete 2
```

On a new database, `list` prints:

```text
1 | Python
2 | Docker
```

`show 2` prints the entire item:

```text
ID: 2
Title: Docker

Docker packages applications into containers.
```

`search` matches a case-insensitive substring in either the title or content
and prints matching IDs and titles. Search text is literal: `%` and `_` have
no wildcard meaning. An empty list or a search with no matches is successful.

Use `knowledge --help` or `knowledge add --help` for help. Quote titles, content
and search phrases that contain spaces. For a value starting with `-`, use the
standard `--` separator, for example `knowledge add -- "-Title" "Content"`.

## Storage and errors

By default, notes live in `~/.knowledge/knowledge.db` under your home directory,
so changing the working directory does not change your knowledge base.
The missing database and its parent directories are created on first use.

To use another database, place `--db` **before** the command:

```sh
knowledge --db ./demo.db add "Example" "An isolated demo database."
knowledge --db ./demo.db list
```

You can also set the `KNOWLEDGE_DB` environment variable. Path precedence is:
`--db`, then `KNOWLEDGE_DB`, then the home-directory default. Relative paths
are relative to the current working directory. `~` is expanded.

Blank titles, content and search text are rejected. IDs must be positive 64-bit
integers. Missing IDs, unreadable paths and damaged databases produce a message
on stderr without a traceback. Existing damaged files are not replaced or
reset automatically: preserve them before attempting recovery, or select a
different path with `--db`.

Exit codes:

| Code | Meaning |
| --- | --- |
| `0` | Success, including no search results |
| `1` | Validation, missing-item or storage error |
| `2` | Missing or invalid command-line arguments |

## Tests

From the repository root:

```sh
python -m unittest discover -s tests -v
```

On Windows, use `.\.venv\Scripts\python.exe` instead of `python` to run in the
virtual environment. The 22 tests use temporary directories and never use your
normal knowledge database.

- Core tests cover persistence, unique IDs, deletion, title/content search,
  Unicode matching, literal search characters, validation and storage errors.
- CLI tests launch separate Python processes to exercise the complete command
  lifecycle, exit codes, friendly errors and the database-path override.
- GitHub Actions runs the suite on Ubuntu and Windows with Python 3.11 and 3.14,
  installs the package, and checks the installed `knowledge` entry point.

## Design decisions and assumptions

**SQLite:** one file, no separate server, parameterized SQL and transactions.
Compared with JSON, it avoids rewriting the whole collection for every change
and provides atomic writes without custom file-locking code. The trade-offs
are a binary storage format and a schema that would need migrations if changed.
SQLite is used through Python's standard-library `sqlite3` module.

**Two layers:** `knowledge/cli.py` handles arguments and output;
`knowledge/core.py` handles validation and persistence. The core has no terminal
I/O and can be called directly from tests or another interface. Keeping storage
in the core avoids an extra abstraction for this small application; a second
storage backend would be a reason to split it out.

**Search:** Python's `str.casefold()` provides Unicode-aware case-insensitive
matching. Searching scans all items in memory, which is appropriate for a small
personal collection. A larger collection would justify indexed search or SQLite
FTS. No embeddings, LLMs or network services are involved.

**IDs and text:** IDs increase and are not reused after deletion. Gaps are
normal. Duplicate titles are allowed; IDs identify items. Leading and trailing
whitespace is trimmed from titles and search text. Content is preserved exactly
as supplied, including line breaks, unless it is entirely whitespace.

**Dependencies:** `argparse` supplies parsing and help, `sqlite3` supplies storage,
and `unittest` supplies tests. Third-party runtime and test packages would add
little for this scope. `setuptools` is only the packaging/build dependency.

**Optional feature:** omitted to keep the solution focused on the five required
commands, error handling and verification.

**Limits:** this is a local, single-user tool. It has no encryption, backups,
schema migration system or large-scale search index. Deletion is immediate.

## AI assistance

OpenAI Codex assisted with interpreting the brief, the project structure,
implementation, tests, documentation and GitHub setup. This includes generated
source code, rather than only autocomplete suggestions.

Verification included the automated suite, commands launched in separate
processes, an editable installation, and an installed-command smoke test. During
verification on Windows, a test fixture left a SQLite connection open because a
connection's context manager handles transactions but does not close it. The
fixture was changed to close explicitly, and the tests were rerun. The application
also closes each connection explicitly. Corrupt-file tests check that the
original bytes are retained.

See [the walkthrough](docs/walkthrough.md) for the brief's requirements, a demo
and an explanation of the command flow and trade-offs.

## Project structure

```text
knowledge-base-cli/
|-- knowledge/
|   |-- __init__.py
|   |-- __main__.py       # python -m knowledge
|   |-- cli.py            # arguments, output, exit codes
|   `-- core.py           # validation, items, SQLite operations
|-- tests/
|   |-- test_core.py
|   `-- test_cli.py
|-- docs/walkthrough.md
|-- .github/workflows/tests.yml
|-- .gitignore
|-- .gitattributes
|-- pyproject.toml        # packaging and knowledge entry point
`-- README.md
```

Reference documentation:
[argparse](https://docs.python.org/3/library/argparse.html),
[sqlite3](https://docs.python.org/3/library/sqlite3.html),
[unittest](https://docs.python.org/3/library/unittest.html).
