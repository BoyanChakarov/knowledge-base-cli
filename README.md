# Knowledge Base CLI

A small Python command-line application for storing, retrieving, searching and
deleting text notes. Each note has a unique integer ID, a title and content.

## Requirements

- Python 3.11 or newer, with SQLite support.
- Five commands: `add`, `list`, `show`, `search` and `delete`.
- SQLite storage that survives application restarts.
- Separate command-line handling and application logic.
- Friendly errors for invalid input, missing IDs and storage problems.
- Automated tests and documented setup and design decisions.

## Implementation plan

1. Create the package structure and Git repository.
2. Implement validation, persistence and core tests.
3. Add argument parsing, command output and CLI tests.
4. Verify installation and document usage and trade-offs.

No runtime dependencies are planned: `argparse`, `sqlite3` and `unittest` cover
the requirements. The optional extra feature is intentionally left out to keep
the implementation easy to read and explain.
