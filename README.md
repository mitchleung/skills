# Skills

A personal collection of agent skills - small, reusable instruction packs for coding agents.

Each skill is a folder containing a `SKILL.md` (the agent-facing instructions) plus optional `scripts/`, `references/`, `templates/`, or `assets/`. They’re designed to be practical, easy to inspect, and easy to adapt.

## Install

### Using skills.sh / `npx skills`

```bash
npx skills add mitchleung/skills
```

You can also target a specific agent:

```bash
npx skills add mitchleung/skills -a <agent>
```

### Manual install

Clone the repo and copy the skill folder you want into your agent’s skills directory.

```bash
git clone https://github.com/mitchleung/skills.git
```

Examples:

- **Claude Code / Codex / agent skills dir**: copy a skill folder into your configured skills directory (for example `~/.agents/skills/<skill-name>/` or a project `.claude/skills/<skill-name>/`).
- **Project-local**: vendor the skill into your repo so the team can version it.

After installing, invoke the skill by name in your agent (for example, ask it to use `wordpress-to-astro-migration` when migrating a WordPress export to Astro).

## Skills

| Skill | Description |
|---|---|
| [`wordpress-to-astro-migration`](./wordpress-to-astro-migration/) | Migrate a WordPress site to Astro from a WXR export. Guides data prep, adapter/deploy target (static/Vercel/Netlify/other), content model, URL/slug handling, protected content, and server-side features. Includes a stdlib Python WXR extractor script. |

## Skill structure

A typical skill looks like:

```text
skill-name/
├── SKILL.md          # Required: frontmatter + instructions
├── scripts/          # Optional: executable helpers
├── references/       # Optional: docs loaded on demand
├── templates/        # Optional: output/file templates
└── assets/           # Optional: static files
```

## Adding a skill

1. Create a new folder named with a lowercase hyphenated skill id.
2. Add a `SKILL.md` with frontmatter:

   ```md
   ---
   name: my-skill
   description: What it does and when an agent should use it.
   ---
   ```

3. Keep `SKILL.md` lean; put bulky detail in `references/` and deterministic logic in `scripts/`.
4. Verify any scripts run, and sanity-check for secrets/personal data before committing.

## Notes

- Skills here are opinionated and evolve over time. Read before using, and adapt to your workflow.
- Before publishing updates, check for secrets, tokens, private URLs, and real migration exports/content.

## License

[MIT](./LICENSE)
