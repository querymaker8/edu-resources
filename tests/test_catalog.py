import json
import unittest
from pathlib import Path

from edures.models import Resource
from edures.store import Store

CATALOG = Path(__file__).parent.parent / "docs" / "catalog.json"


class PublishedCatalogTests(unittest.TestCase):
    def test_published_catalog_is_valid(self):
        records = json.loads(CATALOG.read_text(encoding="utf-8"))
        store = Store(":memory:")
        self.addCleanup(store.close)
        store.add_many([Resource(**record) for record in records])
