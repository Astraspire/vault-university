# Vault-Linking Skill — Diagnosis & Repair Master Plan

> **For the agent that picks this up:** This is NOT a spec to code blind. Read `01-tdd-plan.md`,
> `02-systematic-debugging.md`, and `05-git-worktrees.md` first, then execute. This document is the
> map; the others are the tools.

**Goal:** Diagnose and repair the `vault-linking` skill + `link_notes.py` script in THIS repo so it
satisfies the feature set below, is idempotent *by design* (clean-slate recompute), passes a TDD
test suite, and stays fully generic (no PII / no course codes baked in).

**Repo (the TARGET — fix this one):** `.../Repos/vault-university/`
**Live vault (TEST ONLY, never shipped):** `.../SPECTRA-FOLDER/continuity-mds/vault/`
**Skill under repair:** `skills/vault-linking/SKILL.md` + `skills/vault-linking/scripts/link_notes.py`
**Meta indexer (out of scope unless it breaks the fix):** `skills/vault-linking/scripts/extract_meta.py`
**Tests:** `tests/` (treat as outdated — use as a starting point, not gospel)
**Branch:** `feat/link-options` (HEAD `533f93a`). `main` = `0258c71`.

---

## 0. THE CORE BUG (what "missing functionality" actually means)

The current `link_notes.py` is **incremental / append-only idempotent**: it guards every write with
`has_link_path()` and merges new tags into existing ones. In practice this produces two failure
modes the feature set explicitly forbids:

1. **Duplicate-link explosion.** The co-tagging wiring loop (wire every file to every other file
   that shares a content tag) historically ran twice per apply. On the real vault one apply went
   from ~316 `[[` lines to ~66,741. The `has_link_path` guard *should* stop re-adds, but the guard
   only checks the file's *current in-memory text* during a single pass — a second full **apply**
   (a fresh process invocation) re-derives the same target set and re-appends unless the guard
   matches the exact emitted format. That fragility is exactly why the current approach is wrong.
2. **Tag drift / leftover tags.** Because it merges into existing tags rather than recomputing, any
   manual edit to a file's tags (a human moving a topic, editing a Comfort Index tier, deleting a
   concept) leaves stale tags behind. The network never "heals" to the true current state.

**The required fix is a model change, not a patch:**

> **The script must CLEAN ALL TAGS OUT before it runs, then recompute everything from scratch.**
> (Danny's design constraint — stated explicitly, non-negotiable.)

This makes idempotency *structural*: run it once or a hundred times, the output is identical,
because there is no "merge into existing" step — there is only "wipe and recompute from the vault's
current content + folder layout." No `has_link_path` guard game, no drift, no duplicate explosion.

---

## 1. REQUIRED FEATURE SET (the contract the repair must satisfy)

All of these must hold. If a change breaks one, it is not done.

1. **Cross-link + tag ALL relevant files** throughout the repo by **semantic AND lexical** keyword
   matching. Lightly connected network = wrong. Go deep: every file should connect to as many
   relevant files as it genuinely shares concepts/topics with.
2. **Module tags MUST include the raw course code.** Tag a module note as
   `<course-code_module-N>` (e.g. `cs360_module-1`) — **never just `module-1`**. Raw course-code
   tags alone are fine. (The current script emits bare `module-N` — that is a defect.)
3. **Link only relevant links in content.** Tag by the concepts/topics actually discussed in the
   content **AND** by file location. No filler links.
4. **Intensity selections.** Provide a way to choose the *degree* of linkage — e.g. a low
   intensity that only wires the tightest concept matches, up to a high intensity that maximizes
   cross-linking. The user must be able to vary how densely the graph is wired.
5. **Respect the Comfort Index.** `profiles/user/comfort-levels/00-Comfort-Index.md` stays the
   comfort tracker. The script must NOT edit its tiers or its manual links, and must NOT content-
   tag or co-link it away from its own purpose. It is the spine; it is not dragged into the
   generic co-tagging web.
6. **File/folder selection + exclusion filters.** Default = **all** files in the entire vault.
   Allow the user to scope to specific folders/files and to exclude paths. Defaults must NOT
   exclude anything.
7. **No default exclusions.** `xlog/`, `concepts/` (here named `spectra-concepts/` in the live
   vault), `profiles/`, everything — all are linked/tagged by default. Exclusion is opt-in only.
8. **Don't cross-link stop-words / trivial tokens.** Words like `the`, `a`, `and`, `is`, file-type
   noise, etc. must never become tags or drive links. This is the counterweight to requirement #1
   (maximize real connections without flooding the graph with garbage).
9. **Fully generic.** Any AI, any person, any course, any school, any file. No PII, no real course
   codes, no person names, no school names baked into the skill or script. The live vault is for
   testing only; the shipped artifact must be scrubbed.

---

## 2. DESIGN OF THE REPAIR (clean-slate recompute model)

Do **not** copy the current incremental approach. Build to this model:

### 2.1 Two-phase, idempotent-by-construction
- **Phase A — Clean.** For every in-scope file, strip any existing `tags:` line and any
  co-tagging `[[...]]` link block that the script itself manages (the block it inserts right after
  front matter). Leave the user's own content, their manual links they wrote by hand, and the
  Comfort Index untouched. The goal: after cleaning, each file is back to a "pristine" state where
  the script is the *sole* author of tags + managed links.
- **Phase B — Recompute.** From the pristine file + folder layout, recompute tags (structural +
  content) and links, then write them once. Because it is pure recompute over the same input,
  `apply` is naturally idempotent: `f(f(x)) == f(x)`.

### 2.2 Tags
- **Structural (from path):** course files → `[<course-code>, <course-code_module-N>, <ftype>]`.
  The module tag ALWAYS embeds the raw course code. Nothing is hardcoded; both are read from
  folder names at runtime.
- **Content (from text):** build a vault-wide vocabulary of tags (from every file's existing
  `tags:`/`topics:` lines), then match each note against that vocabulary using lexical token
  overlap **and** a lightweight semantic layer (synonym/lemma expansion — see research doc). A tag
  applies when its words appear in the note's `topics:` + body, subject to a **min-match threshold**
  and **intensity** (see 2.3).
- **Stop-word filter:** a built-in stoplist (`the, a, an, and, or, of, to, is, are, in, on, ...`) plus
  file-type noise (`lesson, notes, problem, assignment, module, course, index, md`) is NEVER allowed
  to become a tag or drive a link. Configurable via a settings file.
- **Comfort Index:** excluded from content-tagging and co-linking entirely.

### 2.3 Intensity selections
Expose an intensity level (CLI flag + optional settings file), e.g.:
- `--intensity low` — only very strong matches (exact tag-word overlap ≥ 0.8, small link fan-out).
- `--intensity medium` (default) — balanced threshold + fan-out.
- `--intensity high` — aggressive matching (lower threshold, larger fan-out, maximize connections).
Each intensity maps to (a) a content-match threshold and (b) a max-link fan-out per file. Keep it
configurable, not magic.

### 2.4 Selection + exclusion
- `--include <glob>` — restrict linking to matching paths (default: `**/*.md` = whole vault).
- `--exclude <glob>` — skip matching paths (default: none; only structural skips like `_templates/`
  and dot-dirs).
- Defaults = everything, so requirement #6/#7 hold out of the box.

### 2.5 Links
- **Structural links:** lesson → module overview, lesson → matching problem, course file → course
  index. (Kept from the current behavior — these are deterministic and always relevant.)
- **Co-tagging links (the "many, many, many" web):** wire each file to the other files sharing its
  content tags, up to the intensity-determined fan-out. Comfort Index excluded. This is where
  xlog/concept/person files connect to courses and each other — by what they are *about*, not by
  folder.
- **Dangling bare-title resolution:** `[[Some Title]]` → `[[path|Title]]` when it resolves to one
  real file. (Kept; harmless and useful.)

---

## 3. DELIVERABLES (what "done" looks like in THIS repo)

1. `skills/vault-linking/scripts/link_notes.py` — rewritten to the clean-slate recompute model,
   satisfying features 1–9.
2. `skills/vault-linking/SKILL.md` — updated wiring standard + workflow to match the new behavior
   (intensity flags, selection/exclusion, module-tag-with-code rule, clean-slate idempotency).
3. `skills/vault-linking/scripts/extract_meta.py` — leave alone unless the rewrite needs it (out of
   scope; fix only if it breaks).
4. `tests/test_*.py` — a TDD suite (see `01-tdd-plan.md`) that RED-GREENs the repair, including:
   idempotency (apply N times → identical output), module-tag-embeds-code, no stop-word tags,
   Comfort Index untouched, exclusion/selection filters, and intensity differences.
5. A generic sample vault under `tests/` (or `tests/sample-vault/`) for tests to run against —
   **no PII, no real course codes** (use `COURSE123`, `Module-1`, etc.).
6. `SKILL.md` and script verified against the **live vault** (test copy) before finalizing.

---

## 4. HOW TO WORK IT (order matters)

1. **Git hygiene first** — read `05-git-worktrees.md`. Work in an isolated worktree on a fresh
   branch off `feat/link-options`. Do NOT commit directly to `feat/link-options`.
2. **Diagnose** — read `02-systematic-debugging.md`. Reproduce the duplication/drift on a **copy**
   of the live vault before proposing any fix. Confirm the current script's exact failure.
3. **TDD** — read `01-tdd-plan.md`. Write the RED tests first (idempotency, module-tag-code,
   stop-words, comfort-index-immutable, filters, intensity). Watch them fail on the current script.
4. **Research** — skim `03-web-search-research.md` (and `04-delegate-tasks-strategy.md`) for the
   semantic-matching + stop-word + graph-density questions. Don't over-research; the script is
   heuristic, not an ML pipeline.
5. **Implement** — TDD cycle: RED test → minimal code → GREEN → commit (early, often, descriptive).
6. **Verify** — run the suite, then run the fixed script against a **copy** of the live vault,
   confirm the Comfort Index is byte-identical, confirm no stop-word tags, confirm module tags read
   `<code_module-N>`.
7. **Scrub** — ensure the shipped skill/script contain zero PII / real course codes. The live vault
   is test-only.
8. **Report** — summarize what was broken, what changed, and how to import into the terminal skill
   later (import is done by Danny, not this agent).

---

## 5. GUARDRAILS (violating these = failure)

- **No code beyond the plan without confirming** — this is a repair with a hard contract; don't
  invent features.
- **Never run the script against the live vault in place.** Always copy first. The live vault is
  Danny's real second brain.
- **Comfort Index is sacred.** If any test or run shows it changing, stop and fix.
- **Generic only.** `COURSE123`, not `CS360`. `Person A`, not a real name.
- **Commit early, often, descriptively.** One logical change per commit.
- **Tests are outdated — trust the feature set in §1, not the old tests.** Use them as scaffolding.

---

## 6. OPEN QUESTIONS (ask Danny, don't guess)

- Intensity: should there be exactly 3 levels (low/medium/high) or a numeric scale (0–10)?
- "Semantic" matching: lightweight synonym/lemma expansion is fine, or is a real embedding model
  expected (heavier, needs a dependency)?
- Should the script also *create* concept notes for high-frequency untagged topics, or only tag/
  link existing files? (Reading the feature set: only tag/link existing files — confirm.)
