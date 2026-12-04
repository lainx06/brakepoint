#!/usr/bin/env python3
"""T-17 step 2b (NEXT 93 item 2; R363 on Q-S2-1): docs/trace-format.md's 2D section gains one sentence, added to the
ruled text of R362 item 11, and nothing else changes. Throwaway evidence code, stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-17/step2/doc_sentence.py [--planted]

Reads both documents at eefcd69 (step 2's commit) from git's objects and from the working tree, and prints SAME when
docs/trace-format.md equals eefcd69's with SENTENCE's lines inserted right after ANCHOR (the last line of the CONTACT
block's last bullet, which must occur once) and docs/scenario-format.md equals eefcd69's; else DIFFERENT with the
first differing line. Each added line must be at most 120 characters. Last line DOC=PASS|FAIL; exit 0 PASS, 1 FAIL.
--planted: four planted copies of the new text (the sentence left out, a word of it changed, it one line early, an
old line changed elsewhere) must each be DIFFERENT; last line PLANTED=PASS|FAIL."""

import subprocess
import sys
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
OLD_AT = "eefcd69"
TRACE = "docs/trace-format.md"
SCEN = "docs/scenario-format.md"
ANCHOR = "  it, since the robot is held still but the person can appear on it."
SENTENCE = [
    "- A 2D run given no full-scan records (simd always keeps them) prints no CONTACT line, since the robot's y and "
    "heading",
    "  at a tick are kept only there; its contact tick stays in TRACE's `contact` field and SUMMARY's `contact`, and "
    "the run",
    "  ends incomplete (`complete=0`, rc 3), every tick lost (R363).",
]


def old(path):
    p = subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (OLD_AT, path)], capture_output=True, timeout=60,
                       env={"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}, stdin=subprocess.DEVNULL)
    if p.returncode != 0:
        raise SystemExit("doc_sentence: git show %s:%s failed" % (OLD_AT, path))
    return p.stdout.decode("utf-8")


def new(path):
    with open(os.path.join(REPO, path), encoding="utf-8") as f:
        return f.read()


def expected(old_text):
    lines = old_text.split("\n")
    if lines.count(ANCHOR) != 1:
        raise SystemExit("doc_sentence: the anchor line occurs %d times in %s's %s" % (lines.count(ANCHOR), OLD_AT,
                                                                                    TRACE))
    i = lines.index(ANCHOR) + 1
    return "\n".join(lines[:i] + SENTENCE + lines[i:])


def compare(name, got, want):
    if got == want:
        print("%s: SAME" % name)
        return True
    a, b = got.split("\n"), want.split("\n")
    i = next((j for j in range(min(len(a), len(b))) if a[j] != b[j]), min(len(a), len(b)))
    print("%s: DIFFERENT at line %d: %r, expected %r" % (name, i + 1, a[i][:80] if i < len(a) else None,
                                                        b[i][:80] if i < len(b) else None))
    return False


def main(argv):
    if argv not in ([], ["--planted"]):
        print(__doc__, file=sys.stderr)
        return 2
    want = expected(old(TRACE))
    long_lines = [l for l in SENTENCE if len(l) > 120]
    print("doc_sentence: %s at %s, %d lines; the sentence %d lines (%s), over 120 characters: %d" % (
        TRACE, OLD_AT, old(TRACE).count("\n"), len(SENTENCE), " ".join(str(len(l)) for l in SENTENCE),
        len(long_lines)))
    if argv == ["--planted"]:
        lines = want.split("\n")
        at = lines.index(SENTENCE[0])
        plants = {
            "left-out": old(TRACE),
            "word": want.replace("prints no CONTACT line", "prints no CONTACT lines"),
            "early": "\n".join(lines[:at - 1] + SENTENCE + [lines[at - 1]] + lines[at + len(SENTENCE):]),
            "old-line": want.replace("A run has at most 17.", "A run has at most 16."),
        }
        seen = 0
        for tag, text in plants.items():
            if text == want:
                print("planted %s: its change did not apply" % tag)
                continue
            seen += not compare("planted %s" % tag, text, want)
        print("PLANTED=%s %d of %d seen" % ("PASS" if seen == len(plants) else "FAIL", seen, len(plants)))
        return 0 if seen == len(plants) else 1
    ok = compare(TRACE, new(TRACE), want) & compare(SCEN, new(SCEN), old(SCEN)) & (not long_lines)
    print("DOC=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
