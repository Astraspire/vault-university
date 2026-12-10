# Vault Linking — Personalization Reference

> **This file is specific to this vault and is NOT part of the generic skill.** It holds the
> concrete, vault-specific details the generic SKILL.md deliberately omits: the real vault path, the
> timezone, and the actual areas/files that exist here. The generic SKILL.md stays portable to any
> vault; read this file for the vault-specific facts.

## The Real Vault

- `VAULT_ROOT` (absolute path): `<VAULT_ROOT>`
- Timezone (`VAULT_TZ`): `America/New_York` — set during setup.

## Exact Folder Layout (this vault)

```
<VAULT_ROOT>/
├── 00-Index.md
├── _templates/
├── courses/
│   ├── CS360/           # Software Engineering — module-1 … module-8
│   ├── MAT225/          # Calculus — module-2,3,4,6,7 (1 & 5 empty)
│   └── MAT350/          # Linear Algebra — module-1 … module-7
│       └── module-N/{lessons,notes/problems,assignments,other,references}
├── concepts/            # flat concept files (e.g. Git-Version-Control.md, Software-Testing.md)
├── spectra-concepts/    # subfolder concept sets: android-dev-tooling-compatibility,
│                        # audio-concepts, horizon-worlds-api/00-index.md, …
├── profiles/
│   ├── related-people/  # one file per person (<person-1>.md, <person-2>.md, …) — NO front matter
│   └── user/            # <USER-PROFILE>.md.md (+ comfort-levels/00-Comfort-Index.md)
└── xlog/2026/{09,10,11}/…
```

## How the Scripts Treat Each Area Here

The generic scripts (`link_notes.py`, `extract_meta.py` in the skill's `scripts/` folder) discover
this layout at run time — nothing above is hard-coded in the scripts. Tag scheme applied per area:

- `courses/{CODE}/module-N/*` → `[<code>, <code>/module-N, <code>/<type>]` (type = lesson, problem,
  assignment, notes, other, index).
- `concepts/*.md` (flat) → `[concept]`.
- `spectra-concepts/<subfolder>/*` → `[concept, <subfolder>]` (e.g. `horizon-worlds-api/00-index.md`
  gets `[concept, horizon-worlds-api]`).
- `xlog/YYYY/MM/YYYY-MM-DD.md` → `[xlog]` plus a `date:` front-matter line.
- `profiles/related-people/*.md` → `[person, related-people]`. These files currently have **no
  front matter at all** — the script adds a minimal `type: person` + `tags:` block.
- `profiles/user/comfort-levels/00-Comfort-Index.md` → keeps its existing
  `[comfort, comfort-registry, user-variables]`.
- `profiles/user/<USER-PROFILE>.md.md` → `[profile, user]`. This file currently has
  **no front matter at all** — the script adds a minimal `type: profile` + `tags:` block.
- `00-Index.md` (and other root notes) → `[note]`.

Dangling bare-title links (`[[Title]]` with no path) are resolved vault-wide to the one real file
that matches, which is what wires concepts → people → courses into one graph.

## Comfort Index

`VAULT_ROOT/profiles/user/comfort-levels/00-Comfort-Index.md` — master registry, topic → tier →
lessons. Tiers: `planned` → `low` → `medium` → `high` → `expert`. The linking skill does NOT edit
this; teaching does.

## xLog Path

`<VAULT_ROOT>/xlog/YYYY/MM/YYYY-MM-DD.md` — timestamp zone
`America/New_York`.
