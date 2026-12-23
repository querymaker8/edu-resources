# edures

A command-line catalog of online educational resources, stored in SQLite.
Needs Python 3.10 or later and no third-party packages to run.

## Quick start

Run from the repository root:

```sh
python -m edures import sample_data.json   # placeholder records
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
`resources.db` in the current directory; override it with `--db PATH`
(before the command) or the `EDURES_DB` environment variable.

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

The database file is ignored by Git. To version the catalog, commit a JSON
export. `import` only adds records: it rejects the whole file if any URL is
already cataloged.

## Web front-end

`docs/` is a static page for GitHub Pages that searches and filters the
catalog. It reads `docs/catalog.json`, not the database, which is ignored by
Git. To publish your changes:

```sh
python -m edures export > docs/catalog.json
git add docs/catalog.json
git commit -m "Update catalog"
git push
```

`catalog.json` starts with the placeholder records. Exporting replaces the
whole file with the contents of your database. On a new clone, load the
published catalog first with `python -m edures import docs/catalog.json`.

One-time setup: in the repository's **Settings > Pages**, choose **Deploy from
a branch**, then branch `main` and folder `/docs`.

To preview locally, run `python -m http.server -d docs` and open
<http://localhost:8000>.

## Tests

```sh
python -m unittest -v
```
