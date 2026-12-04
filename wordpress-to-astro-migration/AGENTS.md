# WordPress to Astro Migration

## Overview

This skill guides migration from a WordPress WXR export to an Astro project. It includes a stdlib Python extractor script and reference checklist for content, deployment, protected content, and server side decisions.

## Key files

| File | Owns |
|---|---|
| `SKILL.md` | Agent facing workflow and trigger description |
| `README.md` | Human facing usage and script documentation |
| `scripts/migrate-wxr-to-astro.py` | WXR extraction, output generation, and validation |
| `references/migration-checklist.md` | Decision checklist for migration planning |

## Commands

```bash
# Validate script syntax
python3 -m py_compile scripts/migrate-wxr-to-astro.py

# Run extraction
python3 scripts/migrate-wxr-to-astro.py --input export.xml --out ./astro-export --format md
```

## Conventions

- Keep the script stdlib only and portable.
- Preserve original WordPress HTML body verbatim unless a transform is explicitly requested.
- Default post output is `posts/YYYY/MM/<slug>.md`; keep Astro globs on `**/*.md` and routes slug based.
- Decode percent encoded WordPress slugs/nicenames by default; keep `--no-decode-slugs` for raw values.
- Treat `manifest.json`, `attachments.json`, `comments.json`, and `report.md` as migration artifacts, not runtime app files.

## Gotchas

- Percent encoded UTF-8 slugs come from WordPress WXR data, not Python.
- Password protected content must not ship in static HTML; gate it server side.
- Post export validation should pass before trusting the export (no missing files, no content hash mismatches).

_Drafted by /audit from the repo, worth a quick human pass. Edit freely: once a line stops matching this draft, later runs treat it as curated and will flag rather than overwrite it._
