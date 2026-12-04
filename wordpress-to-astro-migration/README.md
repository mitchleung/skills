# WordPress to Astro Migration

An agent skill for migrating a WordPress site to [Astro](https://astro.build/) from a WordPress WXR (XML) export.

It combines a guided migration workflow (`SKILL.md`) with a stdlib-only Python extractor script. The goal is not just to dump content, but to help make the key migration decisions up front: deployment target, URL/content model, protected content, and server-side features.

## What it does

- **Guides migration decisions** before changes are made: static vs Vercel/Netlify/other adapter, new vs existing Astro project, content scope, URL strategy, protected content, and server-side features.
- **Extracts WXR content** into Astro-friendly files: Markdown with frontmatter, attachments/comments/manifest/report JSON, and example Astro files.
- **Preserves content** by keeping the original WordPress HTML body verbatim.
- **Handles WordPress slug encoding** by decoding percent-encoded UTF-8 slugs/nicenames by default.

## Skill contents

```text
wordpress-to-astro-migration/
├── SKILL.md                      # Agent-facing skill instructions
├── README.md                     # Human-facing documentation
├── references/
│   └── migration-checklist.md    # Decision checklist
└── scripts/
    └── migrate-wxr-to-astro.py   # Stdlib-only WXR extractor
```

## Quick start

1. Export your WordPress content as WXR/XML (`Tools → Export` in WordPress).
2. Run the extractor:

   ```bash
   python3 scripts/migrate-wxr-to-astro.py \
     --input /path/to/export.xml \
     --out ./astro-export \
     --format md
   ```

3. Review the generated report and manifest, then wire the exported content into your Astro project.

## Script usage

```bash
python3 scripts/migrate-wxr-to-astro.py \
  --input export.xml \
  --out ./astro-export \
  [--format md|json-html] \
  [--post-types post,page] \
  [--include-drafts] \
  [--include-private] \
  [--decode-slugs|--no-decode-slugs] \
  [--group-by year-month|year|none]
```

### Flags

| Flag | Default | Description |
|---|---:|---|
| `--input` | required | Path to WXR XML export |
| `--out` | required | Output directory |
| `--format` | `md` | `md` for Markdown + frontmatter, `json-html` for `.json` metadata + `.html` body |
| `--post-types` | `post,page` | Comma-separated WordPress post types to export |
| `--include-drafts` | off | Include draft posts |
| `--include-private` | off | Include private posts |
| `--decode-slugs` | on | Decode percent-encoded UTF-8 slugs/nicenames |
| `--no-decode-slugs` | off | Keep raw encoded slugs/nicenames |
| `--group-by` | `year-month` | Organize posts by `YYYY/MM`, `YYYY`, or `none` |

## Output

Default layout:

```text
astro-export/
├── posts/
│   └── YYYY/
│       └── MM/
│           └── <slug>.md
├── pages/
│   └── <slug>.md
├── attachments.json
├── comments.json
├── manifest.json
├── report.md
└── astro/
    ├── content.config.ts
    └── [slug].astro.example
```

- **`manifest.json`** - migration artifact/report with counts, per-item hashes, and post-export validation (missing files/hash mismatches); not a runtime-generated Astro file.
- **`attachments.json`** - attachment metadata map.
- **`comments.json`** - exported comments keyed by post id.
- **`astro/`** - example Astro content config and route starter.

## Validation

After export, the script re-reads generated files and verifies:

- Every exported item has an output file
- The exported body/content hash matches the `content_sha256` recorded in `manifest.json`

The result is printed to console and written to `manifest.json` (`validation`) and `report.md`. A `FAIL` means missing files or content mismatches and should be investigated before using the export.

## Migration decisions the skill asks about

The agent-facing skill (`SKILL.md`) is designed to confirm:

- **Source data** - WXR path, uploads/media availability, old site base URL.
- **Target** - new or existing Astro project.
- **Deployment/adapter** - pure static, Vercel, Netlify, Cloudflare, Node, or other.
- **Content scope** - post types, drafts/private, comments, URL structure.
- **Protected content** - public, unlisted, or password-protected. Password-protected bodies must be gated server-side; static HTML must not leak protected content.
- **Server-side features** - contact forms, search, auth, previews, actions/endpoints.

See [`references/migration-checklist.md`](./references/migration-checklist.md) for the full checklist.

## Caveats

- **WordPress encoded slugs**: WXR exports often contain percent-encoded UTF-8 in `wp:post_name` and taxonomy nicenames (`%e5%...`). This comes from WordPress export data, not Python. The script decodes by default.
- **Year/month folders**: default post output is `posts/YYYY/MM/<slug>.md`. Make sure your Astro content glob uses `**/*.md` and routes use frontmatter `slug` so URLs remain stable.
- **Protected content**: “hidden from UI” is not real protection in a static build. If content is password-protected, keep the body out of static HTML and verify it server-side.
- **Original HTML**: the script preserves WordPress HTML body verbatim. Plan a cleanup pass for embeds, galleries, shortcodes, and old internal URLs as needed.

## License

MIT - see the repository [`LICENSE`](../LICENSE).
