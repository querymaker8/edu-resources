import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from edures.cli import main
from edures.models import Resource
from edures.store import DuplicateURL, Store


def sample(**overrides):
    data = dict(title="Linear Algebra Notes", url="https://example.org/la",
                resource_type="lecture notes", license="CC BY 4.0",
                topics=["Linear Algebra"], authors=["Zed Author", "Amy Author"],
                has_solutions=True, description="Vectors and matrices")
    data.update(overrides)
    return Resource(**data)


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.addCleanup(self.store.close)

    def test_round_trip_keeps_author_order(self):
        saved = self.store.get(self.store.add(sample()))
        self.assertEqual(saved.authors, ["Zed Author", "Amy Author"])
        self.assertIs(saved.has_solutions, True)

    def test_validation(self):
        for bad in ({"title": " "}, {"url": "ftp://x"}, {"license": ""},
                    {"has_solutions": "false"}, {"topics": "math"}):
            with self.subTest(bad), self.assertRaises(ValueError):
                sample(**bad)

    def test_duplicate_url(self):
        self.store.add(sample())
        with self.assertRaises(DuplicateURL):
            self.store.add(sample(title="Copy"))

    def test_search_filters(self):
        self.store.add(sample())
        self.store.add(sample(title="100% Physics", url="https://example.org/p",
                              topics=["Physics"], has_solutions=False))
        self.assertEqual(len(self.store.search()), 2)
        self.assertEqual(len(self.store.search(topic="linear algebra")), 1)
        self.assertEqual(len(self.store.search(license="cc by 4.0")), 2)
        self.assertEqual(self.store.search(has_solutions=False)[0].title, "100% Physics")
        self.assertEqual(len(self.store.search(text="%")), 1)
        self.assertEqual(self.store.search(topic="physics", has_solutions=True), [])

    def test_update_and_delete_prune_unused_names(self):
        rid = self.store.add(sample())
        self.assertEqual(self.store.update(rid, topics=["Algebra"]).topics, ["Algebra"])
        names = [r[0] for r in self.store.db.execute("SELECT name FROM topics")]
        self.assertEqual(names, ["Algebra"])
        self.store.delete(rid)
        for table in ("topics", "authors", "resource_topics", "resource_authors"):
            count = self.store.db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            self.assertEqual(count, 0, table)
        with self.assertRaises(KeyError):
            self.store.get(rid)

    def test_bulk_add_is_all_or_nothing(self):
        with self.assertRaises(DuplicateURL):
            self.store.add_many([sample(), sample()])
        self.assertEqual(self.store.search(), [])


class CLITests(unittest.TestCase):
    def run_cli(self, db, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = main(["--db", str(db), *args])
        return code, out.getvalue()

    def test_add_export_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b, dump = (Path(tmp) / n for n in ("a.db", "b.db", "dump.json"))
            code, _ = self.run_cli(a, "add", "--title", "T", "--url",
                                   "https://example.org", "--type", "e-book",
                                   "--license", "GPL-3.0", "--solutions")
            self.assertEqual(code, 0)
            dump.write_text(self.run_cli(a, "export")[1])
            self.assertEqual(self.run_cli(b, "import", str(dump))[0], 0)
            self.assertEqual(json.loads(self.run_cli(b, "export")[1]),
                             json.loads(dump.read_text()))
            self.assertEqual(self.run_cli(b, "show", "99")[0], 1)


if __name__ == "__main__":
    unittest.main()
