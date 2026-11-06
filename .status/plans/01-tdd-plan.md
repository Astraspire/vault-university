# 01 — TDD Plan: Vault-Linking Repair

> USE ALONGSIDE 00-overview-and-diagnosis.md. Tests define "done". Write them FIRST,
> watch them FAIL on the current script, then write minimal code to make each GREEN.
> Skill reference: `superpowers:test-driven-development`.
> DOCS MANDATORY: after every test change or pass/fail, update .status/status.md "## Done".

## GOLDEN RULE
NO PRODUCTION CODE WITHOUT A FAILING TEST FIRST. If a test passes immediately, it tests
the wrong (buggy) thing -> FIX THE TEST.

## THE 5 CURRENT FAILURES (16 tests total) — KNOW THESE
Group B (TEST BUGS, fix the test):
- Test2ModuleTagEmbedsCode.test_module_tags_are_prefixed_with_code: asserts course123_module-1;
  should be course123_module-2. Code is correct.

Group A (REAL bugs in link_notes.py, per proven root cause = vocabulary re-ingestion):
- Test1::test_apply_is_pure_function_of_input — idempotency (f(f(x))==f(x)).
- Test1::test_corrupt_then_reapply_resets — bogus-stale-tag survives. (NOT yet pinned; may be own issue.)
- Test1::test_second_apply_adds_zero_links — +18 dup links on 2nd run (60 != 42).
- Test3::test_no_trivial_tags_emitted — HARNESS BUG: walks pristine sample, never runs script.

## TEST VAULT (harness subject — generic, no PII)
tests/sample-vault/
  COURSE123/
    course.md              (type: course; tags: [COURSE123])
    module-1/overview.md   (type: lesson; tags: [COURSE123_module-1, algebra])
    module-1/lessons/lesson-1.md  (tags: [COURSE123_module-1, algebra], body: algebra)
    module-1/problems/problem-1.md(tags: [COURSE123_module-1, algebra], body: algebra)
    module-2/overview.md   (type: lesson; tags: [COURSE123_module-2, geometry])
    module-2/lessons/lesson-2.md  (tags: [COURSE123_module-2, geometry], body: geometry)
    module-2/problems/problem-2.md(tags: [COURSE123_module-2, geometry], body: geometry)
  spectra-concepts/
    note-1.md              (type: concept; tags: [algebra])
    note-2.md              (type: concept; tags: [geometry])
  xlog/2026/11/2026-11-05.md  (type: xlog; tags: [algebra, study])
  profiles/user/comfort-levels/00-Comfort-Index.md (MANUALLY EDITED; DO NOT TOUCH)

## TEST SUITE (write RED first; each numbered to a current failure)

### Test 1 — Idempotency by clean-slate recompute (THE core bug, failure #1)
- Setup: copy tests/sample-vault to temp dir.
- RED: run_script twice on the copy; assert byte-identical (or link+tag counts equal).
  Current script: 2nd apply adds co-tag links -> FAILS.
- GREEN: apply(vault) == apply(apply(vault)). No [[] lines duplicated.
- HOW TO RUN SCRIPT IN TEST: call run_script directly on the temp copy, NOT walk the pristine.

### Test 2 — Module tag embeds raw course code (Group B harness fix)
- RED: after apply, lesson-1.md tags contain course123_module-1, NOT bare module-1.
- GREEN: module tags read <code_module-N>; bare module-N never emitted.
- FIX: test asserts course123_module-1 for module-1 files (was wrong: course123_module-2).

### Test 3 — No stop-word / trivial tags (harness fix + production filter)
- Setup: copy sample, run_script ONCE, then read resulting tags.
- RED: no tag in {the,a,and,or,of,to,is,are,in,on,at,by,for,with,lesson,notes,problem,assignment,module,course,index,md}.
  Current harness reads pristine `tags: [algebra, study]` without running script -> finds "study".
- GREEN: stoplist enforced; these never become tags or drive links.
- FIX: test must run_script BEFORE asserting (harness bug).

### Test 4 — Comfort Index immutable
- Setup: snapshot 00-Comfort-Index.md before apply; after apply assert byte-identical.
- GREEN: script never edits comfort tiers/links; not dragged into co-tagging.

### Test 5 — No dangling bare-title links
- Setup: add [[Some Concept]] bare title in lesson pointing to one real concept file.
- RED: after apply it resolves to [[concepts/concept.md|Some Concept]].
- GREEN: single-resolve bare titles -> [[path|Title]]; unresolved left alone.

### Test 6 — Selection filter (include)
- RED: --include 'COURSE123/**/*.md' -> only that folder linked; xlog/concept get zero new managed links.
- GREEN: include glob scopes the linked set.

### Test 7 — Exclusion filter (exclude)
- RED: --exclude 'spectra-concepts/**' -> concept files excluded from being linked/to.
- GREEN: exclude glob skips matching paths.

### Test 8 — Intensity changes linkage density
- RED: run --intensity low and high on same vault; assert link_count(low) <= link_count(high),
  at least one strict inequality, low never links what high does.
- GREEN: intensity monotonic in fan-out/threshold.

### Test 9 — Semantic + lexical content linking (dense web)
- RED: problem-2.md (geometry) links to lesson-2.md AND concepts note sharing geometry AND relevant xlog.
- GREEN: files sharing content tags wired across directories, up to intensity.

### Test 10 — No default exclusions
- RED: no flags -> xlog, concepts, spectra-concepts, profiles all receive managed links/tags.
- GREEN: default scope = entire vault.

## TDD EXECUTION RULES (step-by-step — do NOT skip)
1. Write ONE test. Run it. It MUST FAIL (RED). If it passes, it tests the wrong thing -> rewrite.
2. Write the MINIMAL code to make it GREEN. No extra features "while you're here".
3. After GREEN, run the WHOLE suite before committing.
4. Commit each passing test + its code: git commit -m "test: ..." / "feat: ...".
5. Keep going until all 10 are GREEN. Re-run full suite once more clean.
6. DOCS MANDATORY: after each RED->GREEN, note it in .status/status.md "## Done".

## VERIFICATION (before claiming done)
- pytest tests/ — all GREEN, no warnings.
- Re-run against a COPY of live vault (never in place) to confirm sample result generalizes.
- Comfort Index on live-vault copy byte-identical post-run.
- No PII / real course codes in tests/sample-vault/.

## EVIDENCE TO RECORD (before claiming diagnosis)
- [ ] Idempotency repro: diff -rq run1 vs run2 on a copy (non-empty = bug).
- [ ] Root cause: vocab re-ingestion — emitted multi-token tags NOT in STRUCTURAL_TAGS.
- [ ] Harness bugs: test_no_trivial_tags_emitted + Group B module-tag assertion.
- [ ] Comfort Index snapshot before/after to prove immutability post-fix.
