# 02 — Systematic Debugging Plan: Vault-Linking Diagnosis

> Use this to **diagnose before fixing**. Skill reference: `superpowers:systematic-debugging`.
> Iron Law: **NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST.** The current script is the subject.

**Goal:** Reproduce and prove the exact failure modes (duplication + tag drift) on a **copy** of the
live vault, then hand the root cause to the TDD plan (`01-tdd-plan.md`) as the RED tests.

---

## PHASE 1 — Root Cause Investigation (do NOT skip)

### Step 1 — Read the script carefully
Read `skills/vault-linking/scripts/link_notes.py` in full. Note every place it:
- strips tags, merges tags, appends `[[` links, and the guard it uses (`has_link_path`?).
Record line numbers. The bug lives in how it decides "already linked" vs "needs linking."

### Step 2 — Reproduce consistently (on a COPY of the live vault)
```bash
cp -r /home/user/SPECTRA-FOLDER/continuity-mds/vault /tmp/vault-link-diag
cd /home/user/SPECTRA-FOLDER/Repos/vault-university
python skills/vault-linking/scripts/link_notes.py /tmp/vault-link-diag
# capture link count
grep -rc '^\[\[' /tmp/vault-link-diag | grep -v ':0' | sort -t: -k2 -rn | head
# run again, capture again
python skills/vault-linking/scripts/link_notes.py /tmp/vault-link-diag
# compare
```
- If link count jumps on the 2nd apply → **duplication bug reproduced.**
- If it stays flat but tags look stale → **drift bug** (harder to see; go to Step 4).
- Record exact before/after counts. This is your evidence.

### Step 3 — Check recent changes
```bash
cd /home/user/SPECTRA-FOLDER/Repos/vault-university
git log --oneline -20 -- skills/vault-linking/scripts/link_notes.py
git log -p -5 -- skills/vault-linking/scripts/link_notes.py | head -200
```
Was the co-tagging block recently added (the ~316 → 66,741 event)? Was `has_link_path` added as a
"fix" that only masks the problem? Diffs tell you what to distrust.

### Step 4 — Trace data flow (multi-component)
The script touches: front-matter parse → tag strip → content scan → tag match → link wiring →
write. Instrument each boundary on the copy:
```bash
# add temporary echo/print at each stage OR just diff before/after at each stage
```
Confirm WHERE the explosion happens: is it (a) the write guard, (b) the co-tag loop running twice,
or (c) tag merging that re-derives targets on every pass? **The fix differs by which one it is.**

---

## PHASE 2 — Pattern Analysis

1. **Find a working example.** Look at the CURRENT structural links (lesson→problem, lesson→
   overview). Those are deterministic and don't explode. Why do they work while co-tagging doesn't?
   (Likely: structural links are computed once, co-tag links are recomputed and merged.)
2. **Compare against the required model.** The repair is "clean-slate recompute," not "merge into
   existing." The current script's entire idempotency strategy is the anti-pattern. That's the root
   cause of both duplication AND drift.
3. **Identify the guard's flaw.** `has_link_path` guards a *single pass*; a fresh process re-derives
   targets and re-appends. The guard cannot make repeated applies idempotent. That's the smoking gun.

---

## PHASE 3 — Hypothesis & Testing

- **H1 (duplication):** the co-tag wiring loop re-runs its append on every apply because the guard
  matches on in-memory text that a fresh process re-derives. → Fix path: clean-slate recompute.
- **H2 (drift):** tags are merged, never recomputed, so manual edits leave stale tags. → Fix path:
  same — wipe + recompute.
- **Test minimally:** confirm H1 by the Step 2 repro (count jumps). Confirm H2 by editing a tag,
  re-running, and seeing the old tag persist. **One hypothesis at a time.** Don't fix both guesses
  at once.
- If 3+ micro-fixes fail, **stop and question the architecture** — the evidence here already points
  to "incremental model is the wrong architecture; rebuild as recompute."

---

## PHASE 4 — Implementation (hand-off, not execution)

This debugging doc does **not** write the fix. It produces a **root-cause report** that becomes the
RED tests in `01-tdd-plan.md`:

1. **Create failing tests** for each confirmed failure mode (idempotency, module-tag-code,
   stop-words, comfort-immutable, filters, intensity) — see `01-tdd-plan.md`.
2. **Fix at the source:** rewrite `link_notes.py` to clean-slate recompute (per `00-overview.md` §2).
3. **Verify:** whole test suite GREEN, then run against a live-vault copy, confirm Comfort Index
   byte-identical.
4. **If 3+ fixes fail:** the incremental model is fundamentally wrong — commit to the recompute
   rewrite; don't bolt more guards on.

---

## RED FLAGS (stop and return to Phase 1)

- "Just add a `has_link_path` check and move on" — that's the masking behavior that already failed.
- Fixing duplication by deduping the output instead of removing the recompute-merge.
- "The live vault is fine, it's just the sample" — reproduce on a copy first, don't trust eyeballing.
- Proposing a fix before the Step 2 repro shows the count jumping.

---

## EVIDENCE TO RECORD (before claiming diagnosis)

- [ ] Reproduction: link count after 1st vs 2nd apply on a live-vault copy (numbers).
- [ ] Root cause: which stage explodes (guard / loop / merge) — with line numbers.
- [ ] Drift: stale-tag persistence proof.
- [ ] Commit to the model: clean-slate recompute (not another incremental patch).
- [ ] Comfort Index snapshot before/after to prove immutability post-fix.
