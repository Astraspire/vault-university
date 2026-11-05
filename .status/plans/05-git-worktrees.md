# 05 — Git Worktrees Plan: Vault-Linking Repair

> Use this to keep the repo clean while repairing. Skill reference: `superpowers:using-git-worktrees`.
> **Goal:** isolate the repair work in a worktree on a fresh branch so the shared `feat/link-options`
> branch and `main` stay clean and the history is reviewable.

---

## CURRENT STATE (verified)

- **Branch:** `feat/link-options` @ `533f93a` (HEAD). `main` @ `0258c71`.
- **Working tree has UNCOMMITTED changes** (from the prior agent's diagnosis work):
  - `M skills/vault-linking/SKILL.md`
  - `M skills/vault-linking/scripts/link_notes.py`
  - `?? tests/test_idempotency.py`
- **`.status/` is gitignored** (the meta-plans live there; they are NOT part of the shipped skill).
- No worktrees exist yet.

---

## STEP 0 — Decide: worktree or in-place?

The prior agent already did diagnosis work **in place** on `feat/link-options` (the M/?? files
above). Two clean options:

**Option A — Commit the in-place work first, then work in a worktree on a new branch (recommended):**
This preserves the diagnosis as a clean commit and gives a fresh branch for the repair.

**Option B — Work in a worktree from the current HEAD without the in-place changes:**
The in-place M/?? files stay as uncommitted changes on `feat/link-options` (stashed or left).

---

## RECOMMENDED FLOW (Option A)

### 1. Commit the diagnosis work (in place, on feat/link-options)
```bash
cd /home/user/SPECTRA-FOLDER/Repos/vault-university
git add skills/vault-linking/SKILL.md skills/vault-linking/scripts/link_notes.py tests/test_idempotency.py
git commit -m "diagnose: capture duplication/drift findings in link_notes.py"
```
One logical change, descriptive. This is the "commit early" Danny asked for.

### 2. Create the isolated worktree on a fresh repair branch
```bash
# From the repo root (no native worktree tool detected → git fallback)
git worktree add ../vault-university-repair -b feat/link-repair 533f93a
```
Wait — the diagnosis commit is on top of `533f93a`, so after committing, create the worktree from
the new HEAD:
```bash
git worktree add ../vault-university-repair -b feat/link-repair
```
Now the repair happens in `../vault-university-repair/` on branch `feat/link-repair`.

### 3. Work there
```bash
cd ../vault-university-repair
# run diagnosis, write tests, rewrite link_notes.py, commit as you go
```

### 4. Commit early, often, descriptively (the repair cycle)
```bash
git add tests/test_idempotency.py
git commit -m "test: RED idempotency test reproduces duplication (316 -> 66k)"
git add skills/vault-linking/scripts/link_notes.py
git commit -m "feat: clean-slate recompute model — wipe + recompute, idempotent by design"
```
One logical change per commit.

### 5. Merge / hand off
When all tests pass and the live-vault copy is verified:
```bash
# On main (or as Danny directs), merge feat/link-repair
git checkout main
git merge --no-ff feat/link-repair -m "vault-linking: clean-slate recompute repair (idempotent, module-tag-code, intensity, filters)"
```
Then clean up:
```bash
git worktree remove ../vault-university-repair
git branch -d feat/link-repair
```

---

## SAFETY CHECKS (from the skill)

- **Verify worktree dir is ignored before creating** (only matters if using a project-local
  `.worktrees/` — here we use a sibling dir, which is fine and won't pollute the repo).
- **Don't commit `.status/`** — it's gitignored; the meta-plans are planning docs, not shipped code.
- **Don't commit against the live vault.** Tests run on a generic copy in `tests/sample-vault/`.
- **Scrub PII / real course codes** before any commit that ships skill/script content.

---

## ALTERNATIVE: In-Place (if a worktree isn't wanted)

If the agent prefers to stay in place, at minimum:
1. Create and check out the fresh branch: `git checkout -b feat/link-repair`
2. Commit the diagnosis work first (as in step 1).
3. Work on `feat/link-repair`; never commit directly to `feat/link-options`.
4. Merge to `main` when done.

This is safe but gives no isolation from the working-tree state. Prefer Option A.
