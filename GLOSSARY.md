# Glossary

Plain language definitions for terms used in this skills repository.

## Agent skill

A reusable instruction pack for a coding agent. A skill lives in its own folder and contains a `SKILL.md` file, plus optional supporting files.

## `SKILL.md`

The required file inside a skill folder. It tells an agent what the skill does, when to use it, and how to follow the workflow.

## Frontmatter

The YAML block at the top of `SKILL.md`. It includes metadata such as `name` and `description`.

## `name`

The skill identifier in frontmatter. It should match the skill folder name and use lowercase letters with hyphens.

## `description`

The frontmatter field that explains what the skill does and when an agent should use it. It should include plain trigger phrases that users might say.

## Reference

A file in `references/` that an agent reads only when needed. References hold detail that would make `SKILL.md` too long.

## Script

An executable helper in `scripts/`. Scripts are for repeatable or deterministic work, such as extracting data from a WXR export.

## Template

A file in `templates/` that shows a starting shape for an output file or document.

## Asset

A file in `assets/` that is copied or embedded into an output, such as an image or static resource.

## WXR

WordPress eXtended RSS, the XML export format WordPress uses for posts, pages, comments, attachments, and metadata.

## Percent encoded slug

A slug where some characters are written as `%xx` UTF-8 bytes, such as `%e5%b9%b4`. WordPress exports can contain these in `wp:post_name` and taxonomy nicenames.

## Migration manifest

The `manifest.json` file produced by the migration script. It records counts, exported items, hashes, and validation results. It is a migration report artifact, not a runtime file.

## Validation

The post export check performed by the migration script. It confirms output files exist and that exported content hashes match the manifest.