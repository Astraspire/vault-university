# 03 — Web Search & Research Plan: Vault-Linking Repair

> USE ALONGSIDE 00-overview-and-diagnosis.md. Skill reference: `superpowers:web-search-report`.
> DOCS MANDATORY: after every research step, update .status/status.md "## Done".

## WHEN TO USE THIS (BEFORE GOOGLEING)
Most of what we need is ALREADY IN THE CODE (plan 00 + 02). Re-reading the script beats
googling. Only search when the code doesn't answer a concrete question, or to verify a
Python/Open-UI behavior against CURRENT docs.

## STEP 1 — READ THE CODE FIRST (no search)
- `skills/vault-linking/scripts/link_notes.py` — full read. This IS the spec.
- `tests/test_*.py` — full read. These define "done".
- `skills/vault-linking/SKILL.md` — current wiring standard.
If the answer is in the code, STOP searching.

## STEP 2 — SEARCH ONLY FOR SPECIFIC GAPS (cite or die)
Only when needed, search ONE of:
- Python idiom: e.g. "python re.sub remove first front-matter block regex".
- Markdown/obsidian: e.g. "obsidian wikilink [[bare title]] resolution format".
- A specific library/API behavior — verify against CURRENT docs, never training memory.
Use tavily_web_search for broad understanding; search_and_crawl for a specific source.

## STEP 3 — VERIFY INTERNET OVER TRAINING DATA
Any verifiable claim (Python behavior, Open-UI tool spec, current state) MUST come from
the internet and be cited [id]. NEVER assert from memory. If you can't reach it, say "I don't know".

## STEP 4 — CITE IN THE RESPONSE
Inline citations [id] at the point of use. List sources under a ## Sources header.

## STEP 5 — LOG WHAT YOU LEARNED (before claiming done)
Record in .status/status.md "## Done": what was searched, what the source said, [id] citation,
whether it changed the plan. DOCS MANDATORY: never leave docs stale.

## GUARDRAILS
- Don't over-research. The fix is mostly in the code (plan 00 + 02).
- Don't search for things already answered by reading link_notes.py.
- Cite every verifiable claim; never assert from memory.
