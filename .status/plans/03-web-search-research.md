# 03 — Web-Search-Research Plan: Vault-Linking Repair

> Use this to answer the **research questions** the fix depends on. Skill reference:
> `web-search-report`. Do NOT over-research — the script is heuristic, not an ML pipeline.
> Keep each search tight, compact results between searches, never run two at once.

**Goal:** Resolve the open technical questions in `00-overview.md` §5 with credible sources, so the
agent writing the fix makes informed choices instead of guessing.

---

## RESEARCH QUESTIONS (in priority order)

### Q1 — Lightweight semantic matching for a tag-matcher (no heavy deps)
The script must match notes to tags **semantically AND lexically** without requiring a GPU or a
large model. Research cheap, dependency-light options:
- Synonym expansion (WordNet / `nltk.corpus.wordnet`), lemmatization (`spacy`/`nltk`/`pattern`),
  and TF-IDF or simple embedding + cosine for tag/note similarity.
- What is a reasonable "good enough" bar for a note-taking vault (not production NLP)?
- **Query:** "lightweight semantic text matching Python WordNet spacy TF-IDF cosine similarity note tagging"
- **Targeted follow-up:** "python wordnet synonym expansion keyword matching without heavy dependencies"

### Q2 — Stop-word / noise filtering for keyword tag extraction
How to robustly strip stop-words and file-type noise before treating a token as a tag, and whether
there's a standard English stoplist to reuse.
- **Query:** "python stop word list keyword extraction natural language processing"

### Q3 — Markdown front-matter + wikilink parsing
The script edits YAML front matter (`tags:`/`topics:`) and `[[wikilinks]]`. Confirm the current
de-facto approach (regex vs a parser) and any gotchas with multi-line tags.
- **Query:** "python parse markdown yaml front matter tags regex vs library"
- Keep it light — regex is fine for this scope.

### Q4 — Idempotent content-linking tooling (patterns, not this repo)
Look at how other note tools (Obsidian, Logseq, SiYuan, Trilium) handle idempotent re-linking and
"connections" density, to borrow patterns. **Do not build a plugin** — just learn the model.
- **Query:** "obsidian wikilink idempotent re-linking pattern" and
  "logseq bi-directional links concept clustering algorithm"

### Q5 — Graph density / "many connections" heuristics (conceptual)
How to decide how many links a file *should* have so the network isn't lightly connected but also
doesn't explode. This is mostly configurable thresholds — confirm the intuition from any source.
- **Query:** "knowledge graph note linking density threshold concept clustering heuristic"

---

## WORKFLOW (recursive: broad → targeted → official)

1. **Broad** — run `tavily_web_search` for Q1. Summarize.
2. **Targeted** — based on Q1 results, run ONE `search_and_crawl` for the best dependency-light
   option. Compact results.
3. **Verify** — if a specific library (e.g. `spacy`, `nltk`) is recommended, `web_crawl` its docs
   page for the exact API you'd use.
4. Repeat for Q2/Q3 (quick). Q4/Q5 are conceptual — one broad search each is enough.

**Hard rules (from the skill):**
- ONE search/crawl at a time. Compact before the next.
- Prioritize credible sources (docs, established libraries, not random blogs).
- Cite every source with `[id]` inline + a source list at the end.
- If a question is genuinely low-risk (e.g. Q3 regex is fine), say so — don't force deep research.

---

## ACCEPTANCE

- [ ] Q1 resolved: recommended dependency-light semantic approach + one concrete library/API.
- [ ] Q2 resolved: stop-word handling approach + source stoplist reference.
- [ ] Q3 resolved: front-matter/wikilink parsing approach.
- [ ] Q4/Q5 resolved: patterns to borrow (conceptual).
- [ ] All sources cited. No fabricated APIs.
