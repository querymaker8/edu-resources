CREATE TABLE IF NOT EXISTS resources (
    id            INTEGER PRIMARY KEY,
    title         TEXT    NOT NULL CHECK (trim(title) <> ''),
    resource_type TEXT    NOT NULL COLLATE NOCASE,
    license       TEXT    NOT NULL COLLATE NOCASE,
    has_solutions INTEGER NOT NULL DEFAULT 0 CHECK (has_solutions IN (0, 1)),
    description   TEXT    NOT NULL DEFAULT '',
    url           TEXT    NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS topics (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE
);

CREATE TABLE IF NOT EXISTS authors (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE
);

CREATE TABLE IF NOT EXISTS resource_topics (
    resource_id INTEGER NOT NULL REFERENCES resources(id) ON DELETE CASCADE,
    topic_id    INTEGER NOT NULL REFERENCES topics(id),
    PRIMARY KEY (resource_id, topic_id)
);

CREATE TABLE IF NOT EXISTS resource_authors (
    resource_id INTEGER NOT NULL REFERENCES resources(id) ON DELETE CASCADE,
    author_id   INTEGER NOT NULL REFERENCES authors(id),
    position    INTEGER NOT NULL,  -- preserves author order
    PRIMARY KEY (resource_id, author_id)
);
