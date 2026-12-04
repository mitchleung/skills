---
name: wordpress-to-astro-migration
description: Migrate a WordPress site to Astro from a WXR export, with guided decisions for deployment target, content model, protected content, and server-side features. Use when the user wants to migrate WordPress to Astro, convert a WXR/XML export to Astro content collections, move a WordPress blog to Astro, plan a WordPress-to-Astro migration, or asks how to handle slugs, uploads, protected posts, or adapters during migration.
---

# WordPress to Astro Migration

Guide a WordPress-to-Astro migration end-to-end: gather inputs, make deployment/content decisions, run the WXR extraction script, scaffold/adapt the Astro project, and verify the result.

## Before starting

Ask the user to confirm the migration shape before making changes. Use `references/migration-checklist.md` as the decision checklist. Cover at least:

- **Source data**: WXR XML export path; whether media/uploads are available locally or need download; WordPress site URL/base for rewriting old links.
- **Target**: existing Astro project path or new scaffold; Astro version preference if any.
- **Deployment/adapter**: pure static, Vercel, Netlify, Cloudflare, Node, or other. Adapter choice affects server features.
- **Content scope**: posts/pages/custom post types; drafts/private; comments; attachments; URL structure (`/posts/[slug]/`, date-based, preserve old paths); tag/category index and detail pages.
- **Protected content**: public only, unlisted/hidden, or password-protected. If password-protected, confirm server-side gating is required (static HTML must not contain protected body).
- **Server-side features**: contact forms, search, comments, auth, newsletter, preview mode, image optimization, redirects. Identify anything needing `prerender = false`, endpoints, or actions.
- **Content cleanup**: keep WordPress HTML as-is, or convert/clean embeds, galleries, shortcodes, internal URLs, and uploads paths.

Do not assume an adapter or password model. Pick defaults only after the user confirms.

## Workflow

1. **Inventory the export**
   - Inspect the WXR file and report counts (items, posts, pages, attachments, drafts/private) before migrating.
   - Identify encoding/slug issues. WordPress WXR often percent-encodes non-ASCII `wp:post_name` and taxonomy nicenames as UTF-8 `%xx` sequences; this comes from WordPress export data, not Python. The bundled script decodes them by default (`--decode-slugs`); use `--no-decode-slugs` only when raw encoded slugs must be preserved.

2. **Extract content**
   - Run `scripts/migrate-wxr-to-astro.py`:
     ```bash
     python3 scripts/migrate-wxr-to-astro.py \
       --input /path/to/export.xml \
       --out /path/to/astro-export \
       --format md
     ```
   - Useful flags: `--post-types post,page`, `--include-drafts`, `--include-private`, `--no-decode-slugs`, `--group-by year-month|year|none`.
   - Default post layout is `posts/YYYY/MM/<slug>.md` (year/month folders by frontmatter date). Use `--group-by none` for flat output.
   - Review `manifest.json`, `report.md`, `attachments.json`, and `comments.json`. Check the validation summary (PASS/FAIL, missing files, content-hash mismatches). Treat `manifest.json` as a migration artifact/report, not a runtime-generated file.

3. **Scaffold or adapt Astro**
   - If new project, scaffold Astro and install needed integrations (sitemap, adapter, Tailwind, etc.) based on the confirmed deployment target.
   - If existing project, adapt content collections and routes to the exported frontmatter.
   - Use the exported `astro/content.config.ts` example as a starting point; extend schema for project needs (`visibility`, `password`, etc.).

4. **Wire routes and content rendering**
   - Create/adjust `src/content.config.ts`, post/page routes, index/archive/tag/category/rss/sitemap as needed.
   - Preserve original body HTML initially unless the user asked for conversion.
   - When rendering content collection entries, prefer `entry.rendered?.html` (or Astro `render(entry)`) over raw `body`. This keeps migrated HTML bodies working and also renders Markdown-authored posts correctly. Avoid injecting raw `body` with `set:html` unless the project intentionally supports raw HTML only.
   - Rewrite old WordPress internal URLs/uploads paths deliberately; keep a mapping/report.

5. **Handle protected content and server features**
   - For pure static sites, do not implement fake password protection. Protected body content must not be shipped in static HTML.
   - For Vercel/Netlify/Node/server adapters, gate protected content server-side: `prerender = false` route, server endpoint, or Astro Action. Verify cookie/session behavior and `noindex`/sitemap/listing exclusion.
   - For contact/forms/search/auth, choose standard Astro primitives first (Actions, endpoints, on-demand routes) and keep them adapter-portable.

6. **Verify**
   - Build the Astro project. If dual-deploy is requested, verify with both adapter targets.
   - Spot-check counts against `manifest.json`, confirm validation passed, sample slugs (especially non-ASCII), internal links, uploads, embeds/galleries, and protected-post behavior.
   - Report what was migrated, what was intentionally skipped, and what needs manual follow-up.

## Resources

- `scripts/migrate-wxr-to-astro.py` — stdlib-only WXR extractor. Preserves HTML body verbatim; exports Markdown/JSON+HTML, attachments, comments, manifest, report, and Astro example files.
- `references/migration-checklist.md` — decision checklist for data prep, adapter/deploy target, URL strategy, protected content, and server-side features. Read before proposing a migration plan.
