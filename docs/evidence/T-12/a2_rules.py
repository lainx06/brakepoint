#!/usr/bin/env python3
"""T-12 A2 (card docs/tasks/T-12.md, Acceptance A2; plan step 1; R385 item 1): the rules document of checker-v8-pre,
docs/checker-rules-v8.md, has a section for each rule and table of this card citing its spec section, and no line
over 120 characters except table rows.

    python3 -I -B docs/evidence/T-12/a2_rules.py [--doc PATH]     the check (default: docs/checker-rules-v8.md)
    python3 -I -B docs/evidence/T-12/a2_rules.py --red             the check on planted copies, each expected to fail

For each item below the check needs: exactly one level-2 heading starting with the item's name and naming each of its
spec sections in parentheses; in that section's body, each spec section cited with its ruling, as the document cites
them: "`docs/spec-v1.md` D2.n (a), ruled by R<n>" for the first, "D2.n (a), ruled by R<n>" for a second; and each
spec section a heading of docs/spec-v1.md ("### D2.n "). It also refuses a claim word (CLAUDE.md, "Honesty"). Prints
one line per item, the long lines, and last `A2=PASS` or `A2=FAIL (<reasons>)`; exit 0 on PASS, 1 on FAIL. --red
writes planted copies under build/t12/a2-red/ (made and emptied by this script) and prints, per copy, the last line
of the check on it; its last line is `A2_RED=PASS` when every copy fails for its own reason. Reads only the document,
docs/spec-v1.md and itself; writes nothing but those copies."""

import hashlib
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
DOC = "docs/checker-rules-v8.md"
SPEC = "docs/spec-v1.md"
# (heading start, spec sections): the rules of this card (card Scope 3, A2) and the tables the plan's step 1 names
ITEMS = [
    ("## Precedence", ["D2.1"]),
    ("## K1 No contact", ["D2.2"]),
    ("## K7 No obstacle contact", ["D2.3"]),
    ("## K2 Stops within the envelope", ["D2.4"]),
    ("## K3 Fault stop", ["D2.5"]),
    ("## K4 Progress", ["D2.6", "D2.7"]),
    ("## After the run's last tick", ["D2.10"]),
    ("## Margins", ["D2.11"]),
]
WIDTH = 120
# CLAUDE.md "Honesty": built from parts so this file does not spell the words whole (CLAUDE.md, P-01 R220)
CLAIMS = ["".join(p) for p in (("PRO", "VEN"), ("veri", "fied"), ("sa", "fe"), ("sec", "ure"), ("guaran", "teed"),
                               ("certi", "fied"), ("real", "-time"))]


def sections(text):
    """[(line number, heading, body)] for every level-2 heading; a body runs to the next level-2 heading."""
    lines = text.split("\n")
    heads = [i for i, l in enumerate(lines) if l.startswith("## ")]
    return [(i + 1, lines[i], "\n".join(lines[i + 1:(heads[n + 1] if n + 1 < len(heads) else len(lines))]))
            for n, i in enumerate(heads)]


def check(text, spec_text):
    """(lines to print, reasons): reasons is empty when the document holds."""
    out, reasons = [], []
    secs = sections(text)
    spec_heads = set(re.findall(r"(?m)^### (D\d+\.\d+) ", spec_text))
    for start, ids in ITEMS:
        found = [s for s in secs if s[1].startswith(start)]
        if len(found) != 1:
            out.append("A2 item %r: %d headings" % (start, len(found)))
            reasons.append("%s: %d headings, expected 1" % (start, len(found)))
            continue
        line, head, body = found[0]
        flat = re.sub(r"\s+", " ", body)
        bad = []
        for i, sid in enumerate(ids):
            if not re.search(r"[(, ]%s[,;) ]" % re.escape(sid), head):
                bad.append("heading does not name %s" % sid)
            form = ("`%s` %s (a), ruled by R" % (SPEC, sid)) if i == 0 else ("%s (a), ruled by R" % sid)
            if form not in flat:
                bad.append("body lacks %r" % form)
            if sid not in spec_heads:
                bad.append("%s is not a heading of %s" % (sid, SPEC))
        out.append("A2 item line=%d %s cites=%s %s" % (line, head, ",".join(ids), "PASS" if not bad else
                                                        "FAIL: " + "; ".join(bad)))
        reasons += ["%s: %s" % (start, b) for b in bad]
    long_lines = [(n + 1, len(l)) for n, l in enumerate(text.split("\n")) if len(l) > WIDTH and not l.startswith("|")]
    out.append("A2 long_lines=%d%s" % (len(long_lines), "".join(" %d:%d" % x for x in long_lines)))
    if long_lines:
        reasons.append("%d line(s) over %d characters that are not table rows" % (len(long_lines), WIDTH))
    words = sorted({w for w in CLAIMS if re.search(r"(?i)(?<![\w-])%s(?![\w-])" % re.escape(w), text)})
    out.append("A2 claim_words=%d%s" % (len(words), "".join(" " + w for w in words)))
    if words:
        reasons.append("claim word(s) %s" % " ".join(words))
    return out, reasons


def run(path):
    """Prints the check of one document; returns its last line."""
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError as e:
        last = "A2=FAIL (cannot read %s: %s)" % (os.path.relpath(path, REPO), e.strerror)
        print(last)
        return last
    with open(os.path.join(REPO, SPEC), encoding="utf-8") as f:
        spec_text = f.read()
    print("A2 doc=%s sha256=%s bytes=%d" % (os.path.relpath(path, REPO), hashlib.sha256(raw).hexdigest(), len(raw)))
    out, reasons = check(raw.decode("utf-8"), spec_text)
    for line in out:
        print(line)
    last = "A2=PASS" if not reasons else "A2=FAIL (%s)" % "; ".join(reasons)
    print(last)
    return last


def red():
    """Planted copies, each with one change the check must refuse in its own words."""
    with open(os.path.join(REPO, DOC), encoding="utf-8") as f:
        text = f.read()
    plants = [
        ("k7-heading-without-d2.3", "## K7 No obstacle contact (D2.3)", "## K7 No obstacle contact",
         "## K7 No obstacle contact: heading does not name D2.3"),
        ("k4-body-without-spec-ref", "`docs/spec-v1.md` D2.6 (a), ruled by R255", "D2.6 (a), ruled by R255",
         "## K4 Progress: body lacks '`docs/spec-v1.md` D2.6 (a), ruled by R'"),
        ("k4-second-section-missing", "and D2.7 (a), ruled by R255 with the factor one",
         "and D2.7, ruled by R255 with the factor one", "## K4 Progress: body lacks 'D2.7 (a), ruled by R'"),
        ("margins-heading-missing", "## Margins (D2.11)", "## Margin figures (D2.11)", "## Margins: 0 headings"),
        ("k1-heading-twice", "## K1 No contact (D2.2)\n", "## K1 No contact (D2.2)\n\n## K1 No contact (D2.2), again\n",
         "## K1 No contact: 2 headings"),
        ("line-over-120", "## Margins (D2.11)\n", "## Margins (D2.11)\n" + "x" * 121 + "\n",
         "1 line(s) over 120 characters"),
        ("claim-word", "## Margins (D2.11)\n", "## Margins (D2.11)\nThis is " + CLAIMS[2] + ".\n",
         "claim word(s) " + CLAIMS[2]),
    ]
    folder = os.path.join(REPO, "build", "t12", "a2-red")
    os.makedirs(folder, exist_ok=True)
    for name in os.listdir(folder):
        if name.endswith(".md"):
            os.remove(os.path.join(folder, name))
    ok = 0
    for name, old, new, reason in plants:
        if text.count(old) != 1:
            print("A2_RED %s: the text to change is not in %s exactly once" % (name, DOC))
            continue
        path = os.path.join(folder, name + ".md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text.replace(old, new))
        print("A2_RED copy %s" % name)
        last = run(path)
        good = last.startswith("A2=FAIL") and reason in last
        ok += good
        print("A2_RED %s %s (expected reason: %s)" % (name, "FAILS AS EXPECTED" if good else "NOT CAUGHT", reason))
    last = "A2_RED=PASS (%d of %d copies fail for their own reason)" % (ok, len(plants)) if ok == len(plants) else \
        "A2_RED=FAIL (%d of %d copies fail for their own reason)" % (ok, len(plants))
    print(last)
    return last.startswith("A2_RED=PASS")


def main(argv):
    if argv == ["--red"]:
        return 0 if red() else 1
    if argv and (len(argv) != 2 or argv[0] != "--doc"):
        print(__doc__, file=sys.stderr)
        return 2
    path = os.path.join(REPO, argv[1] if argv else DOC)
    return 0 if run(path) == "A2=PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
