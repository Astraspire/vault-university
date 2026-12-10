#!/usr/bin/env python3
"""
link_notes.py - tag + link every markdown file in an Obsidian "second brain" vault.

Two jobs, both fully generic (any course, any vault, any person - nothing about a
specific course is hard-coded):

  1. TAG every file.
     - Structural tags come from the folder path:
           courses/{CODE}/module-N/{type}/...   ->   [code_module-N_type]
       (the code, module and type are READ from the folder names. No course code is
        baked in, so the same script works for any vault.)
     - Content tags come from the note's ACTUAL CONTENT. The script first scans the
       whole vault to build a vocabulary of every tag already in use, then for each
       note matches that vocabulary against the words in the note. A tag is applied
       when its words show up in the note's text. So a note is tagged with exactly the
       concepts that vault already uses for those topics - nothing invented, nothing
       course-specific.
     - Files with no front matter at all (xlog logs, people, profiles) get a minimal
       block with a `type:` and `tags:`.

  2. LINK every file so nothing is orphaned:
     - lessons get a link to their module overview and to their matching problem.
     - files that share content tags are cross-linked across folders (semantic web).
     - every bare-title [[Link]] in the vault is resolved to [[path|Link]] when it
       points to exactly one real file; unresolved titles are left untouched.

The tagging + linking is computed CLEAN-SLATE on every run: existing managed
tags and managed body co-links are stripped first, then recomputed from the
current file content. This makes apply a pure function of input - running it
again changes nothing (idempotent), and corrupt/extra managed tags and links
are reset to canonical.

Run:
    python3 link_notes.py <VAULT_ROOT> --dry-run              # report only, no writes
    python3 link_notes.py <VAULT_ROOT>                        # apply changes
    python3 link_notes.py <VAULT_ROOT> --include 'courses'   # scope the linked set
    python3 link_notes.py <VAULT_ROOT> --exclude 'xlog/**'   # skip matching paths
    python3 link_notes.py <VAULT_ROOT> --intensity high      # denser linking
    python3 link_notes.py --dry-run                          # auto-discover root from CWD

Idempotent: running it again changes nothing.
"""
import os
import re
import sys
import argparse
from math import ceil

DRY = False

COURSE_TYPES = ("lessons", "notes", "problems", "assignments", "other", "references")

BARE_LINK = re.compile(r"\[\[([^\|\]\n]+?)\]\]")
FRONT_MATTER = re.compile(r"^\s*---\s*\n(.*?)\n---\s*(\n|$)", re.S)

# Note: an earlier MANAGED_TAGS set (claiming hand-written non-managed tags were
# "preserved untouched") was removed as dead code -- the tags line is fully
# replaced with the recomputed set every run (clean-slate / strip-first), so no
# tag set is ever consulted or preserved. Nothing in this script merges old tags.

# Stop words: pure grammar glue + vault-scaffolding words (folder names and
# structural terms) that must never become tags or drive linking. Content-
# adjacent words (problem/study/overview) are NOT stop words — they are real
# topic words (trimmed 2026-12-09, Danny's call).
STOP_WORDS = {
    "the", "a", "an", "and", "or", "of", "to", "is", "are", "in", "on", "at",
    "by", "for", "with", "lesson", "notes", "assignment", "module",
    "course", "index", "md",
}

# Course-code / module tokens (cs360, mat350_module-2, module-5, ...) are
# structural, never topics: excluded from the content-matching pool so a note
# is never tagged with another course's identity just because the word appears.
CODE_TOKEN_RE = re.compile(r"^(?:[a-z]{2,4}\d{2,3}|module-?[a-z0-9]+)$")

# Filled in main() with the full vocabulary minus CODE_TOKEN_RE matches.
VOCAB_POOL = set()

# Intensity -> how many co-links each file may emit (fan-out cap) and the minimum
# shared-tag strength required. Higher intensity = denser web.
INTENSITY = {
    "low":     {"fanout": 3, "min_strength": 2},
    "medium":  {"fanout": 6, "min_strength": 2},
    "high":    {"fanout": 20, "min_strength": 1},
}
DEFAULT_INTENSITY = "medium"

# Filled in main() from --intensity; read by the co-link wiring below.
INTENSITY_LEVEL = DEFAULT_INTENSITY


# --------------------------------------------------------------------------- #
# Vault discovery
# --------------------------------------------------------------------------- #
def find_vault_root(explicit=None, start=None):
    signals = ("courses", "xlog", "profiles", "concepts")
    candidates = [explicit] if explicit else []
    d = os.path.abspath(start or os.getcwd())
    while True:
        if any(os.path.isdir(os.path.join(d, s)) for s in signals):
            candidates.append(d)
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    for c in candidates:
        if any(os.path.isdir(os.path.join(c, s)) for s in signals):
            return c
    return None


def iter_md_files(root, subdir=None, skip=("_templates",)):
    base = os.path.join(root, subdir) if subdir else root
    if not os.path.isdir(base):
        return
    for dirpath, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d not in skip and not d.startswith(".")]
        for fn in files:
            if fn.lower().endswith(".md"):
                rel = os.path.relpath(os.path.join(dirpath, fn), root).replace(os.sep, "/")
                yield rel


# --------------------------------------------------------------------------- #
# Classification - pure path logic, generic (no course codes baked in)
# --------------------------------------------------------------------------- #
def classify(relpath):
    """Return (kind, course, module, ftype) from the folder path only."""
    parts = relpath.split("/")
    head = parts[0]
    if head == "courses":
        course = parts[1] if len(parts) > 1 else None
        module = ftype = None
        for p in parts[2:]:
            if module is None and re.match(r"module-?\d+", p, re.I):
                module = p
            elif ftype is None and p.lower() in COURSE_TYPES:
                ftype = p.lower()
        return "course", course, module, ftype
    if head == "xlog":
        return "xlog", None, None, None
    if head == "profiles":
        if len(parts) >= 2 and parts[1] == "related-people":
            return "person", None, None, None
        if len(parts) >= 2 and parts[1] == "user":
            if "comfort-levels" in parts:
                return "comfort", None, None, None
            return "user_profile", None, None, None
    if head.lower().endswith("concept") or head.lower() == "concepts":
        return "concept", None, None, None
    return "root_note", None, None, None


def structural_tags(relpath, kind, course, module, ftype):
    """Path-derived tags.

    Course files get a single combined ``code_module-N`` tag (e.g.
    ``course123_module-1``) plus the file-type tag when present (``lesson``,
    ``problems``). The raw code is embedded in the module tag so it is never
    emitted as a bare ``module-N``. Stop words are dropped from the type tag.
    Non-course files get an area tag.
    """
    if kind == "course":
        code = (course or "").lower()
        tags = []
        if module:
            # Keep the full token (module-1) so the tag reads course123_module-1
            # and is never a bare module-N.
            tags.append(f"{code}_{module}")
        if ftype and ftype not in STOP_WORDS:
            tags.append(ftype)
        # Guarantee the code tag is present even when there is no module.
        if code and code not in tags:
            tags.append(code)
        return tags
    parts = relpath.split("/")
    if kind == "concept":
        return ["concept", parts[1]] if len(parts) >= 3 else ["concept"]
    if kind == "xlog":
        return ["xlog"]
    if kind == "person":
        return ["person", "related-people"]
    if kind == "user_profile":
        return ["profile", "user"]
    if kind == "comfort":
        return ["comfort", "comfort-registry", "user-variables"]
    return ["note"]


# --------------------------------------------------------------------------- #
# Content vocabulary — every tag already used anywhere in the vault
# --------------------------------------------------------------------------- #
def parse_tags(value):
    r"""Extract tag names from a YAML tags value.

    Accepts the two forms the vault actually uses:
        tags: ["a", "b", "c"]        (quoted, comma or space separated)
        tags: [a, b, c]               (bare identifiers, comma separated)

    Only well-formed tokens are returned. We deliberately do NOT fall back to a
    catch-all \S+ match: doing so (as it used to) slurps in the surrounding
    brackets, commas and stray quotes as if they were tags, which is exactly the
    corruption that produced mangled tags and empty tokens."""
    quoted = re.findall(r'"([^"]+)"|\'([^\']+)\'', value)
    if quoted:
        return [t[0] or t[1] for t in quoted if any(t)]
    backtick = re.findall(r"`([^`]+)`", value)
    if backtick:
        return backtick
    bare = re.findall(r"\[([^\]]*)\]", value)
    if bare:
        out = []
        for piece in bare[0].split(","):
            piece = piece.strip()
            if piece:
                out.append(piece)
        # A tags line may legitimately be space-separated (e.g. a note edited
        # by hand or an external tool that never used our comma writer):
        #   tags: [note geometry]
        # must parse as TWO tags ["note", "geometry"], not one broken
        # "note geometry" token. Splitting on whitespace keeps the two honest
        # and lets a second run reset it to the canonical form instead of
        # silently dropping the second tag (the note-2 / geometry bug).
        if not out:
            for piece in bare[0].split():
                out.append(piece)
        return out
    return []


def build_vocabulary(root):
    """Scan the vault once and return everything content matching needs:

        vocab          tag -> file count across the whole vault (for reporting)
        course_tags    course-lower -> set of content tags used by that course
        other_tags     set of content tags used only by non-course files
                        (concepts, xlog, profiles, root notes) — these are
                        course-agnostic and safe to attach to any note.

    Structural tags (code/module/type) are excluded so content matching only
    pairs a note with real topic tags.

    The per-course split is what keeps a note from picking up another course's
    topic tags: a lesson is only ever matched against its own course's tag set
    (plus the course-agnostic ones), so it can never end up tagged with another
    course's concepts just because a shared word showed up in the body."""
    vocab = {}
    course_tags = {}
    other_tags = set()
    for rel in iter_md_files(root):
        try:
            text = read(root, rel)
        except OSError:
            continue
        kind, course, module, ftype = classify(rel)
        # Structural tags are path-derived and therefore already known to every
        # file that carries them. Excluding the EMITTED forms here (not just the
        # bare singulars in STRUCTURAL_TAGS) keeps them out of the content pool:
        # a second run must not re-read the tokens this script itself wrote
        # (course123, course123_module-1, lessons, ...) and mistake them for
        # topic words a note is "about". That re-read was the leak that made
        # apply() non-idempotent (see structural_tags above).
        struct = set(structural_tags(rel, kind, course, module, ftype))
        fm, body, d = parse_frontmatter(text)
        tags = parse_tags(d.get("tags", ""))
        for t in tags:
            low = t.lower()
            if low in STRUCTURAL_TAGS or low in struct:
                continue
            vocab[low] = vocab.get(low, 0) + 1
            if kind == "course" and course:
                course_tags.setdefault(course.lower(), set()).add(low)
            else:
                other_tags.add(low)
    return vocab, course_tags, other_tags


STRUCTURAL_TAGS = {"course", "module", "type", "lesson", "notes", "note", "problem",
                   "problems", "assignment", "assignments", "other", "reference",
                   "references", "index", "concept", "xlog", "person", "profile",
                   "comfort", "comfort-registry", "user-variables", "root_note"}


# --------------------------------------------------------------------------- #
# Content matching — does a vault tag apply to this note's words?
# --------------------------------------------------------------------------- #
def content_signal(text):
    """The words a note is 'about': the topics line (author-chosen keywords) plus
    the body text, but not the structural front-matter keys."""
    fm, body, d = parse_frontmatter(text)
    words = []
    if "topics" in d:
        words.append(parse_tags(d["topics"]))
    words.append(re.findall(r"[a-zA-Z0-9]+", body.lower()))
    flat = []
    for w in words:
        flat.extend(w)
    return flat


def matches_tag(note_words, tag):
    """A tag matches when its words actually appear in the note.
    Single-word tag: the word must appear. Multi-word (hyphenated) tag: the full
    hyphenated phrase appears, OR a majority of its words appear. This keeps the
    pairing honest — we never attach a topic the note doesn't contain."""
    tag_words = tag.split("-")
    wordset = set(note_words)
    hits = sum(1 for w in tag_words if w in wordset)
    if len(tag_words) == 1:
        return hits >= 1
    # Multi-word tag: require the EXACT phrase, OR every component word present.
    # Requiring all words (not just a majority) stops a shared generic word
    # ("audio", "event", "system") from dragging an unrelated concept tag onto
    # a note that only mentions one of them.
    if tag in " ".join(note_words):
        return True
    return hits >= len(tag_words)


# --------------------------------------------------------------------------- #
# File IO helpers
# --------------------------------------------------------------------------- #
def read(root, rel):
    with open(os.path.join(root, rel), encoding="utf-8") as f:
        return f.read()


def write(root, rel, content):
    with open(os.path.join(root, rel), "w", encoding="utf-8") as f:
        f.write(content)


def exists(root, rel):
    return os.path.exists(os.path.join(root, rel))


# --------------------------------------------------------------------------- #
# Front matter
# --------------------------------------------------------------------------- #
def parse_frontmatter(text):
    text = text.replace("\r\n", "\n")
    m = FRONT_MATTER.match(text)
    if not m:
        return None, text, {}
    fm = m.group(1)
    body = text[m.end():]
    d = {}
    for line in fm.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        d[k.strip()] = v.strip()
    return fm, body, d


def tag_style(value):
    return "comma" if "," in value else "space"


def format_tags(tags, style):
    # Always emit comma-separated, double-quoted tags. This is the ONLY
    # style parse_tags() can read back losslessly: a bare tags line such as
    #   tags: [note geometry]
    # would otherwise be parsed by parse_tags() as the SINGLE token
    # "note geometry" (comma-only split), silently dropping "geometry" on the
    # next run. Comma-separated output keeps every emitted tag recoverable,
    # which is what makes re-reading and resetting the tags line idempotent.
    return "[" + ", ".join('"%s"' % t for t in tags) + "]"


def clean_tags(value):
    """Return a clean list of tags when value is in a standard, merge-safe
    format (all-quoted, or bare comma-separated). Return None when the line is
    in an unusual or mixed format (backticks, space-separated, etc.) that we
    must preserve verbatim so we never corrupt it."""
    v = value.strip()
    if "`" in v:
        return None
    if '"' in v or "'" in v:
        toks = [a or b for a, b in re.findall(r'"([^"]+)"|\'([^\']+)\'', value)]
        return toks if toks else None
    bare = re.findall(r"\[([^\]]*)\]", v)
    if bare and "," in bare[0]:
        toks = [p.strip() for p in bare[0].split(",") if p.strip()]
        return toks if toks else None
    return None


def set_tags_line(fm_text, tags):
    """Set the front-matter ``tags:`` line to exactly ``tags`` (idempotent).

    ``fm_text`` is the inner front-matter content WITHOUT the surrounding
    ``---`` delimiters -- that is exactly what ``parse_frontmatter`` returns,
    and the caller re-wraps the result with delimiters on output. So every
    match here runs against the delimiter-stripped body and every return value
    is delimiter-stripped too. Keeping both sides consistent is what makes
    apply() a pure, idempotent function of its input.

    Handles every realistic file shape without corrupting anything:

    * Empty front matter      -> return just the new tags line.
    * Existing tags line      -> replace it in place, keeping the file's own
      tag style (comma, quoted, or space-separated).
    * No tags line at all     -> append one after the first key.

    Because the output depends only on the input text and ``tags``, calling
    apply() twice is byte-for-byte stable (idempotent).
    """
    tags_line = "tags: " + format_tags(tags, "comma")

    # --- Case 1: no front matter content at all ---------------------------
    if not fm_text.strip():
        return tags_line

    # --- Case 2: replace an existing tags line in place -------------------
    # Match the WHOLE line (indent + `tags:` + value) and swap it out, so the
    # surrounding brackets / quotes are replaced too -- a value-anchored match
    # leaves a doubled `tags:` prefix behind.
    m = re.search(r"^([ \t]*)tags\s*:\s*(.*?)\s*$", fm_text, re.M)
    if m:
        indent = m.group(1)
        style = tag_style(m.group(2))
        new_line = "tags: " + format_tags(tags, style)
        return fm_text[:m.start()] + indent + new_line + fm_text[m.end():]

    # --- Case 3: no tags line -> append after the first key ---------------
    # Preserve the first key's indentation so the block stays valid YAML.
    km = re.search(r"^([ \t]*)[^\n]+", fm_text, re.M)
    if km:
        indent = km.group(1)
        nl = "tags: " + format_tags(tags, "comma")
        if indent:
            nl = indent + nl
        return fm_text[:km.end()] + "\n" + nl + fm_text[km.end():]

    return tags_line


def build_frontmatter(kind, tags, date=None, ftype=None):
    lines = ["---"]
    if kind == "xlog" and date:
        lines.append("date: %s" % date)
    if kind == "course" and ftype:
        lines.append("type: %s" % ftype)
    else:
        type_map = {"xlog": "xlog", "person": "person", "user_profile": "profile",
                    "comfort": "comfort-registry", "concept": "concept",
                    "root_note": "note"}
        lines.append("type: %s" % type_map.get(kind, "note"))
    lines.append("tags: " + format_tags(tags, "comma"))
    lines.append("---")
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Links
# --------------------------------------------------------------------------- #
# Path-style link: [[...|path]] or [[path]]. Every link this script EMITS is
# path-style (the writer only ever writes [[path|Label]]), so a path-style link
# in a file is one THIS SCRIPT wrote -- not a hand-written user link. Bare-title
# links ([[note-1]]) are the exception: they carry no "/", so they may be
# hand-written and are preserved.
PATH_LINK = re.compile(r"\[\[[^\]|\]\n]*\/[^[\]\n]*\]\]")


def clean_body(body, bmap, rel):
    """Strip every managed (path-style) [[link]] from the body, then resolve any
    remaining bare-title links to [[path|title]].

    This is the LINK analogue of the tag clean-slate: just as we never keep a
    stale managed tag, we never keep a stale managed link. Stripping the
    path-style links first means the link section below REGENERATES them from
    scratch, so the body becomes a PURE FUNCTION of the file content -- running
    apply() again changes nothing (idempotent), and corrupt/extra managed links
    (e.g. an injected [[...|bogus-link]]) are reset to canonical.

    Bare-title links (no "/" in the target) are preserved verbatim: they are
    the only form a user might hand-write, and resolving them here (instead of
    dropping them) keeps Test 5 -- no dangling bare-title links -- meaningful.
    """
    # 0) Strip the co-link wrapper block (if present) so we regenerate from scratch
    body = re.sub(
        r"\n*<!-- co-links:start -->.*?<!-- co-links:end -->\n*",
        '',
        body,
        flags=re.DOTALL
    )
    # 1) Drop every path-style link. These are all script-emitted (or injected);
    #    bare-title links have no "/" and are untouched by this pattern.
    body = PATH_LINK.sub("", body)
    # Collapse the blank lines left behind so a file with N managed links doesn't
    # accumulate N-1 trailing blank lines across runs (a different kind of drift).
    body = re.sub(r"\n[ \t]*(?:\n[ \t]*)+", "\n\n", body)
    # 2) NEW: Strip stray bare-title lines (the whole line, not just brackets).
    #    Corruption artifacts where a link title was emitted without brackets.
    #    A line is dropped ONLY when, after stripping whitespace, it exactly
    #    equals the basename stem of a vault file (e.g. "lesson_6-lu-decomposition",
    #    "template_spec", "Determinants", "COURSE-INDEX"). Case-sensitive exact
    #    match on the whole line -- prose that merely CONTAINS a title word is
    #    never touched. Bmap values are vault-relative paths; we compare against
    #    their stems (filename minus .md), which is what bare titles carry.
    title_stems = set()
    for _p in bmap.values():
        title_stems.add(os.path.splitext(os.path.basename(_p))[0])
    lines = body.split("\n")
    cleaned_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped and stripped in title_stems:
            continue  # Drop the whole stray line
        cleaned_lines.append(line)
    body = "\n".join(cleaned_lines)
    # 3) Resolve any surviving bare-title links to their canonical path form.
    def resolve(m):
        title = m.group(1).strip()
        if "/" in title:
            return m.group(0)
        dest = bmap.get(re.sub(r"[^a-z0-9]", "", title.lower()))
        if dest and dest != rel:
            return "[[%s|%s]]" % (dest, title)
        return m.group(0)
    body = BARE_LINK.sub(resolve, body)
    return body


def has_link_path(text, target_rel):
    """Idempotency guard: is this file already linked to target_rel?
    The writer emits path-style links ([[path|Label]]), so we must match those
    too — a bare-title check alone silently misses them and duplicates the link."""
    if re.search(r"\[\[" + re.escape(target_rel) + r"(?:\|[^]]*)?\]\]", text):
        return True
    base = os.path.basename(target_rel).replace(".md", "")
    return bool(re.search(r"\[\[" + re.escape(base) + r"(?:\|[^]]*)?\]\]", text))


def insert_co_links(new_text, link_lines):
    """Append co-tagging [[links]] at the BOTTOM of the body inside a visible wrapper.

    Wrapper uses XML-comment markers (invisible in Obsidian reading view but
    visible in source mode) so the boundary between hand-written content and
    co-linked section is obvious. Links are appended, not prepended, and the
    wrapper persists across runs (idempotent).

    Idempotency note: we always strip any existing wrapper before appending,
    so running this twice produces byte-identical output.
    """
    if not link_lines:
        return new_text

    wrapper_start = "<!-- co-links:start -->"
    wrapper_end = "<!-- co-links:end -->"

    # Split front matter from body
    m = FRONT_MATTER.match(new_text)
    if m:
        fm = new_text[:m.end()]
        body = new_text[m.end():].lstrip("\n")
    else:
        fm = ""
        body = new_text.lstrip("\n")

    # Strip existing wrapper if present (clean slate)
    body = re.sub(
        r"\n*" + re.escape(wrapper_start) + r".*?" + re.escape(wrapper_end) + r"\n*",
        '',
        body,
        flags=re.DOTALL
    ).rstrip()

    # Build new wrapper block
    link_block = "\n".join(link_lines)
    wrapper = "\n\n%s\n%s\n%s" % (wrapper_start, link_block, wrapper_end)

    # Append at bottom
    return fm + "\n\n" + body + wrapper + "\n"


def basename_map(root):
    m = {}
    for rel in iter_md_files(root):
        key = re.sub(r"[^a-z0-9]", "", os.path.splitext(os.path.basename(rel))[0].lower())
        if key and key not in m:
            m[key] = rel
    return m


def module_overview(root, course, module):
    if module is None:
        return None
    keywords = ["overview", "module-index", "course-index", "index", "summary", "guide", "syllabus"]
    prefix = "courses/%s/%s/" % (course, module)
    best = None
    for rel in iter_md_files(root):
        if not rel.lower().startswith(prefix):
            continue
        rank = sum(k in os.path.basename(rel).lower() for k in keywords)
        if rank > 0:
            if best is None or rank > best[0] or (rank == best[0] and rel < best[1]):
                best = (rank, rel)
    if best:
        return best[1]
    notes_dir = os.path.join(root, "courses", course, module, "notes")
    if os.path.isdir(notes_dir):
        for fn in sorted(os.listdir(notes_dir)):
            if fn.lower().endswith(".md"):
                return "courses/%s/%s/notes/%s" % (course, module, fn)
    mod_dir = os.path.join(root, "courses", course, module)
    if os.path.isdir(mod_dir):
        for fn in sorted(os.listdir(mod_dir)):
            if fn.lower().endswith(".md"):
                return "courses/%s/%s/%s" % (course, module, fn)
    return None


def matching_problem(root, course, module, lesson_base):
    if module is None:
        return None
    num = re.search(r"\d+", lesson_base)
    if not num:
        return None
    prob_dir = os.path.join(root, "courses", course, module, "problems")
    if not os.path.isdir(prob_dir):
        return None
    for fn in sorted(os.listdir(prob_dir)):
        if not fn.lower().endswith(".md"):
            continue
        # Problem files without digits (e.g. "final-exam-review.md") can never
        # match a numbered lesson; .group() on a failed search is a crash, not a
        # match. Skip them explicitly.
        stem = re.search(r"\d+", os.path.splitext(fn)[0])
        if stem is None:
            continue
        if stem.group() == num.group():
            return "courses/%s/%s/problems/%s" % (course, module, fn)
    return None


def lesson_number(base):
    m = re.search(r"\d+", base)
    return m.group() if m else None


# --------------------------------------------------------------------------- #
# Per-file processing
# --------------------------------------------------------------------------- #
def process(root, rel, course, module, ftype, bmap, vocab, course_tags, other_tags):
    try:
        text = read(root, rel)
    except OSError:
        return None
    fm, body, d = parse_frontmatter(text)
    kind = classify(rel)[0]
    changed = {"path": rel, "tags_added": False, "links_added": 0, "links": [], "fm_fixed": False, "content_tags": []}

    # ---- TAGS ----------------------------------------------------------- #
    # structural (path) tags, always correct
    struct = structural_tags(rel, kind, course, module, ftype)

    # content tags (topic match against the vault's own vocabulary).
    # A course note matches only against ITS OWN course's tag set plus the
    # course-agnostic pool. This prevents a note from picking up another
    # course's topic tags.
    # POOL = the whole vocabulary MINUS course-code/module tokens (cs360,
    # cs360_module-1, module-2, ...). The whole-vocab pool is what lets an
    # xlog day file match course topic tags (android, threads, ...) and get
    # co-linked to what it talks about; the code/module exclusion keeps the
    # "another course's concepts" leak closed (a CS360 lesson never matches
    # a mat350-only tag). Bug fixed 2026-12-09: the pool was other_tags
    # (non-course files only, 4 tags), which starved xlog files of content
    # tags -- strip-first then wiped their co-links and regenerated none.
    vocab_pool = VOCAB_POOL
    # Comfort Index keeps its own manual links/tags only — never content-tag or
    # co-link it. Every OTHER file (xlog, person, profile, concept, course, root
    # note) is content-tagged from its own body so co-tagging can wire it to
    # everything it is actually about, no matter which folder it sits in.
    if kind == "comfort":
        content_tags = []
    else:
        if kind == "course" and course:
            pool = set(course_tags.get(course.lower(), set())) | vocab_pool
        else:
            pool = vocab_pool
        # Signal from PROSE ONLY: strip managed link lines before content_signal.
        # Run 1 emits co-link labels ([[Lesson_1|Lesson_1]], dates, titles) into
        # the body; word-bagging those made run 2's tags a function of run 1's
        # output (fanout rankings shifted -> per-file link churn, not a fixed
        # point). Excluding managed links keeps tags a pure function of the
        # note's actual writing, so apply() is idempotent by construction.
        signal_src = re.sub(r"\[\[[^\]\n]+\]\]", " ", text)
        note_words = content_signal(signal_src)
        content_tags = [t for t in sorted(pool) if matches_tag(note_words, t)]
        # Never let a stop-word / trivial tag become a content tag or drive
        # co-tagging — even though the vocabulary may contain them (they can
        # appear in some file's tags line). This keeps apply() clean-slate.
        content_tags = [t for t in content_tags if t.lower() not in STOP_WORDS]

    new_fm = None
    if fm is None:
        # no front matter at all -> build a minimal block. Build the block here
        # but keep it OUT of `body`: the link section below PREPENDS links to
        # body, so a front-matter block already in body would get pushed past
        # those links and end up mid-file. The next run's anchored
        # parse_frontmatter (re.match at column 0) would then miss it and
        # append a SECOND block -- the exact idempotency drift we're fixing.
        # Instead we assemble the block leading, after all link manipulation,
        # so it always lands in the canonical position.
        if kind == "xlog":
            m = re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(rel))
            date = m.group(1) if m else None
            tags = ["xlog"]
        else:
            date = None
            tags = struct + content_tags
        new_fm = build_frontmatter(kind, tags, date, ftype)
        body = body.lstrip("\n")
        changed["tags_added"] = True
        changed["fm_fixed"] = True
    else:
        # Clean-slate recompute of the tags line. Replace whatever is currently
        # there with exactly struct + content_tags so stale or stop-word tags
        # (e.g. a leftover 'study'/'problem' already on the line) never survive
        # a second run. set_tags_line preserves the file's own tag style and
        # handles files that had no tags line at all. This is what makes
        # apply() a pure function of input (idempotent).
        new_tags = struct + content_tags
        fm = set_tags_line(fm, new_tags)
        changed["tags_added"] = True

    # ---- LINKS ---------------------------------------------------------- #
    # Clean-slate the body's managed links first (analogous to the tag clean-slate):
    # strip every path-style link this script emits, then resolve any surviving
    # bare-title links. After this `body` carries NO managed links, so the section
    # below regenerates them from scratch -- the link set is a pure function of
    # input (idempotent) and corrupt/injected links never survive.
    if kind != "comfort":
        body = clean_body(body, bmap, rel)

    if kind == "course":
        target = module_overview(root, course, module)
        if target and target != rel and exists(root, target) and not has_link_path(body, target):
            name = os.path.basename(target).replace(".md", "").replace("_", " ").strip()
            body = "[[%s|%s]]\n\n%s" % (target, name, body.lstrip("\n"))
            changed["links"].append("[[%s|%s]]" % (target, name))
            changed["links_added"] += 1
        if ftype == "lessons" and module:
            base = os.path.basename(rel).replace(".md", "")
            prob = matching_problem(root, course, module, base)
            if prob and exists(root, prob) and not has_link_path(body, prob):
                name = os.path.basename(prob).replace(".md", "")
                body = "[[%s|%s]]\n\n%s" % (prob, name, body.lstrip("\n"))
                changed["links"].append("[[%s|%s]]" % (prob, name))
                changed["links_added"] += 1

    # Bare-title links were already resolved inside clean_body() (for non-comfort
    # files) or are hand-written/foreign (comfort files, which we never touch).
    # `body` now holds the final link set; keep it in `new_body` so BOTH branches
    # below assemble output identically.
    new_body = body

    changed["content_tags"] = content_tags
    # UNIFIED ASSEMBLY: every branch emits `fm_block + "\n---\n\n" + new_body`,
    # so a file that had no front matter and one that did produce byte-identical
    # output. `new_body` (with links already prepended) always sits right after
    # the closing `---`, separated by exactly one blank line; insert_co_links()
    # then prepends the co-link block to this same body shape, so f(f(x)) == f(x).
    if new_fm is not None:
        changed["new_text"] = new_fm + "\n\n" + new_body.lstrip("\n")
    else:
        changed["new_text"] = "---\n" + fm + "\n---\n\n" + new_body.lstrip("\n")
    return changed


def main():
    global DRY
    args = sys.argv[1:]
    DRY = "--dry-run" in args

    def flag_value(name):
        out = []
        i = 0
        while i < len(args) - 1:
            if args[i] == name:
                out.append(args[i + 1])
                i += 2
            else:
                i += 1
        return out

    include_subs = flag_value("--include")
    exclude_subs = flag_value("--exclude")
    global INTENSITY_LEVEL
    _int = flag_value("--intensity")
    INTENSITY_LEVEL = _int[0] if _int and _int[0] in INTENSITY else DEFAULT_INTENSITY
    _cfg = INTENSITY[INTENSITY_LEVEL]

    positional = [a for a in args if not a.startswith("-")]
    root = find_vault_root(explicit=positional[0] if positional else None)
    if not root:
        print("Could not find a vault root (no 'courses/'/'xlog/'/'profiles/'/'concepts/'). "
              "Pass the path explicitly.", file=sys.stderr)
        sys.exit(1)

    print("Vault root: %s\n" % root)
    bmap = basename_map(root)
    global VOCAB_POOL
    vocab, course_tags, other_tags = build_vocabulary(root)
    # VOCAB_POOL: every vocabulary tag EXCEPT course-code/module tokens.
    VOCAB_POOL = {t for t in vocab if not CODE_TOKEN_RE.match(t)}
    print("Content vocabulary: %d tags across the vault\n" % len(vocab))

    def in_scope(rel):
        """--include/--exclude filter on the file's relative path."""
        for inc in include_subs:
            if inc not in rel:
                return False
        for exc in exclude_subs:
            if exc in rel:
                return False
        return True

    results = []
    for rel in sorted(iter_md_files(root)):
        if not in_scope(rel):
            continue
        kind, course, module, ftype = classify(rel)
        # Comfort Index is sacred: never read, tagged, linked, or written. This
        # guarantees it stays byte-identical no matter what CRLF/LF shape the
        # file has, and it is kept out of the co-tagging web entirely (it never
        # appears in tag_to_files below).
        if kind == "comfort":
            continue
        res = process(root, rel, course, module, ftype, bmap, vocab, course_tags, other_tags)
        if res:
            results.append(res)

    # Co-tagging links: wire every file to every other file that shares a
    # content tag (concept/topic). This is what makes xlog / person / concept
    # notes connect to the courses and to each other — by what they are actually
    # about, not by which folder they live in. Comfort Index is skipped (its
    # content_tags stay []). Idempotent: has_link_path blocks re-adding links.
    #
    # Build tag_to_files from each file's FINAL content_tags (after process()
    # may have added tags like 'algebra'/'geometry'), so the link map is a pure
    # function of the input vault and one pass yields the complete, stable result.
    tag_to_files = {}
    for r in results:
        for t in r.get("content_tags") or []:
            tag_to_files.setdefault(t, []).append(r["path"])

    _cfg = INTENSITY[INTENSITY_LEVEL]
    _fanout, _min_strength = _cfg["fanout"], _cfg["min_strength"]
    for r in results:
        ct = r.get("content_tags")
        if not ct:
            continue
        # strength = how many files (INCLUDING this one) carry the tag;
        # min_strength gates weak single-file tags so low/medium stays sparse.
        # Counting the file itself keeps the gate a pure function of the
        # input vault: excluding it made a 2-file tag collapse to strength 1
        # and drop targets between runs (the +3-link idempotency break).
        targets = set()
        for t in ct:
            if len(tag_to_files.get(t, [])) < _min_strength:
                continue
            for other in tag_to_files.get(t, []):
                if other != r["path"]:
                    targets.add(other)
        # fanout cap: keep the strongest targets (most shared tags), tie-break
        # by path so output is deterministic.
        if len(targets) > _fanout:
            scored = sorted(
                targets,
                key=lambda tgt: (-sum(1 for t in ct if tgt in tag_to_files.get(t, [])), tgt),
            )
            targets = set(scored[:_fanout])
        link_lines = []
        for tgt in sorted(targets):
            if has_link_path(r["new_text"], tgt):
                continue
            name = os.path.basename(tgt).replace(".md", "")
            link_lines.append("[[%s|%s]]" % (tgt, name))
        if link_lines:
            r["new_text"] = insert_co_links(r["new_text"], link_lines)
            r["links_added"] += len(link_lines)
            r["links"].extend(link_lines)

    n_tags = sum(1 for r in results if r["tags_added"])
    n_links = sum(r["links_added"] for r in results)
    print("Files processed: %d" % len(results))
    print("Files newly tagged: %d" % n_tags)
    print("Links added/resolved: %d" % n_links)
    print()
    for r in sorted(results, key=lambda x: x["path"]):
        if not (r["tags_added"] or r["links_added"] or r["fm_fixed"]):
            continue
        print("  %s" % r["path"])
        if r["tags_added"]:
            print("    + tags" + (" (+ front-matter block)" if r["fm_fixed"] else ""))
        for l in r["links"]:
            print("    + link: %s" % l)

    if not DRY:
        for r in results:
            if r["tags_added"] or r["links_added"] or r["fm_fixed"]:
                write(root, r["path"], r["new_text"])
        print("\n[%s] Done." % ("DRY-RUN" if DRY else "APPLIED"))


if __name__ == "__main__":
    main()
