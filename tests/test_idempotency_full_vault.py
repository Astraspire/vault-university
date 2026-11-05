#!/usr/bin/env python3
"""
Test: link_notes.py must be idempotent on a real-sized vault.

This is the RED test for the duplication bug. It copies the actual vault,
runs link_notes.py twice, and asserts that the second run adds zero new
[[wikilink]] lines.

On the buggy base the co-tagging block runs twice, so a single apply explodes
the link count (316 -> ~66,741 on the real vault). The test FAILS there.
After removing the duplicate block it PASSES.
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


def count_links(vault):
    """Count lines that begin with a [[wikilink]]."""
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
    # The real vault lives one level up from the SPECTRA-FOLDER tree.
    real_vault = "/home/user/SPECTRA-FOLDER/continuity-mds/vault"
    assert os.path.isdir(real_vault), "real vault not found; adjust real_vault"

    tmp = tempfile.mkdtemp(prefix="vault-link-full-")
    try:
        shutil.copytree(real_vault, tmp, dirs_exist_ok=True)
        # Ignore any .git / .obsidian cruft for link counting.

        first = run_script(tmp)
        assert first.returncode == 0, first.stderr
        n1 = count_links(tmp)
        assert n1 > 0, "first run should have produced links"

        second = run_script(tmp)
        assert second.returncode == 0, second.stderr
        n2 = count_links(tmp)

        assert n2 == n1, (
            f"NOT IDEMPOTENT: run1={n1} [[ lines, run2={n2} [[ lines "
            f"(+{n2 - n1} duplicate links added on 2nd apply)"
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    test_second_apply_is_idempotent()
    print("PASS: second apply is idempotent")
