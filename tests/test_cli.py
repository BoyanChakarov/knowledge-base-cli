import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class CLITests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "knowledge.db"

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "knowledge", *args],
            cwd=Path(__file__).resolve().parents[1],
            env={
                **os.environ,
                "KNOWLEDGE_DB": str(self.database),
                "PYTHONIOENCODING": "utf-8",
            },
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=10,
        )

    def test_all_commands_and_persistence_across_processes(self):
        added = self.run_cli("add", "Docker", "Packages apps into containers.")
        self.assertEqual(added.returncode, 0, added.stderr)
        self.assertIn("Added item 1: Docker", added.stdout)

        listed = self.run_cli("list")
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertEqual(listed.stdout, "1 | Docker\n")

        shown = self.run_cli("show", "1")
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertIn("Title: Docker\n\nPackages apps into containers.", shown.stdout)

        found = self.run_cli("search", "CONTAINER")
        self.assertEqual(found.returncode, 0, found.stderr)
        self.assertEqual(found.stdout, "1 | Docker\n")

        deleted = self.run_cli("delete", "1")
        self.assertEqual(deleted.returncode, 0, deleted.stderr)
        self.assertIn("Deleted item 1", deleted.stdout)
        self.assertEqual(self.run_cli("list").stdout, "No items found.\n")

    def test_empty_database_and_no_search_results_are_successful(self):
        for command, expected in [("list", "No items found."), ("search", "No matching items.")]:
            args = [command, "missing"] if command == "search" else [command]
            with self.subTest(command=command):
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(expected, result.stdout)

    def test_help_does_not_create_storage(self):
        result = self.run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("add,list,show,search,delete", result.stdout)
        self.assertFalse(self.database.exists())

    def test_missing_or_invalid_arguments_have_usage_errors(self):
        invalid_commands = [
            [], ["show"], ["show", "abc"], ["show", "0"],
            ["delete", "-1"], ["show", str(2**63)],
            ["add", "only a title"], ["unknown"],
        ]
        for args in invalid_commands:
            with self.subTest(args=args):
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, 2)
                self.assertIn("usage:", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
        self.assertFalse(self.database.exists())

    def test_blank_inputs_have_clear_application_errors(self):
        for args in [("add", "", "Text"), ("add", "Title", " \t "), ("search", " ")]:
            with self.subTest(args=args):
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, 1)
                self.assertIn("must not be empty", result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("Traceback", result.stderr)

    def test_missing_item_is_reported_without_a_traceback(self):
        for command in ("show", "delete"):
            with self.subTest(command=command):
                result = self.run_cli(command, "999")
                self.assertEqual(result.returncode, 1)
                self.assertIn("No item with ID 999", result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_corrupt_storage_is_reported_without_replacing_it(self):
        original = b"not a SQLite database"
        self.database.write_bytes(original)
        result = self.run_cli("list")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Cannot use storage", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(self.database.read_bytes(), original)

    def test_unusable_storage_path_has_a_clear_error(self):
        blocker = Path(self.temp.name) / "file"
        blocker.write_text("not a directory")
        result = self.run_cli("--db", str(blocker / "knowledge.db"), "list")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Cannot use storage", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_explicit_database_option_overrides_environment(self):
        other = Path(self.temp.name) / "other.db"
        result = self.run_cli("--db", str(other), "add", "Other", "Separate notes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(other.exists())
        self.assertFalse(self.database.exists())

    def test_unicode_text_round_trips_through_cli(self):
        result = self.run_cli("add", "Straße", "Café notes")
        self.assertEqual(result.returncode, 0, result.stderr)
        found = self.run_cli("search", "STRASSE")
        self.assertEqual(found.returncode, 0, found.stderr)
        self.assertEqual(found.stdout, "1 | Straße\n")


if __name__ == "__main__":
    unittest.main()
