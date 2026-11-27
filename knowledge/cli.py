"""Argument parsing and terminal output for the knowledge base."""

import argparse
import os
from pathlib import Path
import sys

from knowledge.core import KnowledgeBase, KnowledgeError


def _positive_id(value: str) -> int:
    try:
        item_id = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("ID must be a positive 64-bit integer.") from None
    if not 1 <= item_id <= 2**63 - 1:
        raise argparse.ArgumentTypeError("ID must be a positive 64-bit integer.")
    return item_id


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="knowledge", description="Store and search small pieces of text."
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=os.environ.get("KNOWLEDGE_DB") or Path.home() / ".knowledge" / "knowledge.db",
        help="storage path (default: KNOWLEDGE_DB or ~/.knowledge/knowledge.db); "
        "place this option before the command",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="add a title and content")
    add.add_argument("title")
    add.add_argument("content")

    commands.add_parser("list", help="list item IDs and titles")

    show = commands.add_parser("show", help="show a complete item")
    show.add_argument("id", type=_positive_id)

    search = commands.add_parser("search", help="search titles and content")
    search.add_argument("text")

    delete = commands.add_parser("delete", help="delete an item by ID")
    delete.add_argument("id", type=_positive_id)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        base = KnowledgeBase(args.db)
        if args.command == "add":
            item = base.add(args.title, args.content)
            print(f"Added item {item.id}: {item.title}")
        elif args.command == "list":
            items = base.list_items()
            for item in items:
                print(f"{item.id} | {item.title}")
            if not items:
                print("No items found.")
        elif args.command == "show":
            item = base.show(args.id)
            print(f"ID: {item.id}\nTitle: {item.title}\n\n{item.content}")
        elif args.command == "search":
            items = base.search(args.text)
            for item in items:
                print(f"{item.id} | {item.title}")
            if not items:
                print("No matching items.")
        elif args.command == "delete":
            base.delete(args.id)
            print(f"Deleted item {args.id}.")
    except KnowledgeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0
