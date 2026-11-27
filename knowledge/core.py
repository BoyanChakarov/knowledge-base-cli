"""Knowledge-item rules and SQLite persistence, independent of the CLI."""

from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
import sqlite3
from typing import Iterator


class KnowledgeError(Exception):
    """An expected application error that can be shown to the user."""


class ValidationError(KnowledgeError):
    """An input does not meet the knowledge base's rules."""


class ItemNotFoundError(KnowledgeError):
    """No item exists with the requested ID."""


class StorageError(KnowledgeError):
    """The storage file cannot be opened, read or written."""


@dataclass(frozen=True)
class Item:
    id: int
    title: str
    content: str


class KnowledgeBase:
    """Manage a small collection of text items stored at a caller-supplied path."""

    def __init__(self, database: str | Path) -> None:
        self.database = Path(database).expanduser()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        """Commit successful operations, roll back failures, and always close."""
        try:
            self.database.parent.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(self.database, timeout=5)) as connection:
                with connection:
                    connection.execute(
                        """CREATE TABLE IF NOT EXISTS items (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            title TEXT NOT NULL,
                            content TEXT NOT NULL
                        )"""
                    )
                    yield connection
        except (sqlite3.Error, OSError) as exc:
            raise StorageError(
                f"Cannot use storage '{self.database}': {exc}. "
                "Check the path, permissions and that the file is a valid "
                "knowledge database. Existing files are not reset automatically."
            ) from exc

    @staticmethod
    def _require_text(value: str, field: str) -> None:
        if not value.strip():
            raise ValidationError(f"{field} must not be empty or whitespace-only.")

    @staticmethod
    def _require_id(item_id: int) -> None:
        if not 1 <= item_id <= 2**63 - 1:
            raise ValidationError("ID must be a positive 64-bit integer.")

    def add(self, title: str, content: str) -> Item:
        self._require_text(title, "Title")
        self._require_text(content, "Content")
        title = title.strip()
        with self._connection() as connection:
            cursor = connection.execute(
                "INSERT INTO items (title, content) VALUES (?, ?)", (title, content)
            )
            return Item(id=cursor.lastrowid, title=title, content=content)

    def list_items(self) -> list[Item]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT id, title, content FROM items ORDER BY id"
            ).fetchall()
        return [Item(*row) for row in rows]

    def show(self, item_id: int) -> Item:
        self._require_id(item_id)
        with self._connection() as connection:
            row = connection.execute(
                "SELECT id, title, content FROM items WHERE id = ?", (item_id,)
            ).fetchone()
        if row is None:
            raise ItemNotFoundError(f"No item with ID {item_id}.")
        return Item(*row)

    def search(self, query: str) -> list[Item]:
        self._require_text(query, "Search text")
        query = query.strip().casefold()
        # A scan is enough for small notes; casefold also handles Unicode.
        return [
            item
            for item in self.list_items()
            if query in item.title.casefold() or query in item.content.casefold()
        ]

    def delete(self, item_id: int) -> None:
        self._require_id(item_id)
        with self._connection() as connection:
            cursor = connection.execute("DELETE FROM items WHERE id = ?", (item_id,))
            if cursor.rowcount == 0:
                raise ItemNotFoundError(f"No item with ID {item_id}.")
