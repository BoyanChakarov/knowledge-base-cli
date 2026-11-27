from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from knowledge.core import (
    Item,
    ItemNotFoundError,
    KnowledgeBase,
    StorageError,
    ValidationError,
)


class KnowledgeBaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "nested" / "knowledge.db"
        self.base = KnowledgeBase(self.database)

    def test_new_storage_starts_empty(self):
        self.assertEqual(self.base.list_items(), [])
        self.assertTrue(self.database.is_file())

    def test_add_and_show_survive_a_new_instance(self):
        content = "  Python's syntax is readable.\nSecond line.  "
        added = self.base.add("  Python  ", content)
        self.assertEqual(added, Item(1, "Python", content))
        self.assertEqual(KnowledgeBase(self.database).show(added.id), added)

    def test_list_is_ordered_and_duplicate_titles_are_allowed(self):
        first = self.base.add("Note", "First")
        second = self.base.add("Note", "Second")
        self.assertNotEqual(first.id, second.id)
        self.assertEqual(self.base.list_items(), [first, second])

    def test_search_matches_title_and_content_case_insensitively(self):
        title_match = self.base.add("Container tools", "Docker and friends")
        content_match = self.base.add("Docker", "Packages apps into CONTAINERS")
        self.base.add("Python", "A programming language")
        self.assertEqual(self.base.search("cOnTaInEr"), [title_match, content_match])
        self.assertEqual(self.base.search("missing"), [])

    def test_search_handles_unicode_and_literal_wildcards(self):
        unicode_item = self.base.add("Straße", "A German word")
        percent_item = self.base.add("Progress", "100% complete")
        self.assertEqual(self.base.search("STRASSE"), [unicode_item])
        self.assertEqual(self.base.search("%"), [percent_item])
        self.assertEqual(self.base.search("_"), [])

    def test_delete_persists_and_does_not_reuse_ids(self):
        first = self.base.add("Python", "A language")
        second = self.base.add("Docker", "Containers")
        self.base.delete(second.id)
        reopened = KnowledgeBase(self.database)
        self.assertEqual(reopened.list_items(), [first])
        with self.assertRaises(ItemNotFoundError):
            reopened.show(second.id)
        third = reopened.add("Git", "Version control")
        self.assertGreater(third.id, second.id)

    def test_missing_ids_are_reported_for_show_and_delete(self):
        for operation in (self.base.show, self.base.delete):
            with self.subTest(operation=operation.__name__):
                with self.assertRaisesRegex(ItemNotFoundError, "No item with ID 42"):
                    operation(42)

    def test_blank_input_is_rejected_before_creating_storage(self):
        for title, content in [("", "Text"), (" \t\n", "Text"), ("Title", "\n ")]:
            with self.subTest(title=title, content=content):
                with self.assertRaises(ValidationError):
                    self.base.add(title, content)
        with self.assertRaises(ValidationError):
            self.base.search(" \t ")
        self.assertFalse(self.database.exists())

    def test_out_of_range_ids_are_rejected(self):
        for item_id in (0, -1, 2**63):
            for operation in (self.base.show, self.base.delete):
                with self.subTest(item_id=item_id, operation=operation.__name__):
                    with self.assertRaises(ValidationError):
                        operation(item_id)

    def test_corrupt_file_is_reported_and_not_replaced(self):
        self.database.parent.mkdir(parents=True)
        original = b"This is not a SQLite database."
        self.database.write_bytes(original)
        with self.assertRaisesRegex(StorageError, "Cannot use storage"):
            self.base.list_items()
        self.assertEqual(self.database.read_bytes(), original)

    def test_incompatible_schema_is_reported(self):
        self.database.parent.mkdir(parents=True)
        with closing(sqlite3.connect(self.database)) as connection:
            connection.execute("CREATE TABLE items (id INTEGER, title TEXT)")
        with self.assertRaises(StorageError):
            self.base.list_items()

    def test_invalid_storage_parent_is_reported(self):
        self.database.parent.write_text("A file cannot contain a database.")
        with self.assertRaisesRegex(StorageError, "Cannot use storage"):
            self.base.add("Title", "Content")


if __name__ == "__main__":
    unittest.main()
