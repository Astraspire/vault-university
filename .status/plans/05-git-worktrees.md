# 05 — Git Worktrees Plan: Vault-Linking Repair

> USE ALONGSIDE 00-overview-and-diagnosis.md. Skill reference: `superpowers:using-git-worktrees`.
> DOCS MANDATORY: after every git step, update .status/status.md "## Done".

## WHY (BEFORE WHY NOT)
Working in a worktree keeps the live vault and the main branch clean and safe while we
repair. We NEVER commit directly to feat/link-options or main.

## STEP 1 — CHECK THE CURRENT STATE FIRST
```bash
cd /home/user/SPECTRA-FOLDER/Repos/vault-university
git status -sb
git branch --show-current
git worktree list
```
If already in a clean worktree on feat/link-options, SKIP to STEP 4.

## STEP 2 — CREATE A WORKTREE + BRANCH (if not already)
```bash
cd /home/user/SPECTRA-FOLDER/Repos/vault-university
git worktree add ../vault-linking-repair feat/link-options
```
This creates a second checkout in ../vault-linking-repair, sharing history.

## STEP 3 — USE THE WORKTREE FOR ALL REPAIR WORK
All repair code/tests/docs go in the worktree dir, NOT the live vault:
```bash
cd /home/user/SPECTRA-FOLDER/Repos/vault-university/.vault-linking-repair   # or ../vault-linking-repair
# edit link_notes.py, tests/, SKILL.md here
git add -A && git commit -m "test: ..." / "feat: ..."
```

## STEP 4 — COMMIT EARLY, OFTEN, DESCRIPTIVELY
- One logical change per commit.
- Prefix: "test:" for tests, "fix:" for bug fixes, "docs:" for docs.
- Example: `git commit -m "test: idempotency fails on 2nd apply"`

## STEP 5 — VERIFY CLEAN STATE BEFORE CLAIMING DONE
```bash
cd /home/user/SPECTRA-FOLDER/Repos/vault-university
git status -sb   # must show clean working tree (no .status or uncommitted repair files)
git worktree list # confirm the worktree exists and is clean
```
If anything is uncommitted, commit it. The live vault must stay clean.

## STEP 6 — DOCS MANDATORY (never leave docs stale)
After every git step: update .status/status.md "## Done" with the commit hash + message.
NEVER claim a commit happened without showing `git status -sb` is clean.
