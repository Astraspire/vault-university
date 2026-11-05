# 01 — TDD Plan: Vault-Linking Repair

> Use this alongside `00-overview-and-diagnosis.md`. The tests define "done." Write them FIRST,
> watch them FAIL on the current script, then write minimal code to make each GREEN.
> Skill reference: `superpowers:test-driven-development`.

**Goal:** A test suite that RED-GREENs the clean-slate recompute repair of `link_notes.py`.
**Repo target:** `.../Repos/vault-university/` — fix `skills/vault-linking/scripts/link_notes.py`.
**Golden rule:** NO PRODUCTION CODE WITHOUT A FAILING TEST FIRST. If a test passes immediately,
it's testing existing (buggy) behavior — fix the test.

---

## TEST VAULT (the harness's test subject)

Tests MUST run against a **generic sample vault**, never the live one. Create:

`tests/sample-vault/` — hand-authored, generic, no PII / no real course codes:

```
tests/sample-vault/
  COURSE123/
    course.md                 (type: course; tags: [COURSE123])
    overview/lesson-1.md      (type: lesson; tags: [COURSE123_module-1, module-1, algebra])
    overview/lesson-2.md      (type: lesson; tags: [COURSE123_module-2, module-2, algebra, algebra])
    problems/problem-1.md     (type: problem; tags: [COURSE123_module-1, algebra])
    problems/problem-2.md     (type: problem; tags: [COURSE123_module-2, algebra])
  concepts/
    algebra.md                (type: concept; tags: [algebra])
  spectra-concepts/
    note-1.md                 (type: concept; tags: [algebra, problem-solving])
  xlog/
    2026-11-05.md             (type: xlog; tags: [algebra, study])
  profiles/user/comfort-levels/
    00-Comfort-Index.md       (type: comfort-registry; MANUALLY EDITED; DO NOT TOUCH)
```

Give `lesson-1.md` and `problem-1.md` a body that discusses **algebra** so content-tagging has
something to latch onto. This vault is the controlled environment for EVERY test below.

---

## TEST SUITE (write in this order; each is RED first)

### Test 1 — Idempotency by clean-slate recompute (THE core bug)
- **RED:** Run `link_notes.py <sample-vault>` twice; assert identical output (byte-for-byte or
  link-count + tag-count equal). Current script: second apply re-appends co-tag links → FAILS.
- **Green condition:** `apply(vault) == apply(apply(vault))`.
- **Assert:** link count is stable; no `[[` lines duplicated.

### Test 2 — Module tag embeds the raw course code
- **RED:** After apply, `lesson-1.md`'s tags contain `COURSE123_module-1` and **do not** contain a
  bare `module-1` produced by the script. Current script emits bare `module-1` → FAILS (asserts
  bare module tag absent / code tag present).
- **Green condition:** module tags read `<code_module-N>`; bare `module-N` never emitted by script.

### Test 3 — No stop-word / trivial tags
- **RED:** After apply, no tag equals any of `{the, a, an, and, or, of, to, is, are, in, on, at,
  by, for, with, lesson, notes, problem, assignment, module, course, index, md}`. Current script
  (lexical, no filter) can produce these → FAILS.
- **Green condition:** stoplist enforced; these never become tags or drive links.

### Test 4 — Comfort Index is immutable
- **RED:** Snapshot `00-Comfort-Index.md` before apply; after apply it is byte-identical.
- **Green condition:** script never edits the comfort registry (no tag changes, no link changes).
- **Also assert:** the comfort file is NOT dragged into co-tagging (no new `[[` links to/from it).

### Test 5 — No dangling bare-title links
- **RED:** Introduce a `[[Some Concept]]` bare title in a lesson pointing to one real concept file.
  After apply it resolves to `[[concepts/concept.md|Some Concept]]`.
- **Green condition:** single-resolve bare titles → `[[path|Title]]`; unresolved titles left alone.

### Test 6 — Selection filter (include)
- **RED:** `--include 'COURSE123/**/*.md'` → only files under that folder get linked; xlog/concept
  files get **zero** new managed links.
- **Green condition:** include glob scopes the linked set.

### Test 7 — Exclusion filter (exclude)
- **RED:** `--exclude 'spectra-concepts/**'` → concept files excluded from being linked/to; other
  files unaffected.
- **Green condition:** exclude glob skips matching paths.

### Test 8 — Intensity changes linkage density
- **RED:** Run `--intensity low` and `--intensity high` on the same vault; assert
  `link_count(low) <= link_count(medium) <= link_count(high)` with at least one strict inequality,
  and that low never links files that high does.
- **Green condition:** intensity monotonic in fan-out/threshold.

### Test 9 — Semantic + lexical content linking (the "many, many, many" web)
- **RED:** `problem-2.md` (body: algebra) links to `lesson-2.md` (algebra) AND to `concepts/algebra.md`
  AND to `spectra-concepts/note-1.md` (shares algebra) AND to the relevant xlog — i.e. cross-folder,
  concept-driven links exist. Current script: only structural links → FAILS (asserts ≥1 co-tag link).
- **Green condition:** files sharing content tags are wired across directories, up to intensity.

### Test 10 — No default exclusions
- **RED:** With no flags, xlog, concepts, spectra-concepts, profiles all receive managed links/tags.
- **Green condition:** default scope = entire vault.

---

## TDD EXECUTION RULES

1. Write **one** test at a time. Run it → it MUST FAIL (RED). If it passes, it tests the wrong
   thing — rewrite it.
2. Write the **minimal** code to make it GREEN. Don't add features "while you're here."
3. After GREEN, run the **whole** suite (not just your test) before committing.
4. Commit each passing test + its code change: `git commit -m "test: ..."` / `feat: ...`.
5. Keep going until all 10 are GREEN. Then re-run the full suite once more clean.

---

## VERIFICATION (before claiming done)

- `pytest tests/` — all GREEN, no warnings, output pristine.
- Re-run against a **copy** of the live vault (never in place) to confirm the sample-vault result
  generalizes.
- Confirm the Comfort Index on the live-vault copy is byte-identical post-run.
- Confirm no PII / no real course codes anywhere in `tests/sample-vault/`.
