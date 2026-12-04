# Skills

## Stack

- **Language / Runtime**: Markdown, Python 3 (stdlib only for scripts)
- **Framework**: Agent skill format (`SKILL.md` with YAML frontmatter)
- **Key dependencies**: None at runtime; `package.json` is metadata only
- **Package manager**: npm (metadata only)

## Build approach

<TBD, set by /scope>

## Commands

```bash
# Validate a Python skill script
python3 -m py_compile <skill>/scripts/<script>.py

# Run the WordPress to Astro migration extractor
python3 wordpress-to-astro-migration/scripts/migrate-wxr-to-astro.py --input export.xml --out ./astro-export --format md
```

## Specs

Stored in `docs/specs/`. Format: `docs/specs/NNNN-title.md`.

## Rules

- Each skill lives in its own top level folder named with a lowercase hyphenated id.
- Every skill must include `SKILL.md` with YAML frontmatter: `name` (matches folder) and `description` (third person, trigger rich).
- Keep `SKILL.md` lean; put bulky detail in `references/`, deterministic logic in `scripts/`, output shapes in `templates/`, static files in `assets/`.
- Scripts should be self contained and portable; prefer stdlib Python with clear CLI flags.
- Do not commit secrets, tokens, `.env` files, or real migration exports/site data.
- Human facing docs go in `README.md`; agent facing instructions go in `SKILL.md`.

## Agent skills

None installed. Discovery deferred (engineer chose "Not now, later").

## Context files

- [wordpress-to-astro-migration/AGENTS.md](wordpress-to-astro-migration/AGENTS.md): WordPress WXR to Astro migration skill, script, and checklist conventions.

_Drafted by /audit from the repo, worth a quick human pass. Edit freely: once a line stops matching this draft, later runs treat it as curated and will flag rather than overwrite it._
