#!/usr/bin/env python3
"""T-03c (plan section 1, R116 and R120; R125 Q4): the refactor commit moved two pieces of lab_test.c into lab_judge.h
without changing what they do, so that the rulings' tests can be shown red on that commit. This compares them token
for token, from git objects (nothing in the working copy is read):

    python3 -I docs/evidence/T-03c/refactor_check.py OLD NEW      (OLD 7f0e136, NEW the refactor commit)

1. common()'s two motor-witness loops in OLD's target/tests/lab_test.c against lj_witness_check's in NEW's
   target/include/lab_judge.h, after the only renames the move needs: note(...) -> lj_note(cx, ...),
   worsen(V_X) -> lj_worsen(cx, LJ_X), and the `note_hashes(r, hex);` lines dropped (the caller still makes them: 2.).
2. NEW's common() calls lj_witness_check and on a non-zero return notes the hashes and returns -1, where OLD's loops
   did both at each of their two returns.
3. read_probes()'s loop in OLD against lj_probe_read's in NEW (the buffer is named b there, buf here), and NEW's
   read_probes() calls lj_probe_read with the same arguments.
4. NEW's lj_witness_check and lj_probe_read read nothing else: `enforcing` and `cx` only appear in `(void)` casts.
A CHECK line per claim; exit 0 only if every CHECK passes.
"""

import re
import subprocess
import sys

bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        bad = 1


def show(commit, path):
    env = {"PATH": "/usr/bin:/bin"}
    return subprocess.run(["git", "--no-replace-objects", "show", "%s:%s" % (commit, path)], capture_output=True,
                          text=True, check=True, env=env).stdout


def strip_comments(code):
    return re.sub(r"/\*.*?\*/", " ", code, flags=re.S)


def body(code, signature):
    start = code.index(signature)
    i = code.index("{", start)
    depth = 0
    for j in range(i, len(code)):
        depth += {"{": 1, "}": -1}.get(code[j], 0)
        if depth == 0:
            return code[i + 1:j]
    raise ValueError(signature)


def tokens(code):
    return re.findall(r"[A-Za-z_][A-Za-z_0-9]*|\d+|->|==|!=|>=|<=|&&|\|\||\+\+|\"(?:[^\"\\]|\\.)*\"|'.'|\S", code)


def witness_loops(old_common):
    """The two `for (size_t i = 0; i < t->nevs; i++)` loops of OLD's common(), with their text."""
    starts = [m.start() for m in re.finditer(r"for \(size_t i = 0; i < t->nevs; i\+\+\)", old_common)]
    loops = []
    for s in starts:
        i = old_common.index("{", s)
        depth = 0
        for j in range(i, len(old_common)):
            depth += {"{": 1, "}": -1}.get(old_common[j], 0)
            if depth == 0:
                loops.append(old_common[s:j + 1])
                break
    return loops


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    old, new = argv[1], argv[2]
    old_lab = strip_comments(show(old, "target/tests/lab_test.c"))
    new_lab = strip_comments(show(new, "target/tests/lab_test.c"))
    new_judge = strip_comments(show(new, "target/include/lab_judge.h"))
    print("OLD %s, NEW %s" % (old, new))

    loops = witness_loops(body(old_lab, "static int common("))
    check(len(loops) == 2, "OLD's common() has the two motor-witness loops (%d found)" % len(loops))
    moved = "\n".join(loops)
    moved = re.sub(r"\n\s*note_hashes\(r, hex\);[^\n]*", "", moved)
    moved = re.sub(r"\bnote\(", "lj_note(cx, ", moved)
    moved = re.sub(r"\bworsen\(V_(FAIL|INC)\)", r"lj_worsen(cx, LJ_\1)", moved)
    wc = body(new_judge, "static inline int lj_witness_check(")
    wc_loops = wc[wc.index("for (size_t i"):wc.rindex("return 0;")]
    check(tokens(moved) == tokens(wc_loops), "lj_witness_check's loops are OLD's, token for token, after the renames")
    check(tokens(wc) == ["(", "void", ")", "enforcing", ";"] + tokens(wc_loops) + ["return", "0", ";"],
          "lj_witness_check holds nothing else: (void)enforcing; the loops; return 0;")

    nc = body(new_lab, "static int common(")
    check(re.search(r"if \(lj_witness_check\(&cx, t, !policy_gen\) != 0\) \{\s*note_hashes\(r, hex\);\s*return -1;\s*\}"
                    r"\s*return 0;\s*$", nc) is not None,
          "NEW's common() ends: lj_witness_check, and on non-zero note_hashes(r, hex); return -1; else return 0")
    check(nc.count("t->nevs") == 0, "NEW's common() no longer walks t->evs itself")

    orp = body(old_lab, "static size_t read_probes(")
    m = re.search(r"for \(char \*l = strtok_r\(b, .*?\n    \}", orp, re.S)
    check(m is not None, "OLD's read_probes() has its reading loop")
    pr = body(new_judge, "static inline size_t lj_probe_read(")
    m2 = re.search(r"for \(char \*l = strtok_r\(buf, .*?\n    \}", pr, re.S)
    check(m2 is not None, "NEW's lj_probe_read has the reading loop")
    if m and m2:
        check(tokens(m.group(0).replace("strtok_r(b,", "strtok_r(buf,")) == tokens(m2.group(0)),
              "lj_probe_read's loop is OLD's read_probes loop, token for token (b renamed buf)")
    check(tokens(pr) == tokens("char *save = NULL; size_t np = 0; (void)cx;") + tokens(m2.group(0) if m2 else "") +
          tokens("return np;"), "lj_probe_read holds nothing else: save, np, (void)cx, the loop, return np")
    nrp = body(new_lab, "static size_t read_probes(")
    check("np = lj_probe_read(&cx, b, probes, max);" in nrp and "strtok_r" not in nrp,
          "NEW's read_probes() calls lj_probe_read(&cx, b, probes, max) and no longer loops itself")
    print("refactor check: %s" % ("PASS" if bad == 0 else "FAIL"))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv))
