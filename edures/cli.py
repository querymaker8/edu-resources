import argparse
import json
import os
import sqlite3
import sys

from .models import Resource
from .store import Store


def _fields(parser, required):
    parser.add_argument("--title", required=required)
    parser.add_argument("--url", required=required)
    parser.add_argument("--type", dest="resource_type", required=required,
                        help="e-book, lecture notes, courseware, ...")
    parser.add_argument("--license", required=required, help="CC BY 4.0, GPL-3.0, ...")
    parser.add_argument("--topic", dest="topics", action="append", help="repeatable")
    parser.add_argument("--author", dest="authors", action="append", help="repeatable")
    parser.add_argument("--solutions", dest="has_solutions",
                        action=argparse.BooleanOptionalAction)
    parser.add_argument("--description")


def default_db():
    """The published database when run from the repository, else a local one."""
    return "docs/resources.db" if os.path.isdir("docs") else "resources.db"


def build_parser():
    parser = argparse.ArgumentParser(
        prog="edures", description="Track online educational resources.")
    parser.add_argument("--db", default=os.environ.get("EDURES_DB") or default_db(),
                        help="database file (default: $EDURES_DB, else "
                             "docs/resources.db if docs/ exists, else resources.db)")
    sub = parser.add_subparsers(dest="command", required=True)

    _fields(sub.add_parser("add", help="add a resource"), required=True)

    update = sub.add_parser(
        "update", help="change fields; --topic/--author replace the whole list")
    update.add_argument("id", type=int)
    _fields(update, required=False)

    for name in ("show", "delete"):
        sub.add_parser(name, help=f"{name} a resource").add_argument("id", type=int)

    search = sub.add_parser("list", help="list or search resources")
    search.add_argument("--text", help="match in title or description")
    search.add_argument("--topic")
    search.add_argument("--author")
    search.add_argument("--type", dest="resource_type")
    search.add_argument("--license")
    search.add_argument("--solutions", dest="has_solutions",
                        action=argparse.BooleanOptionalAction)

    sub.add_parser("export", help="write the catalog as JSON to stdout")
    sub.add_parser("import", help="add resources from a JSON file").add_argument("file")
    return parser


def _show(r):
    print(f"[{r.id}] {r.title}")
    for label, value in (
        ("Authors", ", ".join(r.authors)),
        ("Topics", ", ".join(r.topics)),
        ("Type", r.resource_type),
        ("License", r.license),
        ("Solutions", "yes" if r.has_solutions else "no"),
        ("URL", r.url),
        ("Description", r.description),
    ):
        print(f"  {label}: {value}")


def _run(store, args):
    given = {k: v for k, v in vars(args).items()
             if k not in ("db", "command", "id", "file") and v is not None}
    if args.command == "add":
        print(f"Added resource {store.add(Resource(**given))}")
    elif args.command == "update":
        _show(store.update(args.id, **given))
    elif args.command == "show":
        _show(store.get(args.id))
    elif args.command == "delete":
        store.delete(args.id)
        print(f"Deleted resource {args.id}")
    elif args.command == "list":
        for r in store.search(**given):
            print(f"{r.id:>4}  {r.title}  ({r.resource_type}, {r.license})")
    elif args.command == "export":
        print(json.dumps(store.export(), indent=2))
    elif args.command == "import":
        with open(args.file, encoding="utf-8") as handle:
            records = json.load(handle)
        if not isinstance(records, list):
            raise ValueError("expected a JSON list of resources")
        resources = [Resource(**{**record, "id": None}) for record in records]
        print(f"Imported {len(store.add_many(resources))} resources")


def main(argv=None):
    args = build_parser().parse_args(argv)
    store = None
    try:
        store = Store(args.db)
        _run(store, args)
    except KeyError as error:
        print(f"error: no resource with id {error.args[0]}", file=sys.stderr)
        return 1
    except (ValueError, TypeError, OSError, sqlite3.Error) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    finally:
        if store:
            store.close()
    return 0
