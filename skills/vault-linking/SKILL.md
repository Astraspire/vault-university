---
name: vault-linking
description: "Use when the user wants to cross-link, tag, or wire up notes inside the vault — connecting lessons to their module overview, problems to the lesson they test, concept notes to real files, people to the courses they touched, and orphaned files to a proper tags line. Use when notes feel disconnected, when a wikilink is dangling or bare-title, when a file has no tags, or when the user asks to link, relink, or connect vault files. Generic: any course, any module, any vault. Tags and links EVERY file — courses, concepts, xlog logs, related people, and profiles — so nothing is left orphaned."
metadata:
  author: Danny Fetter
  version: "4.0.0"
---

# Vault Linking Skill

## Purpose

Turn a vault of plain Markdown notes into one coherent graph. This skill **tags and links every
file** in the vault — courses, concepts, xlog logs, related people, and profiles — so that no note
is orphaned and every [[wikilink]] resolves. Obsidian's Graph View reads the [[wikilinks]]
inside the notes; nothing links them by default. This skill wires them all together.

The vault is a "second brain": courses track learning, the Comfort Index tracks what the learner
knows, xlog tracks the timeline, people/profiles track the learner's life. Linking them means the
graph is also a map of how the learner understands things — which lets the agent explain new
concepts by bridging from what they already know.

This is **generic**: any course, any module, any vault, any learner. No course code, module
number, topic, or person name is hard-coded here — the scripts learn the vault's current state at
run time.

## WHEN IT RUNS — the wiring step

vault-linking is the vault's wiring step. It runs **after** `vault-course-builder` finishes a course
and **after** `vault-professor` creates/concepts a lesson, so nothing is orphaned. In short:

- **After the builder** — every time a course is built, run vault-linking to connect the course
  index to the Comfort Index, link lessons/problems to their module, and resolve dangling links.
  (The course-builder skill calls this in Step 11.)
- **After the professor** — every time a teaching session produces new or changed notes (concept
  files, updated Comfort Index, lessons), run vault-linking to wire them up. (The professor skill
  calls this in its Linking section.)
- **On demand** — when the user feels notes are disconnected, or before a fresh start, run it to
  re-wire the whole graph.

vault-linking does NOT edit the Comfort Index (that belongs to the teaching skill) and does NOT
build or teach (that belongs to the builder/professor). Its job is purely to make sure every note
is tagged, linked, and resolvable.

## THE LINKING STANDARD — read every time, no exceptions

These rules are the ONLY correct way to link a vault. If you are not following each line exactly,
you are linking wrong.

### 1. VAULT ROOT — find it before touching anything

The vault root is the folder you open in Obsidian and the root of the git repo holding `xlog/` and
`courses/`. It is set during setup and recorded in `VAULT_ROOT/_templates/VAULT-CONFIG.md` as
`VAULT_ROOT: <absolute path>`.

- Read `VAULT_ROOT/_templates/VAULT-CONFIG.md` to get the real path. Do NOT guess it.
- If the config file does not exist, ask the user where their vault lives. Do not proceed without
  it.

### 2. VAULT LAYOUT — what you are linking

```
VAULT_ROOT/
├── courses/
│   └── {COURSE-CODE}/
│       └── module-{N}/
│           ├── lessons/
│           ├── notes/
│           ├── problems/
│           ├── assignments/
│           └── other/
├── concepts/                # cross-cutting concept notes (flat or subfoldered)
├── xlog/YYYY/MM/YYYY-MM-DD.md
├── profiles/related-people/*.md
├── profiles/user/*.md
├── profiles/user/comfort-levels/00-Comfort-Index.md
├── 00-Index.md              # and any other root note
└── _templates/
```

Every markdown file here — including xlog logs, person files, and your user profile, which may have
**no front matter at all** — gets tagged and linked. A file with no front matter was simply ignored
before; that is fixed.

### 3. LINKING SCRIPT — `link_notes.py` is the primary tool and works

> **The linking script works (verified 2026-12-08; strip-first contract v4.0.0, 2026-12-09).**
> `scripts/link_notes.py` runs a **two-phase strip-then-rebuild on every invocation** (Danny's binding
> contract — supersedes all earlier preserve/never-destroy language). **Phase 1 strips:** every
> `[[wikilink]]` in every in-scope note is collapsed to its display text (`[[path|label]]` → `label`,
> `[[path]]` → basename) and the entire `tags:` front-matter line is wiped — no exceptions, nothing
> preserved. **Phase 2 rebuilds:** tags come only from the corpus-wide vocabulary, and computed
> co-tag cross-links plus structural links (module overview, matching problem) are appended at the
> **bottom** of each note; emitted links use stem form (no `.md`). One invocation runs to a
> **fixed point** (process → co-links → write, up to 8 passes) until a pass changes nothing, so the
> result is byte-idempotent — any further run writes 0 files. Hand-written links and tags are
> intentionally not preserved: they are re-derived from corpus content every run.
> Usage:
>
> ```
> python3 link_notes.py [VAULT_ROOT] [--dry-run] [--include X] [--exclude Y] [--intensity low|medium|high]
> ```
>
> Exactly three intensity levels: `low` (3 co-links/min strength 2), `medium` (6, default),
> `high` (20/min strength 1). Comfort-Index files (`kind: comfort`) are never touched. Writes are
> atomic (temp file + rename) with per-file error containment: a failing file is reported, others
> still succeed, and the run exits 1. `--dry-run` writes nothing and ends with
> `[DRY-RUN] Done. No files were written.`; exit codes are 0 (clean), 1 (write errors),
> 2 (usage/root error). Manual linking (sections 4–5) remains the fallback if a run is ever
> interrupted mid-vault.

Manual linking encodes the same conventions the scripts would have applied. You are the source of
truth for what links exist and where they go. When linking a note:

- Tag it per section 5 (course files get course code, module, type; non-course files get
  area-appropriate tags). Files with no front matter at all get a minimal front-matter block with a
  `type:` and `tags:` line.
- Link course lessons to their module overview (discover the paths dynamically — no hard-coded
  paths).
- Link sibling lessons to their matching problem where the teaches-first convention applies.
- Resolve any dangling bare-title links ([[Bare Title]] pointing to exactly one real file) to a
  path form [[path/to/note]].

Links are written relative to the vault root so Obsidian resolves them. Verify by re-reading the
changed files after editing (there is no dry-run report to compare against).

### 4. WIKILINK FORMAT — exact

Obsidian wikilinks use three forms:

- `[[path/to/note]]` — link by path.
- `[[path/to/note|Label]]` — link with a custom label.
- `[[Note Title]]` — link by title; Obsidian auto-resolves it if one file matches.

Links are written relative to the vault root so Obsidian resolves them.

### 5. TAGS — every file carries tags

- course files: course code, module (`module-N` or `COURSE_CODE/module-N`), and type
  (`lesson`, `problem`, `assignment`, `notes`, `other`, `index`).
- non-course files: the area-appropriate tags above.

Do not invent tags. Use exactly the scheme the scripts produce. No file is left without tags.

### 6. COMFORT INDEX — the spine, not a link target to fabricate

`VAULT_ROOT/profiles/user/comfort-levels/00-Comfort-Index.md` is the real-time map of everything
the learner knows and how comfortably — tiers run
`planned` → `low` → `medium` → `high` → `expert`. The linking skill does NOT edit the Comfort Index;
that belongs to the teaching skill. The Comfort Index is why the graph matters: linked notes are the
things being tracked. Do not confuse "linking notes" with "updating comfort tiers."

## LINKING WORKFLOW (step-by-step)

1. Read `VAULT_ROOT/_templates/VAULT-CONFIG.md` → get the real `VAULT_ROOT` path.
2. Read `references/vault-linking-personalization.md` for the concrete, vault-specific layout and
   tag scheme.
3. For each new or changed note: add its `tags:` line per section 5, then append a **Related Notes**
   block with `[[courses/...|Label]]` wikilinks (relative to vault root) connecting it to its module
   overview, sibling notes, the course index, and any related people/concepts.
4. Verify: open each changed file and confirm the tags line and all [[wikilinks]] are present and
   correct (resolve to real files — no dangling bare-title links left behind).
5. Log the session to the vault xLog (see the vault-xlog skill).

## VERIFYING THE LINKING (do not skip)

- Re-read the changed files (open them) — confirm tags and [[wikilinks]] are present and correct.
- Confirm every [[wikilink]] resolves to a real file (no dangling bare-title links).
- Confirm NO file was left without tags (spot-check an xlog log and a person file).
- If you cannot verify, say "I don't know" — do not claim linking succeeded without evidence.

## NOTES

- Always use the vault xLog path pattern: `VAULT_ROOT/xlog/YYYY/MM/YYYY-MM-DD.md`.
- The vault uses normal file tools for everything — there is no separate retired toolkit.
- Linking is done by `scripts/link_notes.py` — three intensity levels, fixed-point single-invocation
  convergence, byte-idempotent (see section 3). Manual linking is the fallback.
  Nothing lives in the vault except notes; the vault must not contain scripts, `.json` dumps, or
  other non-note artifacts.
- Personalization (the exact vault layout, area tag scheme, and the vault's real path) lives in the
  skill's own reference file, not in this generic SKILL.md. Read
  `references/vault-linking-personalization.md` for the concrete, vault-specific details.
