#!/usr/bin/env python3
"""
Migrate a WordPress WXR export to Astro content-collection files.

Generic, stdlib-only. Preserves original HTML body verbatim and exports
metadata for Astro content collections.

Usage:
  python3 migrate-wxr-to-astro.py \
    --input export.xml \
    --out ./astro-export \
    [--format md|json-html] \
    [--post-types post,page] \
    [--include-drafts] [--include-private] \
    [--decode-slugs/--no-decode-slugs]     [--group-by none|year|year-month]

Outputs (default --format md, --group-by year-month):
  <out>/posts/YYYY/MM/<slug>.md
  <out>/pages/<slug>.md
  <out>/attachments.json
  <out>/comments.json
  <out>/manifest.json
  <out>/report.md
  <out>/astro/content.config.ts      (example)
  <out>/astro/[slug].astro.example   (example)
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote

NS = {
    "excerpt": "http://wordpress.org/export/1.2/excerpt/",
    "content": "http://purl.org/rss/1.0/modules/content/",
    "wfw": "http://wellformedweb.org/CommentAPI/",
    "dc": "http://purl.org/dc/elements/1.1/",
    "wp": "http://wordpress.org/export/1.2/",
}


def txt(el, path, default=""):
    if el is None:
        return default
    v = el.findtext(path, default=default, namespaces=NS)
    return v if v is not None else default


def decode_maybe(value: str, decode: bool) -> str:
    if not decode or not value:
        return value
    # WordPress WXR often percent-encodes non-ASCII slugs/nicenames in wp:post_name/category nicename.
    try:
        return unquote(value)
    except Exception:
        return value


def slugify_fallback(value: str) -> str:
    v = value.strip().lower()
    v = re.sub(r"[^a-z0-9\-]+", "-", v)
    v = re.sub(r"-+", "-", v).strip("-")
    return v or "untitled"


def safe_filename(slug: str, post_id: str) -> str:
    # Keep Unicode readable names, but remove path separators/control chars.
    base = (slug or f"post-{post_id}").strip().replace("/", "-").replace("\\", "-")
    base = re.sub(r"[\x00-\x1f\x7f]", "", base)
    base = re.sub(r"\s+", "-").replace("-+", "-")
    base = re.sub(r"-+", "-", base).strip("-")
    return (base[:180] or f"post-{post_id}")


def yaml_scalar(value):
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        if not value:
            return "[]"
        lines = []
        for item in value:
            if isinstance(item, dict):
                lines.append("-")
                for l in yaml_scalar(item).splitlines():
                    lines.append(f"  {l}")
            elif isinstance(item, list):
                lines.append(f"- {yaml_scalar(item)}")
            else:
                lines.append(f"- {yaml_scalar(item)}")
        return "\n".join(lines)
    if isinstance(value, dict):
        if not value:
            return "{}"
        lines = []
        for k, v in value.items():
            key = re.sub(r"[^A-Za-z0-9_-]", "_", str(k))
            if isinstance(v, (dict, list)) and v:
                lines.append(f"{key}:")
                for l in yaml_scalar(v).splitlines():
                    lines.append(f"  {l}")
            else:
                lines.append(f"{key}: {yaml_scalar(v)}")
        return "\n".join(lines)
    return json.dumps(str(value), ensure_ascii=False)


def frontmatter(data: dict) -> str:
    return "---\n" + yaml_scalar(data) + "\n---\n"


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def ensure_dir(p: Path):
    p.mkdir(parents=True, exist_ok=True)


def parse_args():
    ap = argparse.ArgumentParser(description="Migrate WordPress WXR to Astro content files")
    ap.add_argument("--input", required=True, help="Path to WXR XML file")
    ap.add_argument("--out", required=True, help="Output directory")
    ap.add_argument("--format", choices=["md", "json-html"], default="md")
    ap.add_argument("--include-drafts", action="store_true")
    ap.add_argument("--include-private", action="store_true")
    ap.add_argument("--post-types", default="post,page",
                    help="Comma-separated wp:post_type values to export (default: post,page)")
    ap.add_argument("--decode-slugs", dest="decode_slugs", action="store_true", default=True,
                    help="Decode percent-encoded slugs/nicenames (default: true)")
    ap.add_argument("--no-decode-slugs", dest="decode_slugs", action="store_false",
                    help="Keep percent-encoded slugs/nicenames as-is")
    ap.add_argument("--group-by", choices=["none", "year", "year-month"], default="year-month",
                    help="Organize exported posts into date subfolders (default: year-month)")
    return ap.parse_args()


def build_attachment_map(items, decode_slugs: bool):
    att = {}
    for it in items:
        if txt(it, "wp:post_type") != "attachment":
            continue
        pid = txt(it, "wp:post_id")
        attached_file = ""
        alt = ""
        for m in it.findall("wp:postmeta", NS):
            k = txt(m, "wp:meta_key")
            v = txt(m, "wp:meta_value")
            if k == "_wp_attached_file":
                attached_file = v
            elif k == "_wp_attachment_image_alt":
                alt = v
        att[pid] = {
            "id": pid,
            "title": txt(it, "title"),
            "slug": decode_maybe(txt(it, "wp:post_name"), decode_slugs),
            "url": txt(it, "wp:attachment_url") or txt(it, "guid"),
            "attached_file": attached_file,
            "alt": alt,
            "post_parent": txt(it, "wp:post_parent"),
        }
    return att


def extract_comments(item):
    comments = []
    for c in item.findall("wp:comment", NS):
        comments.append({
            "id": txt(c, "wp:comment_id"),
            "author": txt(c, "wp:comment_author"),
            "author_url": txt(c, "wp:comment_author_url"),
            "date": txt(c, "wp:comment_date_gmt") or txt(c, "wp:comment_date"),
            "content": txt(c, "wp:comment_content"),
            "approved": txt(c, "wp:comment_approved"),
            "type": txt(c, "wp:comment_type"),
            "parent": txt(c, "wp:comment_parent"),
        })
    return comments


def extract_item(item, attachments, decode_slugs: bool):
    post_type = txt(item, "wp:post_type")
    status = txt(item, "wp:status")
    pid = txt(item, "wp:post_id")
    raw_slug = txt(item, "wp:post_name") or slugify_fallback(txt(item, "title")) or f"{post_type}-{pid}"
    slug = decode_maybe(raw_slug, decode_slugs)

    cats, tags = [], []
    for c in item.findall("category"):
        domain = c.get("domain", "")
        entry = {
            "slug": decode_maybe(c.get("nicename", ""), decode_slugs),
            "name": (c.text or "").strip(),
        }
        if domain == "category":
            cats.append(entry)
        elif domain == "post_tag":
            tags.append(entry)

    meta = {}
    for m in item.findall("wp:postmeta", NS):
        k = txt(m, "wp:meta_key")
        v = txt(m, "wp:meta_value")
        if k:
            meta.setdefault(k, v)

    thumb_id = meta.get("_thumbnail_id", "")
    featured = attachments.get(thumb_id) if thumb_id else None
    content_html = item.findtext("{http://purl.org/rss/1.0/modules/content/}encoded") or ""
    excerpt_html = item.findtext("{http://wordpress.org/export/1.2/excerpt/}encoded") or ""

    return {
        "id": int(pid) if pid.isdigit() else pid,
        "wp_post_id": pid,
        "title": txt(item, "title"),
        "slug": slug,
        "status": status,
        "post_type": post_type,
        "date": txt(item, "wp:post_date_gmt") or txt(item, "wp:post_date"),
        "date_local": txt(item, "wp:post_date"),
        "modified": txt(item, "wp:post_modified_gmt") or txt(item, "wp:post_modified"),
        "modified_local": txt(item, "wp:post_modified"),
        "link": txt(item, "link"),
        "guid": txt(item, "guid"),
        "author": txt(item, "dc:creator"),
        "excerpt_html": excerpt_html,
        "content_html": content_html,
        "categories": cats,
        "tags": tags,
        "featured_image": {
            "id": thumb_id,
            "url": (featured or {}).get("url", ""),
            "attached_file": (featured or {}).get("attached_file", ""),
            "alt": (featured or {}).get("alt", ""),
        } if thumb_id else None,
        "comment_status": txt(item, "wp:comment_status"),
        "ping_status": txt(item, "wp:ping_status"),
        "post_parent": txt(item, "wp:post_parent"),
        "menu_order": int(txt(item, "wp:menu_order") or 0),
        "is_sticky": txt(item, "wp:is_sticky") == "1",
        "comments": extract_comments(item),
    }


def should_export(rec, allowed_types, include_drafts, include_private):
    if rec["post_type"] not in allowed_types:
        return False
    if rec["status"] == "publish":
        return True
    if rec["status"] == "draft" and include_drafts:
        return True
    if rec["status"] == "private" and include_private:
        return True
    return False


def write_md(rec, dest: Path):
    fm = {
        "title": rec["title"],
        "slug": rec["slug"],
        "wp_post_id": rec["id"],
        "date": rec["date"],
        "date_local": rec["date_local"],
        "modified": rec["modified"],
        "status": rec["status"],
        "post_type": rec["post_type"],
        "author": rec["author"],
        "link": rec["link"],
        "excerpt_html": rec["excerpt_html"],
        "categories": rec["categories"],
        "tags": rec["tags"],
        "featured_image": rec["featured_image"],
        "comment_count": len(rec["comments"]),
        "comment_status": rec["comment_status"],
        "ping_status": rec["ping_status"],
        "menu_order": rec["menu_order"],
        "is_sticky": rec["is_sticky"],
        "post_parent": rec["post_parent"],
    }
    body = rec["content_html"] or ""
    if body.startswith("---"):
        body = "\n" + body
    dest.write_text(frontmatter(fm) + "\n" + body + ("\n" if not body.endswith("\n") else ""), encoding="utf-8")


def write_json_html(rec, base: Path):
    meta = dict(rec)
    content_html = meta.pop("content_html")
    base.with_suffix(".json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    base.with_suffix(".html").write_text(content_html or "", encoding="utf-8")


CONTENT_CONFIG_TS = """// Example Astro 5 content collection config.
// Copy to src/content.config.ts in your Astro project and adjust paths/schema.
import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';

const imageSchema = z.object({
  id: z.string().optional(),
  url: z.string().optional(),
  attached_file: z.string().optional(),
  alt: z.string().optional(),
}).nullable();

const taxonomySchema = z.object({ slug: z.string(), name: z.string() });

const baseSchema = z.object({
  title: z.string(),
  slug: z.string(),
  wp_post_id: z.union([z.number(), z.string()]),
  date: z.string(),
  date_local: z.string().optional(),
  modified: z.string().optional(),
  status: z.string(),
  post_type: z.string(),
  author: z.string().optional(),
  link: z.string().optional(),
  excerpt_html: z.string().optional(),
  categories: z.array(taxonomySchema).default([]),
  tags: z.array(taxonomySchema).default([]),
  featured_image: imageSchema.optional(),
  comment_count: z.number().default(0),
  comment_status: z.string().optional(),
  ping_status: z.string().optional(),
  menu_order: z.number().default(0),
  is_sticky: z.boolean().default(false),
  post_parent: z.string().optional(),
});

export const collections = {
  posts: defineCollection({
    loader: glob({ pattern: '**/*.md', base: './src/content/posts' }),
    schema: baseSchema,
  }),
  pages: defineCollection({
    loader: glob({ pattern: '**/*.md', base: './src/content/pages' }),
    schema: baseSchema,
  }),
};
"""

POST_PAGE_ASTRO = """---
import { getCollection } from 'astro:content';

export async function getStaticPaths() {
  const posts = await getCollection('posts', ({ data }) => data.status === 'publish');
  return posts.map((post) => ({ params: { slug: post.data.slug }, props: { post } }));
}

const { post } = Astro.props;
// post.body contains the original WordPress HTML preserved by the migration.
---
<html>
  <head><title>{post.data.title}</title></head>
  <body>
    <article>
      <h1>{post.data.title}</h1>
      {post.data.featured_image?.url && (
        <img src={post.data.featured_image.url} alt={post.data.featured_image.alt || ''} />
      )}
      <div class="wp-content" set:html={post.body} />
    </article>
  </body>
</html>
"""



def _read_exported_body(path: Path, fmt: str) -> str:
    text = path.read_text(encoding="utf-8")
    if fmt == "json-html":
        return text
    # md: strip frontmatter
    if text.startswith("---\n"):
        parts = text.split("\n---\n", 1)
        if len(parts) == 2:
            body = parts[1]
            # write_md writes frontmatter + "\n" + body
            if body.startswith("\n"):
                body = body[1:]
            return body
    return text


def validate_exports(out: Path, exported: list, fmt: str) -> dict:
    missing = []
    hash_mismatches = []
    checked = 0
    for rec in exported:
        rel = rec["output"]
        out_path = out / rel
        if fmt == "json-html":
            # manifest points to .json; body is in .html
            body_path = out_path.with_suffix(".html")
        else:
            body_path = out_path
        if not body_path.exists():
            missing.append(rel)
            continue
        body = _read_exported_body(body_path, fmt)
        actual_hash = sha256_text(body)
        expected_hash = rec.get("content_sha256", "")
        if actual_hash != expected_hash:
            hash_mismatches.append({
                "output": rel,
                "expected_content_sha256": expected_hash,
                "actual_content_sha256": actual_hash,
                "actual_bytes": len(body.encode("utf-8")),
            })
        checked += 1
    return {
        "checked": checked,
        "missing_files": missing,
        "hash_mismatches": hash_mismatches,
        "ok": len(missing) == 0 and len(hash_mismatches) == 0,
    }
def main():
    args = parse_args()
    input_path = Path(args.input)
    out = Path(args.out)
    if not input_path.exists():
        print(f"Input not found: {input_path}", file=sys.stderr)
        sys.exit(2)

    allowed_types = {t.strip() for t in args.post_types.split(",") if t.strip()}
    print(f"Parsing {input_path} ...")
    tree = ET.parse(str(input_path))
    channel = tree.getroot().find("channel")
    if channel is None:
        print("Invalid WXR: missing channel", file=sys.stderr)
        sys.exit(2)

    items = channel.findall("item")
    attachments = build_attachment_map(items, args.decode_slugs)
    print(f"Found {len(items)} items, {len(attachments)} attachments")

    exported, skipped, comments_by_post, used_names = [], [], {}, {}

    for item in items:
        post_type = txt(item, "wp:post_type")
        if post_type not in allowed_types:
            continue
        rec = extract_item(item, attachments, args.decode_slugs)
        if not should_export(rec, allowed_types, args.include_drafts, args.include_private):
            skipped.append({"id": rec["id"], "slug": rec["slug"], "type": rec["post_type"], "status": rec["status"]})
            continue

        type_dir = out / ("posts" if rec["post_type"] == "post" else "pages" if rec["post_type"] == "page" else rec["post_type"])
        if rec["post_type"] == "post" and args.group_by != "none":
            date_src = rec.get("date") or rec.get("date_local") or ""
            m = re.match(r"^(\d{4})-(\d{2})", date_src)
            if m:
                year, month = m.group(1), m.group(2)
                type_dir = out / "posts" / year
                if args.group_by == "year-month":
                    type_dir = type_dir / month
        ensure_dir(type_dir)
        fname = safe_filename(rec["slug"], str(rec["id"]))
        key = (str(type_dir.relative_to(out)), fname)
        if key in used_names:
            fname = f"{fname}-{rec['id']}"
        used_names[key] = rec["id"]

        base = type_dir / fname
        if args.format == "md":
            write_md(rec, base.with_suffix(".md"))
            out_path = str(base.with_suffix(".md").relative_to(out))
        else:
            write_json_html(rec, base)
            out_path = str(base.with_suffix(".json").relative_to(out))

        if rec["comments"]:
            comments_by_post[str(rec["id"])] = {
                "wp_post_id": rec["id"],
                "slug": rec["slug"],
                "comments": rec["comments"],
            }

        exported.append({
            "wp_post_id": rec["id"],
            "post_type": rec["post_type"],
            "status": rec["status"],
            "slug": rec["slug"],
            "title": rec["title"],
            "date": rec["date"],
            "output": out_path,
            "content_sha256": sha256_text(rec["content_html"] or ""),
            "excerpt_sha256": sha256_text(rec["excerpt_html"] or ""),
            "content_bytes": len((rec["content_html"] or "").encode("utf-8")),
            "comment_count": len(rec["comments"]),
            "has_featured_image": bool(rec["featured_image"]),
        })

    ensure_dir(out)
    (out / "attachments.json").write_text(json.dumps(attachments, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "comments.json").write_text(json.dumps(comments_by_post, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    validation = validate_exports(out, exported, args.format)

    manifest = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "input": str(input_path),
        "format": args.format,
        "decode_slugs": args.decode_slugs,
        "group_by": args.group_by,
        "counts": {
            "items_total": len(items),
            "attachments_total": len(attachments),
            "exported": len(exported),
            "skipped": len(skipped),
            "posts_exported": sum(1 for r in exported if r["post_type"] == "post"),
            "pages_exported": sum(1 for r in exported if r["post_type"] == "page"),
        },
        "validation": validation,
        "exported": exported,
        "skipped": skipped,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    astro_dir = out / "astro"
    ensure_dir(astro_dir)
    (astro_dir / "content.config.ts").write_text(CONTENT_CONFIG_TS, encoding="utf-8")
    (astro_dir / "[slug].astro.example").write_text(POST_PAGE_ASTRO, encoding="utf-8")

    v = manifest["validation"]
    report = [
        "# WXR → Astro migration report", "",
        f"- Generated: {manifest['generated_at']}",
        f"- Input: `{manifest['input']}`",
        f"- Format: `{manifest['format']}`",
        f"- Decode slugs: `{manifest['decode_slugs']}`",
        f"- Group by: `{manifest['group_by']}`", "",
        "## Counts", "",
        f"- Total XML items: {manifest['counts']['items_total']}",
        f"- Attachments mapped: {manifest['counts']['attachments_total']}",
        f"- Exported: {manifest['counts']['exported']}",
        f"- Posts exported: {manifest['counts']['posts_exported']}",
        f"- Pages exported: {manifest['counts']['pages_exported']}",
        f"- Skipped: {manifest['counts']['skipped']}", "",
        "## Validation", "",
        f"- Status: {'PASS' if v['ok'] else 'FAIL'}",
        f"- Files checked: {v['checked']}",
        f"- Missing files: {len(v['missing_files'])}",
        f"- Content hash mismatches: {len(v['hash_mismatches'])}",
    ]
    if v["missing_files"]:
        report += ["", "### Missing files", ""]
        report += [f"- `{m}`" for m in v["missing_files"]]
    if v["hash_mismatches"]:
        report += ["", "### Hash mismatches", ""]
        for m in v["hash_mismatches"]:
            report.append(f"- `{m['output']}` expected `{m['expected_content_sha256']}` got `{m['actual_content_sha256']}`")
    report += [
        "",
        "## Integrity", "",
        "- `manifest.json` has per-item `content_sha256` and `content_bytes`.",
        "- Original HTML is preserved verbatim in Markdown body / .html sidecar.",
        "- Post-export validation re-reads output files and compares body hashes against manifest.",
        "",
        "## Encoding note",
        "",
        "- WordPress WXR often stores non-ASCII `wp:post_name` / category nicenames as percent-encoded UTF-8 (`%xx`).",
        "- This script decodes them by default (`--decode-slugs`); use `--no-decode-slugs` to keep raw values.",
    ]
    (out / "report.md").write_text("\n".join(report) + "\n", encoding="utf-8")

    print(f"Exported {len(exported)} items to {out}")
    print(f"  posts: {manifest['counts']['posts_exported']}")
    print(f"  pages: {manifest['counts']['pages_exported']}")
    print(f"  skipped: {len(skipped)}")
    print(f"Validation: {'PASS' if v['ok'] else 'FAIL'} ({v['checked']} checked, {len(v['missing_files'])} missing, {len(v['hash_mismatches'])} mismatches)")
    print(f"Manifest: {out / 'manifest.json'}")


if __name__ == "__main__":
    main()
