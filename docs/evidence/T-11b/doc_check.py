#!/usr/bin/env python3
"""T-11b A2 (R373 item 2, R374; plan sections 2 and 6): the three ruled document additions, applied by script and
checked. Throwaway evidence code, stdlib only. Reads git's objects; writes only what --apply and --planted name.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/doc_check.py [--at COMMIT]
    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/doc_check.py --apply
    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/doc_check.py --planted

The ruled text (R374: the plan approved as written) is, for each document, the lines strictly between the first two
lines `~~~` that follow the plan's heading line for it (`### 2.1 `, `### 2.2 `, `### 2.3 ` and the document's name),
in docs/evidence/T-11b/plan.md at RULED_AT, unchanged (plan section 2: "between the `~~~` marks, byte for byte").
The old document is the file at OLD_AT (the card's first commit, which R374 ruled on; no commit since changed the
three documents, which the check prints). The expected new document is the old one with the ruled lines appended
after its last line (plan section 2: "appended at the end of its document, after its last line today").

Default (the check): the new documents are the working tree's, or those at COMMIT with --at. It prints, per document,
SAME when the new document equals the expected one byte for byte (so the ruled lines are there once, at the end,
unchanged, and no other line changed or was added), else DIFFERENT with the first differing line; and the ruled lines
over 120 characters (R373 item 2). Then the allowance map (spec D6.10 (a); A2 "every D6.10 row found at its
clause"): in the new docs/device-contract.md, the table under "### The allowance map" has the rows A1 .. A21 once
each and in order; the rows saying "not an allowance (D6.10)" are exactly A11, A17, A20, A21 (R373 item 1); and each
clause the table quotes ("...") is found in the document as a heading's text or a bold lead (`**...`) starting with
it. Last line A2=PASS when all three are SAME, no ruled line is over 120 and the map holds, else A2=FAIL.
--apply writes the expected documents, refusing unless each working file equals OLD_AT's.
--planted checks planted copies under build/t11b/a2/planted/ (a word changed in an added line; an old line changed; a
row of the map dropped from the ruled text and the document both; a quoted clause renamed in both; a ruled line of
121 characters in both; T-11b step 4b: a word changed in R375's lines, and R375's lines dropped) and prints
PLANTED=PASS when each gives A2=FAIL for its own reason (CLAUDE.md, T-01 M5).
T-11b step 4b (R375 T11-02, "one sentence states the order in docs/trace-format.md's runner section's T-11b
addition"; NEXT 105 item 3): R375_LINES holds that sentence's lines, which the builder wrote (the ruling gives the
content, not the words). The expected docs/trace-format.md is the old one, the ruled block, then R375_LINES' lines,
each once and unchanged; a document holding the ruled block alone (any commit before step 4b's) is now DIFFERENT.
Step 1's records were made with the script before this change; their sha256 of it names that version.
Exit 0 when it ran (the verdict is the last line), 2 on a usage or input fault."""

import hashlib
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
RULED_AT = "4005f97"     # the plan commit R374 ruled on (expanded and checked by git below)
OLD_AT = "4005f97"       # the card's first commit
LATER = "481be7f"        # the owner's R375 commit: the three documents must equal OLD_AT's there too
PLAN = "docs/evidence/T-11b/plan.md"
WIDTH = 120
DOCS = (("2.1", "docs/device-contract.md"), ("2.2", "docs/scenario-format.md"), ("2.3", "docs/trace-format.md"))
CONTRACT = "docs/device-contract.md"
EXCLUDED = ("A11", "A17", "A20", "A21")
OUT = os.path.join(REPO, "build", "t11b", "a2")
R375_LINES = {"docs/trace-format.md": ("R375 T11-02, NEXT 105 item 3", (
    "- **The runner's exit code** (R375, T11-02): it is the first failure's, and 9 only when the overflow is the only "
    "one;",
    "  a run whose HAM attach failed (8) or whose simd failed (4) keeps that code, and its EXIT line still shows",
    "  `restarted_pid=overflow`."))}


def git(*args):
    r = subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, timeout=60)
    if r.returncode != 0:
        raise SystemExit("doc_check: git %s failed: %s" % (" ".join(args), r.stderr.decode()[-200:]))
    return r.stdout.decode("utf-8")


def lines_of(text, what):
    if not text.endswith("\n") or "\r" in text:
        raise SystemExit("doc_check: %s is empty, lacks a final newline or holds a CR" % what)
    return text[:-1].split("\n")


def ruled_block(plan_text, num, doc):
    lines = plan_text.split("\n")
    heads = [i for i, ln in enumerate(lines) if ln.startswith("### %s `%s`" % (num, doc))]
    if len(heads) != 1:
        raise SystemExit("doc_check: the plan's heading for %s is not there once" % doc)
    marks = [i for i in range(heads[0] + 1, len(lines)) if lines[i] == "~~~"]
    if len(marks) < 2:
        raise SystemExit("doc_check: no two ~~~ lines after the heading for %s" % doc)
    nxt = [i for i in range(heads[0] + 1, marks[1]) if re.match(r"^#{1,3} [0-9]", lines[i])]
    if nxt:
        raise SystemExit("doc_check: another heading before %s's block ends" % doc)
    return lines[marks[0] + 1:marks[1]]


def map_check(doc_lines):
    """The allowance map; returns (ok, messages)."""
    msgs = []
    try:
        start = doc_lines.index("### The allowance map (spec D6.10 (a); new in v5)")
    except ValueError:
        return False, ["map: heading '### The allowance map' missing"]
    rows = []
    for ln in doc_lines[start + 1:]:
        if ln.startswith("#"):
            break
        m = re.match(r"^\| (A[0-9]+) \| ", ln)
        if m:
            rows.append((m.group(1), ln))
    ids = [r[0] for r in rows]
    want = ["A%d" % i for i in range(1, 22)]
    ok = ids == want
    msgs.append("map: rows %s" % ("A1 .. A21 once each, in order" if ok else "WRONG: %s" % ids))
    excl = tuple(r[0] for r in rows if "not an allowance (D6.10)" in r[1])
    msgs.append("map: rows saying 'not an allowance (D6.10)': %s%s" % (
        ", ".join(excl), "" if excl == EXCLUDED else " (WRONG: expected %s)" % ", ".join(EXCLUDED)))
    ok = ok and excl == EXCLUDED
    leads = []
    for ln in doc_lines:
        m = re.match(r"^#+ (.*)$", ln) or re.match(r"^(?:- )?\*\*(.*)$", ln)
        if m:
            leads.append(m.group(1))
    found = missing = 0
    for rid, ln in rows:
        cells = ln.split(" | ")
        names = re.findall(r'"([^"]+)"', cells[-1] if len(cells) >= 3 else "")
        for name in names:
            hit = [t for t in leads if t.startswith(name) and (len(t) == len(name) or not t[len(name)].isalnum())]
            if hit:
                found += 1
            else:
                missing += 1
                msgs.append("map: %s quotes clause %r, not found as a heading or a bold lead" % (rid, name))
    msgs.append("map: quoted clauses found %d, not found %d" % (found, missing))
    ok = ok and missing == 0 and found > 0
    return ok, msgs


def check(news, plan_text=None, label="working tree"):
    """news: {doc: text}. Prints the lines; returns True for A2=PASS."""
    full = git("rev-parse", RULED_AT).strip()
    plan_text = plan_text if plan_text is not None else git("show", "%s:%s" % (RULED_AT, PLAN))
    print("A2: ruled text from %s at %s; old documents at %s; new documents from %s" % (PLAN, full[:12],
                                                                                         OLD_AT, label))
    ok = True
    for num, doc in DOCS:
        old_text = git("show", "%s:%s" % (OLD_AT, doc))
        if git("show", "%s:%s" % (LATER, doc)) != old_text:
            raise SystemExit("doc_check: %s differs between %s and %s" % (doc, OLD_AT, LATER))
        block = ruled_block(plan_text, num, doc)
        old = lines_of(old_text, "%s at %s" % (doc, OLD_AT))
        later = list(R375_LINES[doc][1]) if doc in R375_LINES else []
        want = old + block + later
        new = lines_of(news[doc], "%s (%s)" % (doc, label))
        print("%s: ruled block %d lines, sha256 %s; old %d lines (equal at %s); new sha256 %s" % (
            doc, len(block), hashlib.sha256("".join(l + "\n" for l in block).encode()).hexdigest(), len(old),
            LATER, hashlib.sha256(news[doc].encode()).hexdigest()))
        if later:
            print("  %s: then %d lines of %s, sha256 %s" % (doc, len(later), R375_LINES[doc][0], hashlib.sha256(
                "".join(l + "\n" for l in later).encode()).hexdigest()))
        if new == want:
            print("  %s: SAME (%d lines; the %d ruled lines after line %d%s)" % (
                doc, len(new), len(block), len(old),
                ", then %d of %s" % (len(later), R375_LINES[doc][0]) if later else ""))
        else:
            first = next((i for i in range(min(len(new), len(want))) if new[i] != want[i]), min(len(new), len(want)))
            print("  %s: DIFFERENT (%d lines, %d expected); first difference at line %d: got %r, expected %r" % (
                doc, len(new), len(want), first + 1, new[first] if first < len(new) else None,
                want[first] if first < len(want) else None))
            ok = False
        over = [(i + 1, len(l)) for i, l in enumerate(block + later) if len(l) > WIDTH]
        print("  ruled lines over %d characters: %s" % (WIDTH, over or "none"))
        ok = ok and not over
    mok, msgs = map_check(lines_of(news[CONTRACT], CONTRACT))
    for m in msgs:
        print("  " + m)
    ok = ok and mok
    print("A2=%s" % ("PASS" if ok else "FAIL"))
    return ok


def read_working(doc):
    with open(os.path.join(REPO, doc), encoding="utf-8", newline="") as f:
        return f.read()


def expected_texts(plan_text):
    out = {}
    for num, doc in DOCS:
        old = lines_of(git("show", "%s:%s" % (OLD_AT, doc)), doc)
        later = list(R375_LINES[doc][1]) if doc in R375_LINES else []
        out[doc] = "".join(l + "\n" for l in old + ruled_block(plan_text, num, doc) + later)
    return out


def apply():
    plan_text = git("show", "%s:%s" % (RULED_AT, PLAN))
    for _, doc in DOCS:
        if read_working(doc) != git("show", "%s:%s" % (OLD_AT, doc)):
            raise SystemExit("doc_check: %s in the working tree is not %s's; refused" % (doc, OLD_AT))
    for doc, text in expected_texts(plan_text).items():
        with open(os.path.join(REPO, doc), "w", encoding="utf-8", newline="") as f:
            f.write(text)
        print("applied %s: %d lines, sha256 %s" % (doc, text.count("\n"), hashlib.sha256(text.encode()).hexdigest()))
    return 0


def planted():
    import contextlib
    import io
    plan_text = git("show", "%s:%s" % (RULED_AT, PLAN))
    good = expected_texts(plan_text)
    c, s, t = CONTRACT, DOCS[1][1], DOCS[2][1]
    word = "- **Each tick's lidar age (spec D6.3 (a)).**"
    old_line = "## Ticks\n"
    row = "| A7 | a waiting write may end `EINTR` | kept: \"Log: `/dev/sim/log`\"; \"Each log reply's delay\" |\n"
    clause = "kept: \"Single writer\" |"
    heading = "## REJECT and the allowance records ("
    long_line = "y" * (WIDTH + 1)
    assert good[c].count(word) == 1 and good[c].count(old_line) == 1 and good[c].count(row) == 1
    assert good[c].count(clause) == 1 and good[t].count(heading) == 1 and plan_text.count(row) == 1
    assert plan_text.count(clause) == 1 and plan_text.count(heading) == 1
    assert good[t].count("keeps that code") == 1 and good[t].endswith("".join(l + "\n" for l in R375_LINES[t][1]))

    def with_doc(doc, text):
        d = dict(good)
        d[doc] = text
        return d
    cases = (
        ("word", with_doc(c, good[c].replace(word, word.replace("lidar age", "lidar ages"), 1)), None,
         "docs/device-contract.md: DIFFERENT"),
        ("old-line", with_doc(c, good[c].replace(old_line, "## Tick\n", 1)), None,
         "docs/device-contract.md: DIFFERENT"),
        ("row", with_doc(c, good[c].replace(row, "", 1)), plan_text.replace(row, "", 1), "map: rows WRONG"),
        ("clause", with_doc(c, good[c].replace(clause, "kept: \"Single writers\" |", 1)),
         plan_text.replace(clause, "kept: \"Single writers\" |", 1), "A13 quotes clause 'Single writers', not found"),
        ("width", with_doc(t, good[t].replace(heading, long_line + "\n" + heading, 1)),
         plan_text.replace(heading, long_line + "\n" + heading, 1), "ruled lines over 120 characters: [("),
        ("r375-word", with_doc(t, good[t].replace("keeps that code", "keeps its code", 1)), None,
         "docs/trace-format.md: DIFFERENT"),
        ("r375-dropped", with_doc(t, good[t].replace("".join(l + "\n" for l in R375_LINES[t][1]), "", 1)), None,
         "docs/trace-format.md: DIFFERENT"),
    )
    d = os.path.join(OUT, "planted")
    os.makedirs(d, exist_ok=True)
    all_ok = True
    for name, news, ptext, reason in cases:
        for doc, text in news.items():
            if text != good[doc]:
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
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        res = check(good, plan_text, "the expected documents")
    print("unplanted expected documents: A2=%s" % ("PASS" if res else "FAIL"))
    print("PLANTED=%s" % ("PASS" if all_ok and res else "FAIL"))
    return 0


def main(argv):
    if argv == ["--apply"]:
        return apply()
    if argv == ["--planted"]:
        return planted()
    if argv == []:
        check({doc: read_working(doc) for _, doc in DOCS})
        return 0
    if len(argv) == 2 and argv[0] == "--at":
        check({doc: git("show", "%s:%s" % (argv[1], doc)) for _, doc in DOCS}, label="commit %s" % argv[1][:12])
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
