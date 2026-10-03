# Contributing to SCST

SCST accepts contributions as source-backed notes, code patterns, example cases, flashcards, and book chapters.

## Contribution Types

| Type | Requirement |
|:---|:---|
| Source summary | Source path, version or manifest, conversion status, and boundary statement. |
| Method note | Task, platform, input assumptions, preferred source layer, outputs, and failure modes. |
| Code pattern | Language/framework, input object, required metadata, core functions, output, source path, validation status. |
| Example case | Public or source-bundled data, command, environment, expected outputs, and smoke-test result. |
| Book chapter | Quarto `.qmd` with frontmatter, source files, status, claims, and typed relations. |

## Validation Status

Use these labels consistently:

- `source-backed`
- `pattern-seed`
- `reviewed-pattern`
- `runnable-example`
- `runner-backed`

Do not mark copied book code, training code, or generated patterns as locally validated without runner or smoke-test evidence.

## Source Boundaries

- Do not rewrite raw source files.
- Do not commit large raw archives, videos, image mirrors, or execution outputs.
- Put rerun outputs under `outputs/`.
- Keep Chinese-facing explanations, but preserve English package, function, object, and database names.

## Checks

Before opening a pull request or publishing a release, run:

```powershell
python scripts\maintenance\catalog_new_materials.py --write-report
python scripts\maintenance\validate_scio_wiki.py
python scripts\book\validate_book_structure.py
python -m pytest -q
quarto render book --to html
```

When the inventory report shows new or changed source material, update source summaries, indexes, code-library extraction, patterns, examples, or book chapters before refreshing the local baseline with `--write-baseline`.
