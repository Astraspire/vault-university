#!/usr/bin/env python3
"""
Test suite for vault-linking/scripts/link_notes.py

Tests exercise the script as a real subprocess (no mocks) against a throwaway
vault copy, so they assert on actual file changes, not on mock behavior.
"""
import os
import shutil
import subprocess
import sys
import tempfile

SCRIPT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "skills", "vault-linking", "scripts", "link_notes.py",
)

# A tiny but representative vault: two lessons sharing a content tag, plus an
# xlog that references them, so co-tagging has something to wire.
SAMPLE_VAULT = """\
courses/MAT225/module-1/lessons/lesson1.md
courses/MAT225/module-1/lessons/lesson2.md
courses/MAT225/module-1/problems/problem1.md
xlog/2026/11/2026-11-04.md
"""

LESSON1 = """\
---
type: lesson
tags: [mat225]
---
[[module-1/notes/overview.md|overview]]

# Lesson 1

Limits and continuity. This note is about limits and continuity and
the epsilon-delta definition of a limit.
"""

LESSON2 = """\
---
type: lesson
tags: [mat225]
---

# Lesson 2

More about limits, continuity, and evaluating limits numerically.
"""

PROBLEM1 = """\
---
type: problem
tags: [mat225]
---

# Problem 1

Evaluate the limit using continuity.
"""

XLOG = """\
---
type: xlog
tags: [xlog, mat225]
---

# 2026-11-04

Studied limits and continuity. [[courses/MAT225/module-1/lessons/lesson1.md|lesson1]]
"""


def make_vault(root):
    os.makedirs(os.path.join(root, "courses", "MAT225", "module-1", "lessons"))
    os.makedirs(os.path.join(root, "courses", "MAT225", "module-1", "problems"))
    os.makedirs(os.path.join(root, "xlog", "2026", "11"))
    def w(rel, content):
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(content)
    w("courses/MAT225/module-1/lessons/lesson1.md", LESSON1)
    w("courses/MAT225/module-1/lessons/lesson2.md", LESSON2)
    w("courses/MAT225/module-1/problems/problem1.md", PROBLEM1)
    w("xlog/2026/11/2026-11-04.md", XLOG)


def count_links(vault):
    """Count lines that are co-link [[...]] entries."""
    total = 0
    for dp, _, fs in os.walk(vault):
        for fn in fs:
            if fn.endswith(".md"):
                with open(os.path.join(dp, fn), encoding="utf-8") as f:
                    total += sum(1 for line in f if line.startswith("[["))
    return total


def run_script(vault):
    proc = subprocess.run(
        [sys.executable, SCRIPT, vault],
        capture_output=True, text=True,
    )
    return proc


def test_second_apply_is_idempotent():
    """A second run of link_notes.py must add zero links.

    This is the core bug: the base script runs the co-tagging wiring loop
    twice, so the second application re-adds ~25k duplicate links.
    """
    tmp = tempfile.mkdtemp(prefix="vault-link-test-")
    try:
        make_vault(tmp)
        first = run_script(tmp)
        assert first.returncode == 0, first.stderr
        n1 = count_links(tmp)
        assert n1 > 0, "first run should have added links"

        second = run_script(tmp)
        assert second.returncode == 0, second.stderr
        n2 = count_links(tmp)

        # THE ASSERTION: idempotent means the second run adds nothing.
        assert n2 == n1, (
            f"NOT IDEMPOTENT: run1={n1} links, run2={n2} links "
            f"(+{n2 - n1} duplicate links added on 2nd apply)"
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    test_second_apply_is_idempotent()
    print("PASS: second apply is idempotent")
