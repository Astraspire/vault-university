# SETUP.md — Vault University

Follow these steps once to scaffold the vault skeleton inside Open WebUI. After this, the vault is ready for
`vault-course-builder` (to build courses) and `vault-professor` (to teach them).

> **Goal:** produce a working `VAULT_ROOT` with the correct folder structure, templates, config,
> and a git repo — so your agent can start teaching and logging immediately.

## Step 0 — Decide VAULT_ROOT

Pick the folder that will be `VAULT_ROOT`:

- It should be the folder you open in Obsidian.
- It should be writable and, ideally, already a git repo (or one you will `git init`).

Replace every occurrence of `VAULT_ROOT` in the skills and this file with that path. Write it into
`VAULT_ROOT/_templates/VAULT-CONFIG.md` (Step 1) so the skills can read it back.

## Step 1 — Create the folder skeleton

Run this from inside `VAULT_ROOT`:

```bash
mkdir -p xlog
mkdir -p courses
mkdir -p profiles/user/comfort-levels
mkdir -p profiles/related-people
mkdir -p concepts
mkdir -p _templates
```

## Step 2 — Create the config file

Create `VAULT_ROOT/_templates/VAULT-CONFIG.md`:

```markdown
---
title: "Vault Config"
---

# Vault Config

- VAULT_ROOT: <the absolute path to your vault>
- VAULT_TZ: <IANA timezone, e.g. America/New_York — detected at setup>
```

Detect the timezone with:

```bash
date +%Z
```

and record the IANA name (e.g. `America/New_York`) in the config. If none is set, the
`vault-xlog` skill detects the system zone and records it here.

## Step 3 — Create the templates

Create `VAULT_ROOT/_templates/` files so new notes follow the same style:

- **Daily note** — mirrors the xLog front-matter:
  ```markdown
  ---
  title: "Month DD, YYYY"
  date: YYYY-MM-DD
  tags: [xlog, daily]
  ---

  # Month DD, YYYY

  ## Sessions

  ## Notes

  ## Pending Items
  1.
  ```

## Step 4 — Create the Comfort Index

Create `VAULT_ROOT/profiles/user/comfort-levels/00-Comfort-Index.md`:

```markdown
---
title: "Comfort Index"
tags: [comfort, index]
---

# Comfort Index

Real-time map of everything the learner knows and how comfortably — across the whole vault.

## Tiers

`planned` → `low` → `medium` → `high` → `expert`

## Topics

| Topic | Tier | Lessons |
| ----- | ---- | ------- |
|       |      |         |
```

## Step 5 — Initialize git (if needed)

```bash
cd VAULT_ROOT
git init
git add -A
git commit -m "Initial vault skeleton (Vault University)"
```

Optional — push to a remote:

```bash
git remote add origin <your-repo-url>
git push -u origin main
```

## Step 6 — Verify the skeleton

```bash
cd VAULT_ROOT
find . -type d -not -path '*/.git*' | sort
```

Expected top-level folders: `xlog`, `courses`, `profiles`, `concepts`, `_templates`.

## Step 7 — Install the Log Session button (Open WebUI)

The skills and the button are one install, and Open WebUI is the only install path.
Install the Action now so logging works from the first session:

1.  In Open WebUI, open **Admin Panel → Tools** (Functions), create a new **Action**, and
    paste in `open-webui-actions/xlog_entry_button.py` from this repo. Save.
2.  Open the Action's **Valves** and set:

    *   `vault_path` — the absolute path to `VAULT_ROOT` as the Open Terminal filesystem
        sees it.
    *   `terminal_url` — base URL of the Open Terminal API as reachable from the Open
        WebUI container. The default is the host name only, `http://open-terminal` (no
        default port): set the full URL including your port. `http://` is accepted only
        for loopback and internal Docker-network hosts; a non-local host must use
        `https://`.
    *   `terminal_api_key` — the Open Terminal API key (`OPEN_TERMINAL_API_KEY`).
        The field is password-masked in Valves. Masking hides the value in the UI
        only; stored valve values are not encrypted by default, so set this on the
        user's own install only.
    *   `zone` — the vault's `VAULT_TZ` from Step 2.
    *   `model` — leave empty to use the current chat's model.
3.  Press the button once in any chat. The draft is summarized, parked in a sibling
    `.xlog-pending/` directory beside the vault repo (outside the vault, never inside
    `vault/xlog/`), then shown in full in the chat. Confirming appends it exactly as
    shown; Cancel discards it; closing the app mid-review keeps the parked draft —
    the next press resumes it instead of regenerating.

## Done

The vault is now scaffolded, and (with Step 7) the Log Session button is installed. Your agent can:

- **Build courses** with `vault-course-builder` (from source material into `courses/`).
- **Teach** with `vault-professor` (driven off the Comfort Index).
- **Log** each session with `vault-xlog` (daily files in `xlog/`).
