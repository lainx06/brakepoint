#!/usr/bin/env python3
"""T-11b: the plan's check at each code step (plan section 9 L and P: "pins.py run again on the changed tree, and every
(file, literal) pair of today's L list still found with the same count"; "no planned line falls inside a found
context"). Throwaway evidence code, stdlib only; uses pins.py's own rules (imported from this folder).

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/pins_check.py [--planted]

"Today's" list is made from the tree of BEFORE (the owner's R375 commit, where T-11b's code steps start), extracted
with git archive into build/t11b/pins/before/ (a fixed folder, emptied first): pins.py's L list (every str constant of
a Python test or evidence script, docs/evidence/T-11b/ and runs/ folders left out, that occurs in a target by pins.py's
rule) and P list (every hunk of a tracked .patch or .diff on a target, located by its old text). Then, for the working
tree: each L pair's count in the working target; each P hunk located again.
  code target  every pair: the same count (any class: S, C, H or E), or a ruled change: exactly a (target, literal,
               count at BEFORE, count now) row of RULED (R379 item 2), listed as "ruled" with its ruling.
  document     every pair: the same count, or (the old document is a prefix of the new one: lines only appended,
               docs/evidence/T-11b/doc_check.py's A2) a larger count whose extra occurrences all lie in the appended
               part, listed as "grew in the addition".
  P            every hunk found before is found now, once, at a range of the same length.
Prints per target the pairs checked, same, grew and changed (each changed pair with its holders), the P result, and
last PINS=PASS or PINS=FAIL. --planted runs the same check with one planted miss per kind (a code literal changed in a
copy of target/include/sim_scenario.h's text; a document's old line changed; a patch context's line changed in a copy
of sim_core.h's text; R379 item 2's third change: a ruled literal one count past its ruled count in a copy of
sim_core.h's text) and prints PLANTED=PASS when each gives PINS=FAIL for its own reason. Exit 0 when it ran."""

import ast
import contextlib
import io
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import pins as P  # noqa: E402

REPO = P.REPO
BEFORE = "481be7ff81b5712f45710280608a606246419a49"
OUT = os.path.join(REPO, "build", "t11b", "pins", "before")
# R379 item 2: the ruled count changes, each exactly (target, literal) -> (count at BEFORE, count now, ruling).
# Any other count, of these pairs or of any other, is a change and fails.
RULED = {("target/include/sim_core.h", "max_lateness_ns="): (2, 3, "R379"),
         ("tests/host/sim_model.py", ".startswith("): (9, 11, "R379")}


def extract():
    if os.path.lexists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    a = subprocess.run(["git", "--no-replace-objects", "-C", REPO, "archive", "--format=tar", BEFORE],
                       capture_output=True, check=True, timeout=300)
    subprocess.run(["tar", "-x", "-C", OUT], input=a.stdout, check=True, timeout=300)
    names = subprocess.run(["git", "--no-replace-objects", "-C", REPO, "ls-tree", "-r", "-z", "--name-only", BEFORE],
                           capture_output=True, check=True, timeout=60).stdout.decode("utf-8").split("\0")
    return [n for n in names if n]


def read(root, n):
    with open(os.path.join(root, n), encoding="utf-8", errors="replace") as f:
        return f.read()


def old_lists(files):
    files = [n for n in files if not n.startswith(P.OWN) and "/runs/" not in n]
    py = [n for n in files if n.endswith(".py") and n.startswith(("tests/", "host/", "tools/", "docs/evidence/"))]
    texts = {t: read(OUT, t) for t in P.TARGETS}
    lits = {}
    for n in py:
        try:
            tree = ast.parse(read(OUT, n))
        except (SyntaxError, ValueError):
            continue
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
                continue
            s = node.value
            for t, x in texts.items():
                code = not t.endswith(".md")
                if n != t and ((code and len(s) >= 12 and any(c in s for c in P.CODE_MARKS)) or
                               (not code and len(s) >= 20)) and s in x:
                    lits.setdefault((t, s), set()).add("%s %s:%d" % (P.klass(n), n, node.lineno))
    saved = P.REPO
    P.REPO = OUT
    try:
        hunks = P.patch_hunks(files, texts)
    finally:
        P.REPO = saved
    return texts, lits, hunks, files


def check(old_texts, lits, old_hunks, files, new_texts):
    ok = True
    for t in P.TARGETS:
        old, new = old_texts[t], new_texts[t]
        pairs = [(s, w) for (m, s), w in lits.items() if m == t]
        same = grew = 0
        changed = []
        ruled = []
        for s, w in pairs:
            a, b = old.count(s), new.count(s)
            if a == b:
                same += 1
            elif t.endswith(".md") and new.startswith(old) and b > a:
                grew += 1
            elif RULED.get((t, s), (None, None, None))[:2] == (a, b):
                ruled.append((s, a, b, w))
            else:
                changed.append((s, a, b, w))
        print("%s: pairs %d, same %d, grew in the addition %d, ruled %d, changed %d%s" % (
            t, len(pairs), same, grew, len(ruled), len(changed), " (the document only appended to)" if
            t.endswith(".md") and new.startswith(old) and new != old else ""))
        for s, a, b, w in ruled:
            print("  RULED count %d -> %d %r (%s) <- %s" % (a, b, s[:110], RULED[(t, s)][2], ", ".join(sorted(w))))
        for s, a, b, w in changed:
            print("  CHANGED count %d -> %d %r <- %s" % (a, b, s[:110], ", ".join(sorted(w))))
        ok = ok and not changed
    saved = P.REPO
    P.REPO = OUT
    try:
        new_hunks = P.patch_hunks(files, new_texts)
    finally:
        P.REPO = saved
    lost = []
    def where(h):   # (first, last, the "found N times" suffix or "")
        r = h.rsplit(": ", 1)[1].rsplit(":", 1)[1]
        rng, _, extra = r.partition(" ")
        a, b = rng.split("-")
        return int(a), int(b), extra

    for o, n in zip(old_hunks, new_hunks):
        if "NOT FOUND" in o:
            continue
        if "NOT FOUND" in n:
            lost.append((o, n))
            continue
        (a1, b1, e1), (a2, b2, e2) = where(o), where(n)
        if b1 - a1 != b2 - a2 or e1 != e2:
            lost.append((o, n))
    print("patch contexts: %d hunks, found before %d, not found before %d (pre-existing), lost now %d" % (
        len(old_hunks), sum("NOT FOUND" not in o for o in old_hunks), sum("NOT FOUND" in o for o in old_hunks),
        len(lost)))
    for o, n in lost:
        print("  LOST before: %s; now: %s" % (o, n))
    for o in old_hunks:
        if "NOT FOUND" in o:
            print("  not found before: %s" % o)
    ok = ok and not lost and len(old_hunks) == len(new_hunks)
    print("PINS=%s" % ("PASS" if ok else "FAIL"))
    return ok


def main(argv):
    if argv not in ([], ["--planted"]):
        print(__doc__, file=sys.stderr)
        return 2
    files = extract()
    old_texts, lits, hunks, files = old_lists(files)
    print("pins_check: BEFORE %s; L pairs %d; P hunks %d" % (BEFORE[:12], len(lits), len(hunks)))
    new_texts = {t: read(REPO, t) for t in P.TARGETS}
    if not argv:
        check(old_texts, lits, hunks, files, new_texts)
        return 0
    scn, core, doc = "target/include/sim_scenario.h", "target/include/sim_core.h", "docs/scenario-format.md"
    lit = "missing key '%s'"
    ctx = "    uint64_t lat = s->sc.lidar_latency_ticks;\n"
    old_line = "## File format\n"
    assert new_texts[scn].count(lit) == 1 and new_texts[core].count(ctx) == 1 and new_texts[doc].count(old_line) == 1
    ruled_lit = "max_lateness_ns="
    assert new_texts[core].count(ruled_lit) == RULED[(core, ruled_lit)][1]
    cases = (("code literal", scn, new_texts[scn].replace(lit, "missing key \"%s\"", 1), "CHANGED count 1 -> 0"),
             ("document line", doc, new_texts[doc].replace(old_line, "## File form\n", 1), "CHANGED count"),
             ("patch context", core, new_texts[core].replace(ctx, "    uint64_t lat = s->sc.lidar_latency_ticks; \n", 1),
              "LOST before"),
             ("third change, a ruled literal past its ruled count (R379 item 2)", core,
              new_texts[core] + "/* max_lateness_ns= */\n", "CHANGED count 2 -> 4 'max_lateness_ns='"))
    all_ok = True
    for name, t, text, reason in cases:
        planted = dict(new_texts)
        planted[t] = text
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            res = check(old_texts, lits, hunks, files, planted)
        caught = not res and reason in buf.getvalue()
        print("planted %s (%s): PINS=%s, its reason %s: %s" % (name, t, "PASS" if res else "FAIL",
                                                                 "found" if reason in buf.getvalue() else "missing",
                                                                 "caught" if caught else "MISSED"))
        all_ok = all_ok and caught
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        res = check(old_texts, lits, hunks, files, {t: read(OUT, t) for t in P.TARGETS})
    print("unplanted: BEFORE's own targets: PINS=%s" % ("PASS" if res else "FAIL"))
    print("PLANTED=%s" % ("PASS" if all_ok and res else "FAIL"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
