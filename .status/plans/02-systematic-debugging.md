# 02 — Systematic Debugging Plan: Vault-Linking Repair

> USE ALONGSIDE 00-overview-and-diagnosis.md. Skill reference: `superpowers:systematic-debugging`.
> DOCS MANDATORY: after every debug step or conclusion, update .status/status.md "## Done".

## THE CORE SYMPTOM
Running link_notes.py twice on a vault changes files (diff -rq exits 1). NOT idempotent.

## STEP 1 — REPRODUCE ON A COPY (never touch live vault in place)
```bash
cd /home/user/SPECTRA-FOLDER/Repos/vault-university
rm -rf /tmp/x2 && cp -r tests/sample-vault /tmp/x2
python3 skills/vault-linking/scripts/link_notes.py /tmp/x2 >/dev/null 2>&1
cp -r /tmp/x2 /tmp/x2_after1
python3 skills/vault-linking/scripts/link_notes.py /tmp/x2 >/dev/null 2>&1
diff -rq /tmp/x2_after1 /tmp/x2   # NON-EMPTY => bug reproduced on a copy
rm -rf /tmp/x2 /tmp/x2_after1
```
If diff is empty, the bug isn't reproduced — STOP, don't "fix" a non-bug.

## STEP 2 — ISOLATE THE DIFF (find WHERE it changes)
Run once, snapshot, run again, diff specific files:
```bash
diff -u /tmp/x2_after1/course.md /tmp/x2/course.md
diff -u /tmp/x2_after1/module-1/overview.md /tmp/x2/module-1/overview.md
```
Look for: (a) a SECOND front-matter block appearing, (b) co-tag link lines multiplying,
(c) tags line changing between runs.

## STEP 3 — FORM A HYPOTHESIS FROM EVIDENCE, NOT GUESSING
Current status (PROVEN, do not re-guess):
- DISPROVEN: set_tags_line Case 2 never matches -> double front-matter block.
  PROOF: xlog tags after 1 run = ["xlog","algebra"], study dropped, no second block.
- PROVEN ROOT CAUSE: vocabulary re-ingestion / content drift.
  Mechanism: build_vocabulary() folds every file's front-matter tags into the content-tag pool.
  STRUCTURAL_TAGS excludes only BARE/SINGULAR forms (course, module, lesson).
  The script EMITS multi-token forms (course123, course123_module-1, lessons) which are NOT
  excluded. Run 1: sample has no front matter -> tokens absent from pool. Run 1 writes them in.
  Run 2: tokens now in pool; bodies contain "course123"/"lessons" -> match body words ->
  content_tags DRIFT every run -> co-links change every run.

STEP 3 CHECKLIST:
- [ ] Hypothesis is stated as a testable claim (not a symptom).
- [ ] Hypothesis cites specific evidence (which file, which line, which run).
- [ ] Alternative hypotheses are listed and ruled out (e.g., the disproven Case-2 theory).

## STEP 4 — TEST THE HYPOTHESIS (run before trusting)
```bash
# Confirm emitted tokens are NOT in STRUCTURAL_TAGS:
grep -n "STRUCTURAL_TAGS" skills/vault-linking/scripts/link_notes.py
# Confirm build_vocabulary folds front-matter tags into the pool:
grep -n "def build_vocabulary" skills/vault-linking/scripts/link_notes.py
# Confirm the drift tokens appear in run-2 content_tags vs run-1:
python3 - << 'PY'
import sys; sys.path.insert(0,"skills/vault-linking/scripts")
import importlib.util
spec = importlib.util.spec_from_file_location("ln","skills/vault-linking/scripts/link_notes.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
print("STRUCTURAL_TAGS =", m.STRUCTURAL_TAGS)
PY
```
If the hypothesis is confirmed, you have your root cause. If not, go back to STEP 3.

## STEP 5 — FIX AT THE ROOT (minimal change), then RE-RUN STEP 1-4
Fix target: exclude emitted structural/course tokens from the vocab pool so they can't
drift as content tags (clean-slate recompute already established in plan 00).
After fixing, RE-RUN the Step 1 reproduction. diff must be EMPTY.

## STEP 6 — VERIFY NO REGRESSIONS
- Re-run full test suite (see 01-tdd-plan.md) — all GREEN.
- Re-run reproduction on a copy of LIVE vault (never in place) — Comfort Index byte-identical.
- Confirm no stop-word tags, module tags read <code_module-N>.

## STEP 7 — LOG THE FINDINGS (before claiming done)
Record in .status/status.md "## Done": root cause, proof commands + outputs, fix made,
regression check result. DOCS MANDATORY: never leave docs stale.
