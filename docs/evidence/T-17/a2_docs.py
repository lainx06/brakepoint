#!/usr/bin/env python3
"""T-17 A2 (R361 item 2, R362 item 11): the two ruled document additions, applied by script and checked. Throwaway
evidence code, stdlib only. Reads git's objects; writes only what --apply and --planted name.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-17/a2_docs.py [--at COMMIT]
    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-17/a2_docs.py --apply
    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-17/a2_docs.py --planted

The ruled text (R362 item 11) is, for each document, the lines strictly between its two marker lines in
docs/evidence/T-17/plan.md at RULED_AT (each marker exactly once, BEGIN first), unchanged. The old document is the file
at OLD_AT (the card's commit; T-17 changed neither document before this). The expected new document is the old one with
the ruled lines inserted after line AFTER (docs/scenario-format.md: 237, the end of the F8 paragraph of "Keys new in
v5", plan section 7.1; docs/trace-format.md: 576, its last line, section 7.2), the anchor lines checked first.

Default (the check): the new document is the working tree's file, or the file at COMMIT with --at. For each document
it prints SAME when the new document equals the expected one byte for byte (so the ruled lines are there, unchanged, at
their place, and no other line changed), else DIFFERENT with the first differing line; and the added lines over 120
characters (R361 item 2: every line of an addition at most 120; the documents' older lines include longer ones, which
the limit does not reach). Last line A2=PASS when both are SAME with no added line over 120, else A2=FAIL.
--apply writes the expected documents into the working tree, and refuses unless each working file equals OLD_AT's.
--planted checks planted copies under build/t17/a2/planted/ (an added line's word changed; an old line changed; the
block one line early, after line 575 of trace-format.md; a ruled line of 121 characters, planted into both the ruled
text and the document) and prints
PLANTED=PASS when each gives A2=FAIL for its own reason (CLAUDE.md lesson T-01 M5).
Exit 0 when it ran (the verdict is the last line), 2 on a usage or input fault."""

import hashlib
import os
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
RULED_AT = "14c29cf53e5c090c162eea16a6b13d8afd6861ab"    # the plan commit R362 ruled on
OLD_AT = "44774f62ca0c7e4c860e80127a752b953cdec10c"      # the card's commit (R361)
PLAN = "docs/evidence/T-17/plan.md"
WIDTH = 120
# (document, the line the block goes after (1-based), that line's text or None, the next line's text or None at the end)
PLACES = (("docs/scenario-format.md", 237, "  scenario.", ""),
          ("docs/trace-format.md", 576, None, None))
OUT = os.path.join(REPO, "build", "t17", "a2")


def git_show(commit, path):
    r = subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (commit, path)], capture_output=True, timeout=60)
    if r.returncode != 0:
        raise SystemExit("a2_docs: git show %s:%s failed: %s" % (commit[:7], path, r.stderr.decode()[-200:]))
    return r.stdout.decode("utf-8")


def lines_of(text, what):
    if not text.endswith("\n") or "\r" in text or len(text) == 0:
        raise SystemExit("a2_docs: %s is empty, lacks a final newline or holds a CR" % what)
    return text[:-1].split("\n")


def ruled_block(plan_text, doc):
    name = os.path.basename(doc)
    b, e = "<!-- T-17 ADDITION %s BEGIN -->" % name, "<!-- T-17 ADDITION %s END -->" % name
    lines = plan_text.split("\n")
    if lines.count(b) != 1 or lines.count(e) != 1 or lines.index(b) > lines.index(e):
        raise SystemExit("a2_docs: the markers of %s are not each once, BEGIN first" % name)
    return lines[lines.index(b) + 1:lines.index(e)]


def expected(old, block, after, at_text, next_text, doc):
    here = old[after - 1]
    nxt = old[after] if after < len(old) else None
    if (at_text is not None and here != at_text) or nxt != next_text:
        raise SystemExit("a2_docs: %s's line %d is %r and the next %r, not the planned place" % (doc, after, here, nxt))
    return old[:after] + block + old[after:]


def compare(doc, after, new, want, block):
    """Prints the document's lines; returns (same, over) for the caller's verdict."""
    same = new == want
    if same:
        print("%s: SAME (%d lines; %d ruled lines inserted after line %d)" % (doc, len(new), len(block), after))
    else:
        first = next((i for i in range(min(len(new), len(want))) if new[i] != want[i]), min(len(new), len(want)))
        print("%s: DIFFERENT (%d lines, %d expected); first difference at line %d: got %r, expected %r" %
              (doc, len(new), len(want), first + 1, (new[first] if first < len(new) else None),
               (want[first] if first < len(want) else None)))
    over = [(i + 1, len(l)) for i, l in enumerate(block) if len(l) > WIDTH]
    print("  added lines over %d characters: %s" % (WIDTH, over or "none"))
    return same, over


def check(news, plan_text=None, label="working tree"):
    """news: {doc: text}. Returns True for A2=PASS."""
    plan_text = plan_text if plan_text is not None else git_show(RULED_AT, PLAN)
    ok = True
    print("A2: ruled text from %s at %s; old documents at %s; new documents from %s" %
          (PLAN, RULED_AT[:12], OLD_AT[:12], label))
    for doc, after, at_text, next_text in PLACES:
        block = ruled_block(plan_text, doc)
        old = lines_of(git_show(OLD_AT, doc), "%s at %s" % (doc, OLD_AT[:7]))
        want = expected(old, block, after, at_text, next_text, doc)
        new = lines_of(news[doc], "%s (%s)" % (doc, label))
        print("  ruled block: %d lines, sha256 %s" % (len(block), hashlib.sha256(
            "".join(l + "\n" for l in block).encode()).hexdigest()))
        print("  old %d lines; new sha256 %s" % (len(old), hashlib.sha256(news[doc].encode()).hexdigest()))
        same, over = compare(doc, after, new, want, block)
        ok = ok and same and not over
    print("A2=%s" % ("PASS" if ok else "FAIL"))
    return ok


def read_working(doc):
    with open(os.path.join(REPO, doc), encoding="utf-8", newline="") as f:
        return f.read()


def apply():
    plan_text = git_show(RULED_AT, PLAN)
    outs = []
    for doc, after, at_text, next_text in PLACES:
        old_text = git_show(OLD_AT, doc)
        if read_working(doc) != old_text:
            raise SystemExit("a2_docs: %s in the working tree is not %s's; refused" % (doc, OLD_AT[:7]))
        want = expected(lines_of(old_text, doc), ruled_block(plan_text, doc), after, at_text, next_text, doc)
        outs.append((doc, "".join(l + "\n" for l in want)))
    for doc, text in outs:
        with open(os.path.join(REPO, doc), "w", encoding="utf-8", newline="") as f:
            f.write(text)
        print("applied %s: %d lines, sha256 %s" % (doc, text.count("\n"), hashlib.sha256(text.encode()).hexdigest()))
    return 0


def planted():
    import contextlib
    import io
    plan_text = git_show(RULED_AT, PLAN)
    good = {}
    for doc, after, at_text, next_text in PLACES:
        good[doc] = "".join(l + "\n" for l in expected(lines_of(git_show(OLD_AT, doc), doc),
                                                         ruled_block(plan_text, doc), after, at_text, next_text, doc))
    sf, tf = PLACES[0][0], PLACES[1][0]
    word_old = "**The 2D keys (T-17;"
    line_old = "## File format\n"
    trace_heading = "## The 2D form (T-17;"
    long_line = "y" * (WIDTH + 1)
    assert good[sf].count(word_old) == 1 and good[sf].count(line_old) == 1 and good[tf].count(trace_heading) == 1
    # the block one line early: trace-format.md's old last line (576) moved after the block
    tl = good[tf][:-1].split("\n")
    n_block = len(ruled_block(plan_text, tf))
    tl_late = tl[:575] + tl[576:576 + n_block] + [tl[575]]
    cases = (
        ("word", {sf: good[sf].replace(word_old, "**The 3D keys (T-17;", 1), tf: good[tf]}, None,
         "docs/scenario-format.md: DIFFERENT"),
        ("old-line", {sf: good[sf].replace(line_old, "## File form\n", 1), tf: good[tf]}, None,
         "docs/scenario-format.md: DIFFERENT"),
        ("early", {sf: good[sf], tf: "".join(l + "\n" for l in tl_late)}, None, "docs/trace-format.md: DIFFERENT"),
        ("width", {sf: good[sf], tf: good[tf].replace(trace_heading, long_line + "\n" + trace_heading, 1)},
         plan_text.replace(trace_heading, long_line + "\n" + trace_heading, 1), "added lines over 120 characters: [("),
    )
    d = os.path.join(OUT, "planted")
    os.makedirs(d, exist_ok=True)
    all_ok = True
    for name, news, ptext, reason in cases:
        for doc, text in news.items():
            with open(os.path.join(d, "%s-%s" % (name, os.path.basename(doc))), "w", encoding="utf-8") as f:
                f.write(text)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            res = check(news, ptext, "planted copy '%s'" % name)
        got = buf.getvalue()
        caught = (not res) and reason in got
        print("planted %s: A2=%s, its reason %s: %s" % (name, "PASS" if res else "FAIL",
                                                      "found" if reason in got else "missing",
                                                      "caught" if caught else "MISSED"))
        all_ok = all_ok and caught
    print("PLANTED=%s" % ("PASS" if all_ok else "FAIL"))
    return 0


def main(argv):
    if argv == ["--apply"]:
        return apply()
    if argv == ["--planted"]:
        return planted()
    if argv == []:
        check({doc: read_working(doc) for doc, _, _, _ in PLACES})
        return 0
    if len(argv) == 2 and argv[0] == "--at":
        commit = argv[1]
        check({doc: git_show(commit, doc) for doc, _, _, _ in PLACES}, label="commit %s" % commit[:12])
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
