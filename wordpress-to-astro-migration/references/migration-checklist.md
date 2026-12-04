# WordPress → Astro Migration Checklist

Use this checklist before running migration commands or scaffolding the target Astro project. Confirm unknowns with the user; do not guess.

## 1. Source data

- [ ] **WXR export file**: path to `*.xml` export from WordPress Tools → Export.
- [ ] **Export completeness**: all content, or selected posts/pages? Includes attachments metadata?
- [ ] **Media files**: are `wp-content/uploads` files available locally, downloadable, or staying on old host/CDN?
- [ ] **Old site base URL**: e.g. `https://example.com` / old blog path, for internal link rewrites.
- [ ] **Encoding/slug check**: inspect a few non-ASCII slugs. WordPress WXR commonly percent-encodes UTF-8 in `wp:post_name` and category/tag nicenames (`%e5%...`). This is WordPress export data; decode during migration unless raw slugs must be preserved.

## 2. Target Astro project

- [ ] **New or existing project**: scaffold new Astro app, or migrate into existing repo.
- [ ] **Project path**: where files should be created.
- [ ] **Content format**: Markdown with frontmatter (`.md`), MDX, or JSON+HTML sidecars.
- [ ] **Routing model**: `/posts/[slug]/`, date-based paths, legacy WordPress paths, or redirects.
- [ ] **Styling/tooling**: Tailwind, plain CSS, existing design system.

## 3. Deployment / adapter

Ask which deployment target the user wants; adapter determines what server features are possible.

| Target | Typical adapter | Server features | Notes |
|---|---|---:|---|
| Pure static | none (static) | No runtime server | Password-protected bodies cannot be truly protected; use external auth/gating or make content unlisted only. |
| Vercel | `@astrojs/vercel` | Yes | Good for Actions/endpoints/on-demand routes. |
| Netlify | `@astrojs/netlify` | Yes | Good for Actions/endpoints/on-demand routes. |
| Cloudflare | `@astrojs/cloudflare` | Yes | Check Node API/runtime compatibility. |
| Node/self-hosted | `@astrojs/node` | Yes | Full control; manage hosting/runtime yourself. |
| Other | confirm | confirm | Check Astro adapter support and SSR/action support. |

- [ ] **Single or dual deploy**: if both Vercel and Netlify, make adapter selection environment-aware.
- [ ] **Environment variables**: list required secrets/vars for deploy targets.

## 4. Content migration scope

- [ ] **Post types**: posts, pages, custom types.
- [ ] **Statuses**: publish only, include drafts, include private.
- [ ] **Metadata**: title, slug, date, modified, excerpt, author, categories, tags, featured image, comments, SEO.
- [ ] **Taxonomy pages**: create `/tag/` and `/category/` index pages and `/tag/[slug]/`, `/category/[slug]/` detail pages when those taxonomies are used; exclude unlisted/protected posts.
- [ ] **Comments**: migrate as data only, import into external system, or omit.
- [ ] **Attachments/uploads**: rewrite URLs to local `/uploads/` or keep remote/CDN.
- [ ] **Body handling**: preserve original WordPress HTML verbatim, or transform shortcodes/embeds/galleries.
- [ ] **Rendering path**: for Astro content collections, render with `entry.rendered?.html` (or `render(entry)`), not raw `body`. This supports preserved HTML bodies and Markdown-authored posts.
- [ ] **Folder organization**: organize posts by `YYYY/MM` (default), `YYYY`, or flat. Ensure Astro content glob uses `**/*.md` and routes use frontmatter `slug` so URLs stay stable.

## 5. Protected / hidden content

- [ ] **No protected content**: normal public posts only.
- [ ] **Unlisted**: accessible by direct URL but excluded from lists/search/RSS/sitemap/tag/category counts; `noindex`.
- [ ] **Password-protected**: requires server-side gate. Do not ship protected body in static HTML/client JS.
- [ ] **Password model**: per-post env var name (e.g. `password: ENV_VAR_PASS_X`), shared secret, or real auth provider.
- [ ] **UX**: password form, unlock cookie/session duration, error states, noindex behavior.

## 6. Server-side features / actions

Identify features that cannot be pure static build artifacts:

- [ ] Contact form / feedback submission
- [ ] Password unlock action/endpoint
- [ ] Search (static client index vs server search)
- [ ] Comments/submissions
- [ ] Preview/draft mode
- [ ] Auth/user accounts
- [ ] Dynamic OG images / image endpoints
- [ ] Redirects/rewrites

For each server feature, record: route/path, runtime, env vars, adapter compatibility, and fallback if static.

## 7. Verification

- [ ] `manifest.json` validation passes (no missing files, no content-hash mismatches); spot-check counts/content.
- [ ] Non-ASCII slugs/URLs resolve correctly.
- [ ] Old internal links/uploads rewritten as intended.
- [ ] RSS/sitemap exclude unlisted/protected content as required.
- [ ] Protected content body absent from static HTML/network payload before unlock.
- [ ] Build passes for selected adapter(s).
