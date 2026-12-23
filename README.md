# edures

A command-line catalog of online educational resources, stored in SQLite.
Needs Python 3.10 or later and no third-party packages to run.

## Quick start

Run from the repository root. The included database has two placeholder records:

```sh
python -m edures list
python -m edures show 1
```

Add a resource:

```sh
python -m edures add \
  --title "My Course" --url "https://example.org/course" \
  --type courseware --license "CC BY 4.0" \
  --topic physics --topic mechanics --author "D. Example" \
  --solutions --description "Short summary"
```

Search (filters combine with AND):

```sh
python -m edures list --topic mathematics --solutions
python -m edures list --type e-book --license GPL-3.0
python -m edures list --text algebra
```

Other commands:

```sh
python -m edures update 1 --no-solutions
python -m edures delete 2
python -m edures export > catalog.json
```

`pip install .` also provides an `edures` command. The database is
`docs/resources.db` when the current directory has a `docs/` folder, and
`resources.db` otherwise; override it with `--db PATH` (before the command) or
the `EDURES_DB` environment variable.

## Data model

| Field         | Notes                                      |
|---------------|--------------------------------------------|
| title         | required                                   |
| url           | required, unique, http or https            |
| resource_type | required, free text                        |
| license       | required, free text (`unknown` if unclear) |
| has_solutions | true/false, default false                  |
| description   | optional                                   |
| topics        | zero or more, many-to-many                 |
| authors       | zero or more, many-to-many, order kept     |

Matching on topic, author, type and license ignores ASCII letter case.
Type and license are free text, so pick one spelling and stick to it
(`CC BY 4.0` and `CC-BY-4.0` are treated as different).

Git tracks `docs/resources.db` and ignores other database files. `import` only
adds records: it rejects the whole file if any URL is
already cataloged.

## Web front-end

`docs/` is a static page for GitHub Pages that searches and filters the
catalog. It reads the SQLite database `docs/resources.db` directly in the
browser, using [sql.js](https://github.com/sql-js/sql.js) 1.17.0 (included in
`docs/vendor/`). To publish your changes:

```sh
git add docs/resources.db
git commit -m "Update catalog"
git push
```

Everything in the database is public once pushed. Git cannot merge two edited
copies of a database, so pull before you make changes.

`resources.db` starts with the placeholder records. If you already have a
`resources.db` in the repository root, copy it over `docs/resources.db`.

One-time setup: in the repository's **Settings > Pages**, choose **Deploy from
a branch**, then branch `main` and folder `/docs`.

To preview locally, run `python -m http.server -d docs` and open
<http://localhost:8000>.

## Tests

```sh
python -m unittest -v
```
