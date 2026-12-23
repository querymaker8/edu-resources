import sqlite3
import unittest
from contextlib import closing
from pathlib import Path

from edures.store import Store

DATABASE = Path(__file__).parent.parent / "docs" / "resources.db"


class PublishedDatabaseTests(unittest.TestCase):
    def test_published_database_is_valid(self):
        self.assertTrue(DATABASE.is_file())
        uri = DATABASE.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
        # Loading through Store re-validates every record.
        copy = Store(":memory:")
        self.addCleanup(copy.close)
        with closing(sqlite3.connect(uri, uri=True)) as source:
            source.backup(copy.db)
        copy.search()
