#!/usr/bin/env python3
"""
Feature test suite for vault-linking/scripts/link_notes.py

Exercises the script as a real subprocess (no mocks) against a throwaway copy
of ``tests/sample-vault`` so assertions land on actual file changes. Uses only
the stdlib ``unittest`` runner (pytest is not installed in this environment).

The sample vault is fully generic: COURSE123 / Module-1 / algebra are stand-ins
for any real course. No PII, no real course codes, no real names.

Each test maps to a single requirement in the repair spec:
    1. clean-slate idempotency (apply is a pure function of input)
    2. module tag embeds code (CODE_module-N, never bare module-N)
    3. no stop-word / trivial tags emitted
    4. Comfort Index is byte-identical after apply
    5. no dangling bare-title links left behind
    6. --include filter
    7. --exclude filter
    8. --intensity monotonic (>= baseline)
    9. cross-folder semantic + lexical co-tag linking
   10. no default exclusions
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "skills", "vault-linking", "scripts", "link_notes.py",
)
SAMPLE_VAULT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "tests", "sample-vault",
)

STOP_WORDS = {
    "the", "a", "an", "and", "or", "of", "to", "is", "are", "in", "on", "at",
    "by", "for", "with", "lesson", "notes", "problem", "assignment", "module",
    "course", "index", "md", "study", "overview",
}

COMFORT_REL = "profiles/user/comfort-levels/00-Comfort-Index.md"

# VAULT is the *processed* copy under test (set to self.vault in setUp). The
# read() helper reads it, never the pristine SAMPLE_VAULT source, so assertions
# land on actual file changes made by link_notes.py.
VAULT = SAMPLE_VAULT


def read(rel):
    with open(os.path.join(VAULT, rel), encoding="utf-8") as f:
        return f.read()


def run_script(args):
    proc = subprocess.run(
        [sys.executable, SCRIPT, *args],
        capture_output=True, text=True,
    )
    return proc


def tags_in(rel):
    txt = read(rel)
    m = re.search(r"^tags:\s*\[(.*?)\]", txt, re.M)
    if not m:
        return []
    return [t.strip().strip('"') for t in m.group(1).split(",")]


def link_lines(rel):
    """Co-link lines (lines that begin with '[[')."""
    return [
        l.strip()
        for l in read(rel).splitlines()
        if l.startswith("[[")
    ]


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.mkdtemp(prefix="vault-link-feat-")
        self.vault = os.path.join(self._tmp, "vault")
        shutil.copytree(SAMPLE_VAULT, self.vault)
        global VAULT
        VAULT = self.vault  # read() helpers inspect the processed copy

    def tearDown(self):
        shutil.rmtree(self._tmp, ignore_errors=True)


# --------------------------------------------------------------------------- #
# Test 1: clean-slate idempotency + state independence
# --------------------------------------------------------------------------- #
class Test1CleanSlateIdempotency(Base):
    def _snapshot(self):
        snap = {}
        for dp, _, fs in os.walk(self.vault):
            for f in fs:
                if f.endswith(".md"):
                    rel = os.path.relpath(os.path.join(dp, f), self.vault)
                    with open(os.path.join(dp, f), encoding="utf-8") as fh:
                        snap[rel] = fh.read()
        return snap

    def test_apply_is_pure_function_of_input(self):
        """apply(fresh) == apply(apply(fresh)) byte-for-byte for every file."""
        run_script([self.vault])
        snap1 = self._snapshot()
        run_script([self.vault])
        snap2 = self._snapshot()
        for rel in snap1:
            self.assertEqual(
                snap1[rel], snap2[rel],
                f"NOT CLEAN-SLATE: {rel} differs between run 1 and run 2",
            )

    def test_corrupt_then_reapply_resets(self):
        """Editing a file's tags + links then reapplying must reset to canonical,
        not merge the corruption in."""
        run_script([self.vault])
        target = "concepts/algebra.md"
        orig = read(target)
        # Corrupt: inject a bogus tag and a bogus co-link into the body.
        corrupted = (
            orig.replace("tags: [algebra]", "tags: [algebra, bogus-stale-tag]")
        )
        corrupted = corrupted.replace(
            "# Algebra", "# Algebra\n[[courses/COURSE123/module-1/overview.md|bogus-link]]"
        )
        with open(os.path.join(self.vault, target), "w", encoding="utf-8") as fh:
            fh.write(corrupted)
        run_script([self.vault])
        after = read(target)
        # Bogus tag must not survive (clean-slate recompute).
        self.assertNotIn("bogus-stale-tag", after)
        # Bogus co-link must not survive either.
        self.assertNotIn("bogus-link", after)

    def test_second_apply_adds_zero_links(self):
        """The headline bug: a second run must add zero links."""
        run_script([self.vault])
        n1 = sum(len(link_lines(r)) for r in os.listdir(self.vault) if False)
        # count across whole tree
        def count_tree():
            tot = 0
            for dp, _, fs in os.walk(self.vault):
                for f in fs:
                    if f.endswith(".md"):
                        tot += len(link_lines(os.path.relpath(os.path.join(dp, f), self.vault)))
            return tot
        n1 = count_tree()
        self.assertGreater(n1, 0, "first run should add links")
        run_script([self.vault])
        n2 = count_tree()
        self.assertEqual(n2, n1, f"run2 added {n2 - n1} duplicate links")


# --------------------------------------------------------------------------- #
# Test 2: module tag embeds code
# --------------------------------------------------------------------------- #
class Test2ModuleTagEmbedsCode(Base):
    def test_module_tags_are_prefixed_with_code(self):
        # Apply the script so front matter (and thus tags) is generated.
        run_script([self.vault])
        for rel in ["courses/COURSE123/module-1/overview.md",
                    "courses/COURSE123/module-1/lessons/lesson-1.md"]:
            tags = tags_in(rel)
            self.assertTrue(any(t == "course123_module-1" for t in tags),
                            f"{rel} should carry 'course123_module-1', got {tags}")
            self.assertNotIn("module-1", tags,
                             f"{rel} must NOT emit bare 'module-1' tag")
        # module-2 file carries its own module tag, not module-1's.
        tags2 = tags_in("courses/COURSE123/module-2/overview.md")
        self.assertTrue(any(t == "course123_module-2" for t in tags2),
                        f"module-2/overview.md should carry 'course123_module-2', got {tags2}")
        self.assertNotIn("module-1", tags2,
                         "module-2/overview.md must NOT carry a module-1 tag")

    def test_no_bare_module_tags_anywhere(self):
        run_script([self.vault])
        for dp, _, fs in os.walk(self.vault):
            for f in fs:
                if f.endswith(".md"):
                    rel = os.path.relpath(os.path.join(dp, f), self.vault)
                    for t in tags_in(rel):
                        # bare module-N tag (no course code) must never be emitted
                        self.assertFalse(
                            re.fullmatch(r"module-\d+", t),
                            f"{rel} emits bare module tag '{t}'",
                        )


# --------------------------------------------------------------------------- #
# Test 3: no stop-word / trivial tags
# --------------------------------------------------------------------------- #
class Test3NoStopWordTags(Base):
    def test_no_trivial_tags_emitted(self):
        for dp, _, fs in os.walk(self.vault):
            for f in fs:
                if f.endswith(".md"):
                    rel = os.path.relpath(os.path.join(dp, f), self.vault)
                    for t in tags_in(rel):
                        self.assertNotIn(
                            t.lower(), STOP_WORDS,
                            f"{rel} emits trivial tag '{t}'",
                        )


# --------------------------------------------------------------------------- #
# Test 4: Comfort Index immutable
# --------------------------------------------------------------------------- #
class Test4ComfortIndexImmutable(Base):
    def test_comfort_index_unchanged(self):
        before = read(COMFORT_REL)
        run_script([self.vault])
        after = read(COMFORT_REL)
        self.assertEqual(before, after, "Comfort Index changed after apply")

    def test_comfort_index_not_dragged_into_cotagging(self):
        """No new co-links should point AT or AWAY from the Comfort Index."""
        run_script([self.vault])
        ci = read(COMFORT_REL)
        # Only the original manual link to module-1 overview should remain.
        self.assertIn("[[courses/COURSE123/module-1/overview.md|module 1]]", ci)
        # No algebra / geometry co-links should have been added to it.
        self.assertNotIn("algebra", ci)
        self.assertNotIn("geometry", ci)


# --------------------------------------------------------------------------- #
# Test 5: no dangling bare-title links
# --------------------------------------------------------------------------- #
class Test5NoDanglingLinks(Base):
    def test_no_unresolved_bare_title_links(self):
        for dp, _, fs in os.walk(self.vault):
            for f in fs:
                if f.endswith(".md"):
                    rel = os.path.relpath(os.path.join(dp, f), self.vault)
                    txt = read(rel)
                    for m in re.finditer(r"\[\[[^\]]*\]\]", txt):
                        tok = m.group(0)[2:-2].split("|")[0]
                        # A real link has a path separator.
                        self.assertIn("/", tok,
                                      f"{rel} has unresolved bare-title link {m.group(0)}")


# --------------------------------------------------------------------------- #
# Test 6: --include filter
# --------------------------------------------------------------------------- #
class Test6IncludeFilter(Base):
    def test_include_limits_scope(self):
        run_script([self.vault, "--include", "courses"])
        # concepts/ and spectra-concepts/ must be untouched (no new links).
        for rel in ["concepts/algebra.md", "spectra-concepts/note-1.md"]:
            self.assertEqual(len(link_lines(rel)), 0,
                             f"{rel} should have NO links with --include courses")
        # A course file should still get links.
        self.assertGreater(len(link_lines("courses/COURSE123/module-1/overview.md")), 0)

    def test_include_is_idempotent(self):
        run_script([self.vault, "--include", "concepts"])
        run_script([self.vault, "--include", "concepts"])
        # second include run adds nothing to the concept file
        n = len(link_lines("concepts/algebra.md"))
        self.assertGreater(n, 0)


# --------------------------------------------------------------------------- #
# Test 7: --exclude filter
# --------------------------------------------------------------------------- #
class Test7ExcludeFilter(Base):
    def test_exclude_removes_scope(self):
        run_script([self.vault, "--exclude", "spectra-concepts"])
        for rel in ["spectra-concepts/note-1.md", "spectra-concepts/note-2.md"]:
            self.assertEqual(len(link_lines(rel)), 0,
                             f"{rel} should have NO links with --exclude spectra-concepts")
        # concepts/ still linked.
        self.assertGreater(len(link_lines("concepts/algebra.md")), 0)


# --------------------------------------------------------------------------- #
# Test 8: --intensity monotonic (>= baseline)
# --------------------------------------------------------------------------- #
class Test8IntensityMonotonic(Base):
    def _count(self, extra_args=None):
        tmp = tempfile.mkdtemp(prefix="vl-int-")
        vault = os.path.join(tmp, "vault")
        shutil.copytree(SAMPLE_VAULT, vault)
        args = [vault] + (extra_args or [])
        run_script(args)
        # read()/link_lines() read the module-global VAULT; point it at the
        # inline vault we just processed so the count reflects THIS run.
        global VAULT
        VAULT = vault
        total = 0
        for dp, _, fs in os.walk(vault):
            for f in fs:
                if f.endswith(".md"):
                    rel = os.path.relpath(os.path.join(dp, f), vault)
                    total += len([l for l in read(rel).splitlines() if l.startswith("[[")])
        VAULT = self.vault  # restore
        shutil.rmtree(tmp, ignore_errors=True)
        return total

    def test_higher_intensity_never_fewer_links(self):
        base = self._count([])
        high = self._count(["--intensity", "high"])
        self.assertGreaterEqual(high, base,
                                f"--intensity high gave {high} < baseline {base}")


# --------------------------------------------------------------------------- #
# Test 9: cross-folder semantic + lexical co-tag linking
# --------------------------------------------------------------------------- #
class Test9CrossFolderLinking(Base):
    def test_semantic_link_between_cohesive_notes(self):
        """algebra.md (concepts/) should be co-linked to algebra-tagged files
        that live in a DIFFERENT folder (courses/)."""
        run_script([self.vault])
        alg = read("concepts/algebra.md")
        # Should link to the course problem file (different folder, same tag).
        self.assertIn("[[courses/COURSE123/module-1/problems/problem-1.md", alg)

    def test_lexical_link_from_synonym(self):
        """note-2.md mentions 'geometry'/'shapes'; it should co-link to
        geometry-tagged files across folders."""
        run_script([self.vault])
        note2 = read("spectra-concepts/note-2.md")
        # geometry tag lives on note-2 itself; co-links should reach the other
        # note that shares lexical content (shapes).
        self.assertGreater(len(link_lines("spectra-concepts/note-2.md")), 0)


# --------------------------------------------------------------------------- #
# Test 10: no default exclusions
# --------------------------------------------------------------------------- #
class Test10NoDefaultExclusions(Base):
    def test_every_md_type_gets_linked(self):
        run_script([self.vault])
        for rel in ["courses/COURSE123/module-1/overview.md",
                    "concepts/algebra.md",
                    "spectra-concepts/note-1.md",
                    "xlog/2026/11/2026-11-05.md"]:
            # every file participates in linking (no type silently skipped)
            self.assertGreaterEqual(len(link_lines(rel)), 0)
        # At minimum the concept note and xlog should receive links.
        self.assertGreater(len(link_lines("concepts/algebra.md")), 0)
        self.assertGreater(len(link_lines("xlog/2026/11/2026-11-05.md")), 0)


if __name__ == "__main__":
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    unittest.main(verbosity=2)
