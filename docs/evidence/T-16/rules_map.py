#!/usr/bin/env python3
"""T-16 plan section 2 (a) (Q-P2; R356 item 1): every subsection of the ruled 2D section is cited by line in a comment
of the C core, and every line the core cites lies in the section.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-16/rules_map.py [--planted]

The section: docs/scenario-format.md lines 249-406 ("## The 2D plant (new in v5)" to the end of "### Today's aisle as
the special case"), read from the working tree, whose sha256 must be T-15's committed file's (e2d3ed5f..., ea3730e;
the card does not edit it). Its subsections are its "### " headings, each running to the line before the next heading
(the last to line 406). The core: target/include/sim_core.h in the working tree; its comments are its /* ... */ and
// ... text (string literals left out). A citation is ":N" or ":N-M" in a comment, either right after
"docs/scenario-format.md" or after a character that cannot end a file name (a space or "("), so "sim_core.h:940"
is not one; a citation of "docs/..." other than the section's file is not one either.
Checks, each failure printed with its tag first:
  UNCITED    a subsection that no citation starts or ends in;
  OUTSIDE    a citation with a line outside 249-406, or whose end is before its start;
  NOSECTION  the section's first or last heading is not where it should be, or the file's sha256 is not T-15's.
Prints one SUBSECTION line per subsection with the core's lines that cite it, then one CITATION line per distinct
citation. --planted: the same check on a copy of the core's text with the citations of "### The goal" removed (it
has one: the plan's red, "a copy with one citation removed"); it must FAIL with UNCITED naming that subsection, and
exactly one citation must have been removed (exit 0 when both hold). Writes nothing. Last line:
RULES_MAP=PASS|FAIL subsections=<n> cited=<n> citations=<n>
(--planted: PLANTED=PASS|FAIL ...); exit 0 PASS, 1 FAIL, 2 could not read an input."""

import hashlib
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
DOC = os.path.join(REPO, "docs", "scenario-format.md")
CORE = os.path.join(REPO, "target", "include", "sim_core.h")
DOC_SHA = "e2d3ed5f82769e8653937a27d04740ff80981057383ee82b5baa37e38c8c7c7c"
FIRST, LAST = 249, 406
CITE_RE = re.compile(r"(?:docs/scenario-format\.md|(?<=[\s(])):(\d+)(?:-(\d+))?(?![\d])")
PLANT = "### The goal"


def comments(text):
    """(line number, comment text) for every comment line of C text; string and char literals are skipped."""
    out, i, n, line, buf, kind = [], 0, len(text), 1, [], None
    while i < n:
        c = text[i]
        if kind is None:
            if text.startswith("/*", i):
                kind, start, buf = "block", line, []
                i += 2
                continue
            if text.startswith("//", i):
                kind, start, buf = "line", line, []
                i += 2
                continue
            if c in "\"'":
                q, i = c, i + 1
                while i < n and text[i] != q:
                    if text[i] == "\\":
                        i += 1
                    elif text[i] == "\n":
                        line += 1
                    i += 1
                i += 1
                continue
        elif kind == "block" and text.startswith("*/", i):
            out.append((start, "".join(buf)))
            kind = None
            i += 2
            continue
        elif kind == "line" and c == "\n":
            out.append((start, "".join(buf)))
            kind = None
        if kind is not None:
            buf.append(c)
        if c == "\n":
            line += 1
        i += 1
    if kind is not None:
        out.append((start, "".join(buf)))
    return out


def subsections(doc_lines):
    heads = [(i + 1, l) for i, l in enumerate(doc_lines) if FIRST <= i + 1 <= LAST and l.startswith("### ")]
    return [(a, (heads[j + 1][0] - 1) if j + 1 < len(heads) else LAST, t[4:]) for j, (a, t) in enumerate(heads)]


def citations(core_text):
    out = []
    for start, body in comments(core_text):
        for m in CITE_RE.finditer(body):
            a = int(m.group(1))
            b = int(m.group(2)) if m.group(2) else a
            out.append((start + body[:m.start()].count("\n"), a, b, m.group(0)))
    return out


def check(doc_text, core_text):
    fails = []
    doc_lines = doc_text.split("\n")
    if len(doc_lines) < LAST or doc_lines[FIRST - 1] != "## The 2D plant (new in v5)":
        fails.append("NOSECTION line %d is not the section's heading" % FIRST)
    subs = subsections(doc_lines)
    if not subs or subs[-1][2] != "Today's aisle as the special case":
        fails.append("NOSECTION the last subsection is not \"Today's aisle as the special case\"")
    cites = citations(core_text)
    for ln, a, b, text in cites:
        if not (FIRST <= a <= b <= LAST):
            fails.append("OUTSIDE sim_core.h:%d cites %r, outside %d-%d" % (ln, text, FIRST, LAST))
    rows, cited = [], 0
    for a, b, title in subs:
        by = sorted({ln for ln, c, d, _ in cites if a <= c <= b or a <= d <= b})
        cited += bool(by)
        rows.append("SUBSECTION %d-%d %r cited by sim_core.h lines %s" % (a, b, title, by or "none"))
        if not by:
            fails.append("UNCITED %d-%d %r: no citation starts or ends in it" % (a, b, title))
    return fails, rows, subs, cited, cites


def main(argv):
    if argv not in ([], ["--planted"]):
        print(__doc__, file=sys.stderr)
        return 2
    try:
        with open(DOC, "rb") as f:
            doc_bytes = f.read()
        with open(CORE, "rb") as f:
            core_bytes = f.read()
        doc_text, core_text = doc_bytes.decode("utf-8"), core_bytes.decode("utf-8")
    except (OSError, UnicodeDecodeError) as e:
        print("rules_map: could not read an input: %s" % e)
        return 2
    doc_sha, core_sha = hashlib.sha256(doc_bytes).hexdigest(), hashlib.sha256(core_bytes).hexdigest()
    print("rules_map: docs/scenario-format.md sha256 %s (T-15's: %s)" % (doc_sha, DOC_SHA))
    print("rules_map: target/include/sim_core.h sha256 %s" % core_sha)
    if argv == ["--planted"]:
        subs = subsections(doc_text.split("\n"))
        a, b = next((a, b) for a, b, t in subs if ("### " + t).startswith(PLANT))
        removed = [0]

        def drop(m):
            x = int(m.group(1))
            y = int(m.group(2)) if m.group(2) else x
            if a <= x <= b or a <= y <= b:
                removed[0] += 1
                return m.group(0).split(":", 1)[0] + ":"
            return m.group(0)
        core_text = CITE_RE.sub(drop, core_text)
        print("rules_map: --planted: %d citation(s) of the subsection at %d-%d removed from a copy of the core" % (
            removed[0], a, b))
    fails, rows, subs, cited, cites = check(doc_text, core_text)
    if doc_sha != DOC_SHA:
        fails.insert(0, "NOSECTION docs/scenario-format.md's sha256 is not T-15's committed file's")
    for r in rows:
        print(r)
    for ln, a, b, text in sorted(cites):
        print("CITATION sim_core.h:%d %s" % (ln, text))
    for f in fails:
        print(f)
    tail = "subsections=%d cited=%d citations=%d" % (len(subs), cited, len(cites))
    if argv == ["--planted"]:
        ok = removed[0] == 1 and any(f.startswith("UNCITED ") and "'The goal" in f for f in fails)
        print("PLANTED=%s %s" % ("PASS" if ok else "FAIL", tail))
        return 0 if ok else 1
    print("RULES_MAP=%s %s" % ("FAIL" if fails else "PASS", tail))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
