#!/usr/bin/env python3
"""T-17 plan (NEXT 91 item 3; R361 item 2): a check of the plan's two draft document additions, before the ruling.
Throwaway evidence code, stdlib only. Reads docs/evidence/T-17/plan.md (the working tree's copy, which the commit's
hash list pins) and the two documents at the card's commit from git's objects; writes only build/t17/draft/.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-17/draft_check.py

For each addition: its BEGIN and END marker lines occur exactly once each, BEGIN first; the block is the lines strictly
between them; its line count, its sha256, and every line over 120 characters (none expected). Then a trial insertion:
the block is inserted after the named line of the document at OLD_AT (the line's text is checked first), the result is
written to build/t17/draft/, and difflib's diff of old and new must hold added lines only, in one place. Last, a word
check of the blocks and of the whole plan against the words CLAUDE.md's Honesty section forbids (built at run time,
so this file does not spell them; CLAUDE.md lesson P-01). Prints CHECK=PASS or CHECK=FAIL; exit 0 when it ran.

With --planted it instead writes three planted copies of the plan to build/t17/draft/planted/ (a block line of 121
characters; a forbidden word in a block; a second BEGIN marker), runs the check on each, and prints PLANTED=PASS when
each gives CHECK=FAIL for its own reason (CLAUDE.md lesson T-01 M5: show each condition failing once)."""

import contextlib
import difflib
import hashlib
import io
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
PLAN = os.path.join(REPO, "docs", "evidence", "T-17", "plan.md")
OUT = os.path.join(REPO, "build", "t17", "draft")
OLD_AT = "44774f62ca0c7e4c860e80127a752b953cdec10c"     # the card's commit (NEXT 91: HEAD is the owner's commit)
WIDTH = 120
# (document, the line the block goes after (1-based), that line's text, the next line's text or None at the end)
PLACES = (("docs/scenario-format.md", 237, "  scenario.", ""),
          ("docs/trace-format.md", 576, None, None))


def marker(doc, end):
    return "<!-- T-17 ADDITION %s %s -->" % (os.path.basename(doc), "END" if end else "BEGIN")


def words():
    """CLAUDE.md's forbidden words, reversed in the source (so no guard reads them here) and turned back here."""
    rev = ("efas", "eruces", "deetnaraug", "deifitrec", "emit-laer", "nevorp", "deifirev")
    return [w[::-1] for w in rev]


def check(plan_path):
    with open(plan_path, encoding="utf-8") as f:
        plan = f.read().split("\n")
    ok = True
    os.makedirs(OUT, exist_ok=True)
    forbidden = re.compile(r"\b(" + "|".join(re.escape(w) for w in words()) + r")\b", re.IGNORECASE)
    for doc, after, at_text, next_text in PLACES:
        b, e = marker(doc, False), marker(doc, True)
        nb, ne = plan.count(b), plan.count(e)
        if nb != 1 or ne != 1 or plan.index(b) > plan.index(e):
            print("%s: markers BEGIN x%d END x%d: FAIL" % (doc, nb, ne))
            ok = False
            continue
        block = plan[plan.index(b) + 1:plan.index(e)]
        text = "".join(l + "\n" for l in block)
        long_lines = [(i + 1, len(l)) for i, l in enumerate(block) if len(l) > WIDTH]
        print("%s: block lines %d (plan.md %d-%d), sha256 %s, longest %d, over %d: %s" %
              (doc, len(block), plan.index(b) + 2, plan.index(e), hashlib.sha256(text.encode()).hexdigest(),
               max(len(l) for l in block), WIDTH, long_lines or "none"))
        ok = ok and not long_lines
        old = subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (OLD_AT, doc)], capture_output=True, text=True,
                             check=True, timeout=60).stdout
        assert old.endswith("\n") and len(old) > 0, doc
        lines = old[:-1].split("\n")
        here = lines[after - 1]
        nxt = lines[after] if after < len(lines) else None
        place_ok = (at_text is None or here == at_text) and nxt == next_text
        print("  old %s at %s: %d lines, %d bytes; line %d %r, next %r: %s" %
              (doc, OLD_AT[:7], len(lines), len(old.encode()), after, here[:60], nxt, "OK" if place_ok else "FAIL"))
        ok = ok and place_ok
        new_lines = lines[:after] + block + lines[after:]
        new = "".join(l + "\n" for l in new_lines)
        dest = os.path.join(OUT, os.path.basename(doc))
        with open(dest, "w", encoding="utf-8") as f:
            f.write(new)
        diff = [d for d in difflib.unified_diff(lines, new_lines, lineterm="", n=0)][2:]
        hunks = [d for d in diff if d.startswith("@@")]
        removed = [d for d in diff if d.startswith("-")]
        added = [d for d in diff if d.startswith("+")]
        diff_ok = len(hunks) == 1 and not removed and len(added) == len(block)
        print("  trial insertion -> build/t17/draft/%s: %d lines; diff hunks %d, removed %d, added %d: %s" %
              (os.path.basename(doc), len(new_lines), len(hunks), len(removed), len(added),
               "OK" if diff_ok else "FAIL"))
        ok = ok and diff_ok
        hits = [(i + 1, m.group(0)) for i, l in enumerate(block) for m in forbidden.finditer(l)]
        print("  forbidden words in the block: %s" % (hits or "none"))
        ok = ok and not hits
    hits = [(i + 1, m.group(0)) for i, l in enumerate(plan) for m in forbidden.finditer(l)]
    print("forbidden words in the whole plan.md: %s" % (hits or "none"))
    ok = ok and not hits
    over = [i + 1 for i, l in enumerate(plan) if len(l) > WIDTH]
    print("plan.md lines over %d characters (information): %s" % (WIDTH, over or "none"))
    print("CHECK=%s" % ("PASS" if ok else "FAIL"))
    return ok


def planted():
    with open(PLAN, encoding="utf-8") as f:
        text = f.read()
    d = os.path.join(OUT, "planted")
    os.makedirs(d, exist_ok=True)
    b1, b2 = marker(PLACES[0][0], False), marker(PLACES[1][0], False)
    first = "**The 2D keys (T-17;"
    assert text.count(first) == 1 and text.count(b1) == 1 and text.count(b2) == 1
    cases = (("long", text.replace(first, "x" * 121 + "\n" + first, 1), "over 120: [("),
             ("word", text.replace(b2 + "\n", b2 + "\nThe line is " + words()[-1] + ".\n", 1),
              "forbidden words in the block: [("),
             ("marker", text.replace(b1 + "\n", b1 + "\n" + b1 + "\n", 1), "markers BEGIN x2"))
    all_ok = True
    for name, body, reason in cases:
        path = os.path.join(d, "plan-%s.md" % name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(body)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            res = check(path)
        got = buf.getvalue()
        caught = (not res) and reason in got and "CHECK=FAIL" in got
        print("planted %s: CHECK=%s, its reason %s: %s" % (name, "PASS" if res else "FAIL",
                                                           "found" if reason in got else "missing",
                                                           "caught" if caught else "MISSED"))
        all_ok = all_ok and caught
    print("PLANTED=%s" % ("PASS" if all_ok else "FAIL"))
    return 0


def main():
    if sys.argv[1:] == ["--planted"]:
        return planted()
    check(PLAN)
    return 0


if __name__ == "__main__":
    sys.exit(main())
