# Vault University

A skill package that turns an Open WebUI agent into a **private university** for you: it builds course material into an [Obsidian](#what-is-obsidian) vault, teaches you from it, tracks exactly what you know (and how well), and keeps a complete, linked record of every session.

**Vault University is the Open WebUI-native skill set, and Open WebUI is the only install path.** The skills are written generically — any subject, any learner, any vault (model-agnostic: local or cloud models run through Open WebUI) — but they install and run inside Open WebUI only, together with the **Log Session** Action button in `open-webui-actions/`. The button is a first-class part of the install, not an optional extra: it is how logging happens, and an install with the skills but no button is an incomplete system. Installing means installing the skills **and** the button, into Open WebUI.

There are no hard-coded paths, no course codes, and no personal data baked in: you set it up once against your own vault, and your agent runs it from then on.

* * *

## Why a vault?

A **vault** is just a folder of plain Markdown files that you fully own — no cloud lock-in, no proprietary format, works offline. That is the whole trick: because everything is text in a folder, your agent can read it, write to it, link it, and keep a clean history of it via git.

The payoff is a **second brain**. Courses track what you're learning, the **Comfort Index** tracks what you actually know, the xLog tracks the timeline, and profiles track your life — people, preferences, projects. Because it all links together, your agent can explain a new concept by bridging from something you already understand. The graph isn't decoration; it's a map of how you think.

### What is Obsidian?

[Obsidian](https://obsidian.md) is a free note-taking app that opens a folder of Markdown files as a vault. You don't need to use it daily — it's the viewer and editor the vault lives in, and its **Graph View** lets you see every concept, lesson, person, and session connected.

*   Desktop (Windows, macOS, Linux): [https://obsidian.md/download](https://obsidian.md/download)
    
*   Mobile (iOS, Android): App Store / Google Play, search "Obsidian"
    

Setup: install Obsidian, click **Create a new vault**, and that folder becomes `VAULT_ROOT` — the root everything else hangs off of.

* * *

## What's in the box

Four skills, in `skills/`. They form one pipeline — each calls the next, and they all log to `vault-xlog`:

| Skill | Version | What it does |
| --- | --- | --- |
| **vault-course-builder** | 2.0.0 | Builds lessons, problems, assignments, and module indexes from a subjects/themes outline — plus a time frame — into the vault's course structure, and seeds the Comfort Index. The model sources the actual teaching material itself and adapts to the learner from the vault profile. Every lesson must meet a hard **DEPTH STANDARD**: lessons replace the course, not scaffold it — see [Importing a course](#user-workflow--import-teach-traverse). |
| **vault-professor** | 3.1.0 | Teaches any course to any learner. Reads the Comfort Index first so it bridges from what you already hold, owns the lesson end to end — resuming where you left off and teaching the next untaught beat, never asking what to learn next — judges readiness off demonstrated understanding, and updates your comfort tiers as you grow. |
| **vault-linking** | 4.0.1 | Tags and links **every** file in the vault — courses, concepts, logs, people, profiles — so nothing is orphaned. The wiring step; see [How linking works](#how-linking-works). |
| **vault-xlog** | 2.6.0 | Logs each day's session to `xlog/YYYY/MM/YYYY-MM-DD.md`, so the trail of what was taught — and where you stand — survives across sessions and restarts. Ships with the Log Session Open WebUI Action button as its one-press front end. |

Supporting references ship alongside the skills that use them: teaching methods, comfort assessment, and vault integration with `vault-professor`; vault design, front-matter, and lesson/problem/assignment templates with `vault-course-builder`. `vault-linking` ships its wiring scripts (`scripts/`).

This repo ships the Open WebUI Action button that logging runs through — see [The Log Session button](#the-log-session-button-open-webui).

* * *

## The Log Session button (Open WebUI)

In [Open WebUI](https://openwebui.com), this repo ships a ready-made **Action button** in `open-webui-actions/` (`xlog_entry_button.py`) that writes the day's xLog entry with one press — logging stays in your hands, and the agent logs only when you press it.

Here's the flow: press the button → the model summarizes the current chat into a concise session entry → the draft is parked as JSON in a sibling `.xlog-pending/` directory beside the vault repo (never inside the vault) → the Approve/Revise dialog lets you review and edit it → Submit appends it to the day-file, Cancel discards it and erases the park. Close the app or switch chats mid-edit and the parked draft survives: the next press re-opens it instead of regenerating. The park is erased only on a successful append or Cancel; a failed write keeps it for a retry. Each entry lands in the day-file (`xlog/YYYY/MM/YYYY-MM-DD.md`) as `### Session N` with a timestamped header, numbered automatically after the last session of the day. Writes go through the **Open Terminal API**, so the file lands in the terminal's filesystem even when Open WebUI itself runs in a container — and a reminder message can nudge you to commit and push the vault afterwards.

### Install

1.  In Open WebUI, open **Admin Panel → Tools** (Functions), create a new **Action**, and paste in `open-webui-actions/xlog_entry_button.py`.
    
2.  Save — the file needs the `httpx` requirement only.
    
3.  Open the Action's **Valves** and set the paths and credentials below.
    

### Valves

| Valve | What it does |
| --- | --- |
| `model` | Model used to write the summary — empty means the current chat's model. |
| `zone` | IANA timezone for session timestamps (default `America/New_York`). |
| `vault_path` | Absolute path to the vault repo root in the Open Terminal filesystem. |
| `terminal_url` | Base URL of the Open Terminal API as reachable from the Open WebUI container. Host-only default (`http://open-terminal`, no default port): set the full URL including your port. `http://` is accepted only for loopback and internal Docker-network hosts; a non-local host must use `https://`. |
| `terminal_api_key` | Bearer token (`OPEN_TERMINAL_API_KEY`) for the Open Terminal API. Password-masked in Valves — masking hides the value in the UI only, not encryption at rest. |
| `skip_confirmation` | Write the summary directly, skipping the Approve/Revise prompt. |
| `remind_after_log` | After writing, post a reminder into the chat to commit and push the vault repo. |

### Requirements

*   Open WebUI with the Action system enabled.
    
*   [Open Terminal](https://docs.openwebui.com/) running and reachable at `terminal_url`, with its API key — the button reads the day-file and writes the new entry through its `/files/read` and `/files/write` endpoints.
    

The button is the install, not an extra: the `vault-xlog` skill implements the same logging protocol on the agent side, but the button is how sessions get logged in Open WebUI — the manual path exists only as the protocol the button enforces, not as a second install path.

* * *

## Install

All four skills install with the standard agent-skills installer (Vercel Labs `skills` CLI, run via `npx`):

```bash
npx skills add Astraspire/vault-university -y
```

That fetches the repo, discovers every `SKILL.md` under `skills/`, and installs all four skills into your agent's skills directory. It symlinks by default, so updates flow through automatically.

**Scope & agent options**

| Command | What it does |
| --- | --- |
| `npx skills add Astraspire/vault-university -g` | Install globally (across all projects). |
| `npx skills add Astraspire/vault-university -a claude-code` | Target one agent (`claude-code`, `cursor`, `codeex`, …). Omit `-a` to install to all detected agents. |
| `npx skills add Astraspire/vault-university --copy` | Copy files instead of symlinking. |
| `npx skills add Astraspire/vault-university --skill vault-xlog` | Install only selected skills. |
| `npx skills add Astraspire/vault-university --all` | Install every skill to every agent (`--skill '*' --agent '*' -y`). |

> **Tip — preview first.** See what a repo contains before installing: `npx skills add Astraspire/vault-university -l`

### Prerequisites

1.  **An Obsidian vault** — any folder you open in Obsidian. This is where `VAULT_ROOT` lives.
    
2.  **A git repository** — make the vault a git repo so every session is versioned and backed up (`git init` if it isn't yet).
    
3.  **Open WebUI** — the only install path. The skills and the Log Session button are Open WebUI components; local or cloud models run through it.
    

After installing, have your agent read `SETUP.md` and follow it to scaffold the vault skeleton — and finish it with Step 7, which installs the Log Session button so the agent can log with one press from the first session.

* * *

## The vault layout

Once set up, the vault looks like this (only the root folder name is yours to choose):

```
VAULT_ROOT/
├── xlog/YYYY/MM/YYYY-MM-DD.md        # daily session log
├── courses/{CODE}/module-{N}/
│   ├── lessons/
│   ├── notes/
│   ├── problems/
│   ├── assignments/
│   └── other/
├── concepts/                          # cross-cutting concept notes
├── profiles/user/comfort-levels/00-Comfort-Index.md
├── profiles/related-people/
├── _templates/
└── 00-Index.md                        # landing note tying the vault together
```

*   **xLog** — the conversational timeline. One file per day, organized by year/month.
    
*   **Courses** — indexed + tagged course content, cross-linked and comfort-tagged.
    
*   **Comfort Index** — a real-time map of everything you know and how well, across every topic. New topics start at `planned`; tiers move up as you study them. This file is the spine of the whole system — the builder seeds it, the professor updates it, and vault-linking never touches it.
    
*   **Concepts** — material uncovered while teaching, logged on the fly.
    
*   **Profiles** — your profile and the people in your life.
    

* * *

## How linking works

`vault-linking` is the wiring step, and its script (`scripts/link_notes.py`) follows one strict contract so results never drift between runs:

*   **Strip-first rebuild.** Every run strips all `[[wikilinks]]` and the `tags:` front-matter line from every note, then rebuilds them from scratch — tags come only from the vault-wide vocabulary, and links are re-derived from actual content. What you wrote by hand is re-computed, not frozen; that's what makes the graph trustworthy.
    
*   **Fixed point.** One invocation iterates until a pass changes nothing, so a single run reaches the same state as repeated runs. A second run writes zero files (byte-idempotent).
    
*   **Three intensities.** Co-link density is a flag: `low` (3 co-links/note), `medium` (6, default), `high` (20). Your pick controls how densely the graph weaves.
    
*   **Atomic and safe.** Writes use temp-file + rename; a failing file is reported while the rest of the vault still succeeds. `--dry-run` previews without writing.
    

```bash
python3 link_notes.py [VAULT_ROOT] [--dry-run] [--intensity low|medium|high]
```

The Comfort Index is never touched by linking — that file belongs to teaching, not wiring.

* * *

## User workflow — import, teach, traverse

**1\. Import course material.** Tell your agent what to build, in one line: **"Build a course on \[topic\] over \[time frame\]."** That's the whole ask. The agent already knows who you are — it reads your profile and the Comfort Index from the vault — so it adapts the course to your level and bridges from what you already know without being told.

What counts as source material:

*   **A subjects/themes document works best.** A Markdown file listing the subtopics and themes you want covered is the ideal input. The model builds the course _from the subjects, not from supplied content_ — it finds and sources the actual teaching material itself.
    
*   **Extra content helps, when you have the rights to it.** Your own notes, slides you wrote, or materials you're licensed to share can be included alongside the subjects list — but don't feed in copyrighted textbooks or course material you don't own. The subjects-driven design exists precisely so the course is built fresh rather than copied from someone else's book.
    

The builder turns whatever you give it into lessons, problems, assignments, and module indexes in `courses/{CODE}/module-N/`, and seeds the Comfort Index.

**2\. Teach / study.** Have **vault-professor** teach you. It reads the Comfort Index first — it already knows what you hold comfortably and bridges new ideas from there — and updates your tiers as you grow. Ask questions, ask it to go deeper, ask it to re-check your understanding.

**3\. Keep it wired. vault-linking** runs after every build and every teaching session, so no lesson, concept, person, or session is orphaned. If notes ever feel disconnected, run it to re-wire the graph.

**4\. Log the session. vault-xlog** records every session to the daily file, so progress persists across sessions and restarts — a new agent instance picks up exactly where the last one left off.

**Traverse your vault.** Open `VAULT_ROOT` in Obsidian and use **Graph View** to explore how everything connects. The Comfort Index is your dashboard — open it to see your current understanding at a glance. And because everything is linked, asking "how does this relate to what I already know?" surfaces the real connections in the graph. That's the second-brain payoff.

* * *

## How the pieces fit together

1.  **vault-course-builder** builds course content from source material into `courses/`.
    
2.  **vault-linking** wires the new course into the entire vault — tags it, links the course index to the Comfort Index, resolves dangling links, connects related concepts and people.
    
3.  **vault-professor** teaches that content, reading the Comfort Index to know what you already hold, and updates your comfort tiers as understanding grows.
    
4.  **vault-xlog** records every session so the trail — and where you stand right now — persists.
    

The Comfort Index is the spine: the builder seeds it, the professor updates it, the xLog records the journey, and vault-linking keeps the whole graph connected so it all stays reachable.

* * *

## Personalization (kept out of the public package)

Everything in this repo is generic by design: skills, scripts, and the button use `VAULT_ROOT` placeholders and refer only to a generic user ("the user", "they"). No names, personal paths, or per-person data belong in tracked files.

Personalization lives **only** in a local, git-ignored file under the skill's own `references/` directory — for example `skills/vault-linking/references/vault-linking-personalization.md` (the `.gitignore` excludes every `*personalization*.md` file, so a personal file can never be committed by accident). To personalize an install, create such a file in your local copy, name the facts the agent should assume for you (preferred names, paths, routines), and the agent reads it alongside the skill. The public package stays generic for everyone; the personal file stays yours.

## Where the paths go

This package uses `VAULT_ROOT/` as a placeholder for wherever your vault lives. It is the folder you open in Obsidian and the root of the git repo holding your `xlog/` and `courses/`. The real path is recorded once during setup in `VAULT_ROOT/_templates/VAULT-CONFIG.md` — the skills read it from there and never guess.

* * *

## Design principles

*   **You own everything.** Plain Markdown, local folder, your git repo. No cloud, no lock-in.
    
*   **Generic by construction.** Any course, any learner, any vault — nothing personal or course-specific is hard-coded; scripts discover the vault's state at run time.
    
*   **Honest state tracking.** The Comfort Index reflects what you actually demonstrate, not what was covered. "Taught" and "understood" are different tiers, and the vault knows the difference.
    
*   **Idempotent wiring.** Links and tags are re-derived from content every run, so the graph can never rot between sessions.
    

* * *

## About

Vault University is built and run daily by Danny Fetter on Open WebUI — courses built with these skills, taught by the professor skill, logged with the button. The same pipeline this repo ships is the one running real coursework right now. It is published as a portfolio piece and a working package: install it and run your own coursework through the identical system.

* * *

## License

Open source — see the repository for details.
