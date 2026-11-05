# 04 — Delegate-Tasks Strategy: Vault-Linking Repair

> Use this when the agent wants to parallelize. Skill reference: `superpowers:delegate-tasks`.
> **One shared context window.** A sub-agent draws from MY window — scoping is everything.
> Prefer **foreground** (pause main thread, read result before continuing) for research that drives
> the next move. Only background when the result is independent.

**Goal:** Decide what, if anything, to delegate during the repair — and scope it tightly.

---

## WHEN TO DELEGATE (and when NOT to)

**Delegate:** heavy, repeated research — e.g. the Q1 semantic-matching deep dive, or the Q4
"how do other note tools do idempotent re-linking" sweep. These are search+crawl+summarize work
that would otherwise fill the window.

**Do NOT delegate:** the core rewrite of `link_notes.py`, the TDD test-writing, or the diagnosis.
Those need tight sequential reasoning and one shared context. Keep them in the foreground.

**Do NOT delegate:** more than ONE research task at a time. Never fire several agents to
"explore in parallel" — that's what collapses the shared window.

---

## CORRECT FLOW (for this repair)

1. **Diagnose in foreground** (see `02-systematic-debugging.md`). No delegation yet.
2. If Q1/Q4 research is worth it, fire **ONE** foreground sub-agent:
   - **Scope:** "Research dependency-light Python semantic text matching (synonym/lemma expansion,
     TF-IDF/cosine) for a note-tagging script. Return: 1 recommended approach, the exact library +
     2-3 API calls you'd use, and pros/cons. Keep it under ~400 words. Cite sources."
   - **Return:** a *condensed* summary, NOT a dump.
3. **Wait** for that output, read it, then decide the next single step. Don't queue more.
4. Repeat for Q2/Q3 only if genuinely needed (they're quick; the agent may just do them inline).

---

## SCOPING CHECK (before every `delegate_task()`)

- [ ] Is the work heavy/repeated enough to justify a sub-agent? (Research yes; rewrite no.)
- [ ] Did I name the EXACT research, not "everything"?
- [ ] Did I demand a *condensed* return, not a full dump?
- [ ] Am I firing at most ONE research task right now?
- [ ] Will I wait for this output before firing anything else?

If any answer is no → rescope or don't fire.

---

## EXAMPLE DELEGATION (Q1 semantic matching)

```
task: "Research lightweight, dependency-light Python semantic text matching suitable for a
  markdown note-tagging script (NOT production NLP). Compare: (a) WordNet synonym expansion via
  nltk, (b) lemmatization via spacy/nltk, (c) TF-IDF or a tiny embedding + cosine similarity.
  Recommend ONE approach for matching notes against a vault-wide tag vocabulary. Return a condensed
  summary (~300-400 words): recommended approach, the exact library and 2-3 API calls to use, and
  one-line pros/cons for each. Cite sources with URLs. Do NOT write any code."
```

**Why foreground, why tight:** the rewrite depends on this answer (what matching library to use),
so the main thread must wait. Keep it ~300-400 words; a dump would collapse the window.

---

## GUARDRAILS

- One search/crawl per sub-agent; ~5 results, basic depth.
- Prefer `basic` search + crawl. Reserve `advanced` for a single well-scoped task.
- Never exceed 2 concurrent searches total.
- If the delegated result is ambiguous, the agent does NOT guess — it reports back and asks.
