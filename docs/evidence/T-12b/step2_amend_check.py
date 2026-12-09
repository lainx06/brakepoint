#!/usr/bin/env python3
"""throwaway, not product code (T-12b step 2; R392 item 2; plan section 8 step 2): checks the spec amendment section
"Amendments from T-11b and T-12, 2026-12-09" of docs/spec-v1.md, written apart from step2_amend.py (it imports
nothing of it). Every input comes from git's blobs (the spec at --base, the cards at --rev) but SPEC itself, read from
disk. One line per check, tag first: `AMEND <TAG> PASS|FAIL <detail>`; last line `amend_check: PASS` or
`amend_check: FAIL (<tags>)`. Checks:
  BASE     SPEC begins with docs/spec-v1.md's blob at --base, byte for byte, and is longer: an append and nothing else.
  HEADING  the appended part is a blank line, then the section's heading line, and holds no other heading line.
  ITEMS    the section has exactly the paragraphs **Item 1, **Item 2 and **Item 3, in that order, and each names its
           ruling(s) and card(s): 1 R374 item 1 and docs/tasks/T-11b.md; 2 R385 item 8 and docs/tasks/T-12.md;
           3 R345 Q-S2-2, R385 items 10 and 11, docs/tasks/T-07b.md and docs/tasks/T-12.md.
  QUOTES   the Markdown block quotes after each item, in order: 1 one from T-11b.md; 2 one from T-12.md; 3 one from
           T-07b.md then two from T-12.md. Each, unwrapped (its "> " marks and line breaks removed), is in its card's
           blob at --rev, unwrapped the same way (each line stripped, joined by single spaces), and names its ruling
           (R374 item 1's Q-L1, R385 item 8's Q-K4e, R345's Q-S2-2, R385 item 10's Q-K3a, item 11's Q-S1).
  LINES    no line of the appended part is over 120 characters.
--red runs the same checks on five copies changed in memory (an earlier line; one word of a quote; a second heading;
item 2 without its ruling; one long line) and prints `RED <name> <TAG> FAIL|PASS`, expecting each named check to FAIL,
then `red=<caught>/5`. stdlib only; reads only; git with PATH only and every GIT_* variable removed.
Usage (repository root):
  python3 -I -B docs/evidence/T-12b/step2_amend_check.py --base REV [--rev REV] [--spec PATH] [--red]
Exit 0 when every check passes (with --red: when all five copies are caught), else 1; 2 on a usage or git error.
"""
import argparse
import os
import subprocess
import sys

SPEC = "docs/spec-v1.md"
HEADING = "## Amendments from T-11b and T-12, 2026-12-09"
ITEM_NAMES = {1: ("R374 item 1", "`docs/tasks/T-11b.md`"),
              2: ("R385 item 8", "`docs/tasks/T-12.md`"),
              3: ("R345 Q-S2-2", "R385 items 10 and 11", "`docs/tasks/T-07b.md`", "`docs/tasks/T-12.md`")}
QUOTE_PLAN = {1: (("docs/tasks/T-11b.md", "**Q-L1 (C1):"),),
              2: (("docs/tasks/T-12.md", "**Q-K4e: (a)"),),
              3: (("docs/tasks/T-07b.md", "**Q-S2-2: a rule for checker-v8"), ("docs/tasks/T-12.md", "**Q-K3a: (a)"),
                  ("docs/tasks/T-12.md", "**Q-S1: (a)"))}


def git_blob(rev, path):
    env = {"PATH": "/usr/bin:/bin"}
    p = subprocess.run(["/usr/bin/git", "--no-replace-objects", "cat-file", "blob", "%s:%s" % (rev, path)],
                       capture_output=True, env=env, timeout=120)
    if p.returncode != 0:
        print("amend_check: git cat-file blob %s:%s: exit %d" % (rev, path, p.returncode))
        sys.exit(2)
    return p.stdout


def unwrap(text):
    return " ".join(line.strip() for line in text.split("\n") if line.strip())


def paragraphs(lines):
    """The section's paragraphs (blank-line separated), each a list of lines."""
    out, cur = [], []
    for line in lines:
        if line.strip():
            cur.append(line)
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def checks(spec, base, cards):
    """[(tag, ok, detail)] for SPEC's bytes against the base spec's bytes and the cards' texts."""
    res = []
    is_append = spec.startswith(base) and len(spec) > len(base)
    res.append(("BASE", is_append, "SPEC %s the base file (%d bytes) and adds %d bytes" % (
        "begins with" if spec.startswith(base) else "does not begin with", len(base), len(spec) - len(base))))
    added = spec[len(base):].decode("utf-8", "replace") if is_append else ""
    lines = added.split("\n")
    heads = [l for l in lines if l.startswith("#")]
    ok = len(lines) > 2 and lines[0] == "" and lines[1] == HEADING and heads == [HEADING]
    res.append(("HEADING", ok, "first lines %r, heading lines %d" % (lines[:2], len(heads))))
    paras = paragraphs(lines[2:])
    items = [i for i, p in enumerate(paras) if p[0].startswith("**Item ")]
    want = ["**Item %d," % n for n in (1, 2, 3)]
    got = [paras[i][0].split(" ", 2)[0] + " " + paras[i][0].split(" ", 2)[1] for i in items]
    ok = got == want
    bad = []
    for n, i in zip((1, 2, 3), items):
        text = unwrap("\n".join(paras[i]))
        bad += ["item %d lacks %s" % (n, w) for w in ITEM_NAMES[n] if w not in text]
    res.append(("ITEMS", ok and not bad, "items %s; %s" % (got, "; ".join(bad) or "each names its rulings and cards")))
    qbad, count = [], 0
    for k, (n, i) in enumerate(zip((1, 2, 3), items)):
        end = items[k + 1] if k + 1 < len(items) else len(paras)
        quotes = [p for p in paras[i + 1:end] if all(l.startswith("> ") for l in p)]
        others = [p for p in paras[i + 1:end] if not all(l.startswith("> ") for l in p)]
        if others:
            qbad.append("item %d has %d paragraph(s) that are not block quotes" % (n, len(others)))
        if len(quotes) != len(QUOTE_PLAN[n]):
            qbad.append("item %d has %d block quote(s), %d planned" % (n, len(quotes), len(QUOTE_PLAN[n])))
            continue
        for q, (card, names) in zip(quotes, QUOTE_PLAN[n]):
            count += 1
            text = unwrap("\n".join(l[2:] for l in q))
            if not text.startswith(names):
                qbad.append("item %d: a quote does not start with %r" % (n, names))
            if text not in unwrap(cards[card]):
                qbad.append("item %d: a quote is not word for word in %s: %r" % (n, card, text[:60]))
    res.append(("QUOTES", not qbad and count == 5, "%d quotes; %s" % (count, "; ".join(qbad) or "each word for word")))
    long_ = [n for n, l in enumerate(lines, 1) if len(l) > 120]
    res.append(("LINES", not long_, "lines over 120 characters in the appended part: %d" % len(long_)))
    return res


def plant(spec, base, name):
    text = spec.decode("utf-8")
    if name == "earlier-line":
        return spec[:0] + (b"X" + spec[1:]), "BASE"
    if name == "quote-word":
        return text.replace("> **Q-L1 (C1): OR2 and OR3 reach allowance files only.**",
                            "> **Q-L1 (C1): OR2 and OR3 reach allowance files first.**", 1).encode(), "QUOTES"
    if name == "second-heading":
        return spec + b"\n## Another section\n", "HEADING"
    if name == "item-ruling":   # every mention of item 2's ruling in the appended part, and only there
        head = spec[:len(base)] if spec.startswith(base) else b""
        return head + spec[len(head):].decode("utf-8").replace("R385 item 8", "a ruling").encode(), "ITEMS"
    if name == "long-line":
        return spec + ("x" * 121 + "\n").encode(), "LINES"
    raise ValueError(name)


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--base", required=True)
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--spec", default=SPEC)
    ap.add_argument("--red", action="store_true")
    a = ap.parse_args()
    for k in [k for k in os.environ if k.startswith("GIT_")]:
        del os.environ[k]
    base = git_blob(a.base, SPEC)
    cards = {c: git_blob(a.rev, c).decode("utf-8") for c in ("docs/tasks/T-11b.md", "docs/tasks/T-12.md",
                                                           "docs/tasks/T-07b.md")}
    with open(a.spec, "rb") as f:
        spec = f.read()
    if a.red:
        caught = 0
        names = ("earlier-line", "quote-word", "second-heading", "item-ruling", "long-line")
        for name in names:
            copy, tag = plant(spec, base, name)
            if copy == spec:
                print("RED %s %s NOT-PLANTED (the change did not apply)" % (name, tag))
                continue
            res = {t: ok for t, ok, _ in checks(copy, base, cards)}
            print("RED %s %s %s" % (name, tag, "PASS" if res[tag] else "FAIL"))
            caught += not res[tag]
        print("red=%d/%d" % (caught, len(names)))
        return 0 if caught == len(names) else 1
    res = checks(spec, base, cards)
    for tag, ok, detail in res:
        print("AMEND %s %s %s" % (tag, "PASS" if ok else "FAIL", detail))
    failed = [t for t, ok, _ in res if not ok]
    print("amend_check: %s" % ("PASS" if not failed else "FAIL (%s)" % " ".join(failed)))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
