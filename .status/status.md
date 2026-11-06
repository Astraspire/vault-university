# STATUS — Live Tracker for the vault-linking repair

> Update this file the moment anything changes. Top = now. Newest Done entry last.

## Now

Repairing `skills/vault-linking/scripts/link_notes.py` on branch `feat/link-repair`.
The suite is 16 tests / 5 failures. Root cause is NOT the tags line (that works).
Root cause = vocabulary re-ingestion: emitted structural/course tags (`course123`,
`course123_module-1`, `lessons`) leak into the content-tag vocab pool because they
are not excluded like their bare singular forms are in `STRUCTURAL_TAGS`. On run 1
the sample files have no front matter so those tokens are absent from the pool; on
run 2 they get written into files, enter the pool, match body words ("course123",
"lessons"), and drift `content_tags` every run -> non-idempotent co-links.

DECISION (Danny, confirmed): clean ALL front-matter tags + managed link blocks first,
then recompute everything from scratch on every run. The script keeps NO previously
maintained tags. This makes idempotency structural: f(f(x)) == f(x).

## Blocked / Open Questions

- `test_corrupt_then_reapply_resets` (failure #2) NOT yet pinned down. Possibly its
  own issue (bogus-stale-tag survival, or injected [[...|bogus-link]] body link that
  the script never removes by design). Needs a dedicated trace before fixing.
- Two TEST-HARNESS bugs (not production): `test_no_trivial_tags_emitted` walks the
  pristine sample without calling run_script; Group B `test_module_tags_are_prefixed_with_code`
  asserts course123_module-1 but should be course123_module-2.

## Done

- [x] Proved set_tags_line Case 2 works (xlog tags after 1 run = ["xlog","algebra"],
      study dropped, no second front-matter block). The "single root cause = Case 2"
      theory is DISPROVEN.
- [x] Reproduced non-idempotency: real script x2 on a copy -> diff -rq exits 1, 7 of
      8 course/concept files change run1 vs run2.
- [x] Confirmed vocabulary re-ingestion as the drift mechanism (build_vocabulary folds
      front-matter tags into the pool; STRUCTURAL_TAGS omits multi-token emitted forms).
- [x] Confirmed `test_no_trivial_tags_emitted` is a harness bug (reads pristine tags,
      never runs script).
- [x] Wrote .status/status.md (was missing entirely).
- [x] Rewrote all four plan docs to match proven root cause + the clean-slate model.
- [x] CORRECTED plan 00: replaced the "Open Questions" section with Danny's three CONFIRMED
      DECISIONS (intensity=low/med/high; semantic=lightweight no embedding; concept notes=NO).
      These were decided yesterday — re-listing them as questions was itself a stale-docs fail.
      Also made "lightweight semantic, no embedding model" explicit in the design section.

## Next

1. Fix vocab pool exclusion in build_vocabulary (exclude emitted structural/course
   tokens, or strip front-matter tags from the pool before matching).
2. Rewrite set_tags_line to clean-slate (strip existing tags line + managed link
   block, then recompute) per Danny's decision.
3. Fix the two test-harness bugs (run_script first; course123_module-1 -> module-2).
4. Pin down failure #2 (corrupt_then_reapply_resets) before claiming done.
5. Drive all 16 GREEN, byte-verify idempotency (f(f(x))==f(x)), commit + push.
