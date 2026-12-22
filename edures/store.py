import sqlite3
from dataclasses import asdict, replace
from pathlib import Path

from .models import Resource

SCHEMA = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
FIELDS = ("title", "resource_type", "license", "has_solutions", "description", "url")


class DuplicateURL(ValueError):
    pass


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    def add(self, resource):
        with self.db:  # one transaction
            return self._insert(resource)

    def add_many(self, resources):
        """Add all resources, or none if any of them fails."""
        with self.db:
            return [self._insert(r) for r in resources]

    def get(self, resource_id):
        row = self.db.execute(
            "SELECT * FROM resources WHERE id = ?", (resource_id,)
        ).fetchone()
        if row is None:
            raise KeyError(resource_id)
        return self._load(row)

    def update(self, resource_id, **changes):
        updated = replace(self.get(resource_id), **changes)  # re-validates
        assignments = ", ".join(f"{f} = ?" for f in FIELDS)
        with self.db:
            self._unique(
                f"UPDATE resources SET {assignments} WHERE id = ?",
                [getattr(updated, f) for f in FIELDS] + [resource_id],
                updated.url,
            )
            self._set_links(resource_id, updated)
        return self.get(resource_id)

    def delete(self, resource_id):
        with self.db:
            cur = self.db.execute("DELETE FROM resources WHERE id = ?", (resource_id,))
            if cur.rowcount == 0:
                raise KeyError(resource_id)
            self._prune()

    def search(self, text=None, topic=None, author=None,
               resource_type=None, license=None, has_solutions=None):
        """Return resources matching every filter that is given."""
        where, params = [], []
        if text:
            escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            where.append("(r.title LIKE ? ESCAPE '\\' OR r.description LIKE ? ESCAPE '\\')")
            params += [f"%{escaped}%"] * 2
        for kind, value in (("topic", topic), ("author", author)):
            if value:
                where.append(
                    f"EXISTS (SELECT 1 FROM resource_{kind}s l "
                    f"JOIN {kind}s n ON n.id = l.{kind}_id "
                    f"WHERE l.resource_id = r.id AND n.name = ?)"
                )
                params.append(value)
        for column, value in (("resource_type", resource_type),
                              ("license", license),
                              ("has_solutions", has_solutions)):
            if value is not None:
                where.append(f"r.{column} = ?")
                params.append(value)
        sql = "SELECT * FROM resources r"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY r.title COLLATE NOCASE, r.id"
        return [self._load(row) for row in self.db.execute(sql, params)]

    def export(self):
        rows = [asdict(r) for r in self.search()]
        for row in rows:
            del row["id"]
        return rows

    def _unique(self, sql, params, url):
        try:
            return self.db.execute(sql, params)
        except sqlite3.IntegrityError as error:
            if "resources.url" in str(error):
                raise DuplicateURL(f"URL already cataloged: {url}") from error
            raise

    def _insert(self, resource):
        cur = self._unique(
            f"INSERT INTO resources ({', '.join(FIELDS)}) VALUES (?, ?, ?, ?, ?, ?)",
            [getattr(resource, f) for f in FIELDS],
            resource.url,
        )
        self._set_links(cur.lastrowid, resource)
        return cur.lastrowid

    def _set_links(self, resource_id, resource):
        for kind, names in (("topic", resource.topics), ("author", resource.authors)):
            self.db.execute(
                f"DELETE FROM resource_{kind}s WHERE resource_id = ?", (resource_id,)
            )
            for position, name in enumerate(names):
                self.db.execute(
                    f"INSERT OR IGNORE INTO {kind}s (name) VALUES (?)", (name,)
                )
                (name_id,) = self.db.execute(
                    f"SELECT id FROM {kind}s WHERE name = ?", (name,)
                ).fetchone()
                columns, values = f"resource_id, {kind}_id", [resource_id, name_id]
                if kind == "author":
                    columns, values = columns + ", position", values + [position]
                marks = ", ".join("?" * len(values))
                self.db.execute(
                    f"INSERT OR IGNORE INTO resource_{kind}s ({columns}) VALUES ({marks})",
                    values,
                )
        self._prune()

    def _prune(self):
        """Remove topics and authors no resource refers to."""
        for kind in ("topic", "author"):
            self.db.execute(
                f"DELETE FROM {kind}s WHERE id NOT IN "
                f"(SELECT {kind}_id FROM resource_{kind}s)"
            )

    def _load(self, row):
        data = dict(row)
        data["has_solutions"] = bool(data["has_solutions"])
        data["topics"] = [r[0] for r in self.db.execute(
            "SELECT t.name FROM topics t JOIN resource_topics l ON l.topic_id = t.id "
            "WHERE l.resource_id = ? ORDER BY t.name", (data["id"],))]
        data["authors"] = [r[0] for r in self.db.execute(
            "SELECT a.name FROM authors a JOIN resource_authors l ON l.author_id = a.id "
            "WHERE l.resource_id = ? ORDER BY l.position", (data["id"],))]
        return Resource(**data)
