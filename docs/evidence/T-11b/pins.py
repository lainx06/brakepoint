#!/usr/bin/env python3
"""T-11b plan (NEXT 102 item 3; CLAUDE.md, T-11's lessons: list by script every test and ruling that pins a file before
planning a change to it). Reads only; writes nothing but its standard output.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/pins.py

The files the plan changes (TARGETS). For each, six lists, from git's committed tree at HEAD (git ls-files and the
working files of those paths; the plan's own folder docs/evidence/T-11b/ is left out):
  L  literals: every str constant of a Python test or evidence script (tests/**/*.py, host/*.py, tools/**/*.py,
     docs/evidence/**/*.py) that occurs verbatim in the target: for a code file, 12 or more characters holding one of
     ( ; = -> % [ { (T-17's anchors.py rule); for a document, 20 or more characters of any kind. Each with the target
     line it starts on, its count in the target and the script lines that hold it. A target's own literals are not
     counted against itself.
  N  naming files: every tracked script, test, Makefile or document (runs/ folders left out) that names the target's
     file name, with its count of such lines.
  W  whole-file and blob pins: lines that hash a file, read a git blob, or compare a commit's copy (sha256, hashlib,
     git show, cat-file, ls-tree, blob, 1dd684d), in naming files of class S, C or H (below).
  T  tails and counts: lines that take a tail, a last line or a line count (splitlines()[-, [-n:], .endswith(,
     len(lines), wc -l, tail -), in naming files of class S, C or H.
  R  rulings: lines of docs/tasks/*.md, docs/spec-v1.md and CLAUDE.md that name the target's file name together with
     one of: byte for byte, word for word, verbatim, unchanged, line for line, as it is, exactly, SAME.
  F  folder walks (once, not per target): lines of Python and shell files that glob or walk a folder of scenario files
     or target/tests (*.scn, fixtures, target/tests), since the plan adds scenario files and programs there.
  P  patch contexts: every hunk of a tracked .patch or .diff whose +++ path is a target, located in today's file by
     its old text (context and removed lines, exactly): the line range it covers now, or NOT FOUND (CLAUDE.md, T-07: a
     committed mutant patch applied with --fuzz=0 pins its context lines; new code goes outside them).
Each script is marked with its class: S the suite runs it (tests/, docs/evidence/*/tools/), C a close of this card
runs it (R373 item 4's identities, the baseline gate), H lab code (host/, tools/, Makefile), E another card's evidence
record (R201: a record of its card's close; listed in L and N only). Prints counts first, then each list. Exit 0 when it ran; 2 when a target is missing."""

import ast
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
TARGETS = ("docs/device-contract.md", "docs/scenario-format.md", "docs/trace-format.md",
           "target/include/sim_scenario.h", "target/include/sim_core.h", "target/sim/simd.c",
           "target/include/run_faults.h", "tests/host/sim_model.py")
OWN = "docs/evidence/T-11b/"
CODE_MARKS = ("(", ";", "=", "->", "%", "[", "{")
W_RE = re.compile(r"sha256|hashlib|git[\"', ]+(?:--no-replace-objects[\"', ]+)?(?:-C[\"', ]+\S+[\"', ]+)?show|"
                  r"cat-file|ls-tree|\bblob\b|1dd684d")
T_RE = re.compile(r"splitlines\(\)\[-|\[-[0-9]+:\]|\.endswith\(|len\(lines\)|wc -l|tail -|\.count\(\"\\n\"\)")
R_RE = re.compile(r"byte for byte|word for word|verbatim|unchanged|line for line|as it is|exactly|\bSAME\b")
F_RE = re.compile(r"(glob|listdir|scandir|os\.walk|ls-files|\bls\b|find )[^\n]*(\.scn|fixtures|target/tests)|"
                  r"(\.scn|fixtures|target/tests)[^\n]*(glob|listdir|scandir|os\.walk|ls-files)")


CLOSE = ("docs/evidence/T-15/identity.py", "docs/evidence/T-16/identity.py", "host/baseline_gate.py")


def klass(n):
    if n.startswith("tests/") or re.match(r"^docs/evidence/[^/]+/tools/", n):
        return "S"
    if n in CLOSE:
        return "C"
    if n.startswith(("host/", "tools/")) or n == "Makefile":
        return "H"
    return "E"


def tracked():
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO, "ls-files", "-z"], capture_output=True, check=True)
    return [n for n in p.stdout.decode("utf-8").split("\0") if n]


def read(n):
    with open(os.path.join(REPO, n), encoding="utf-8", errors="replace") as f:
        return f.read()


def patch_hunks(files, texts):
    out = []
    for n in files:
        if not n.endswith((".patch", ".diff")):
            continue
        lines = read(n).split("\n")
        target, i = None, 0
        while i < len(lines):
            l = lines[i]
            if l.startswith("+++ "):
                path = l[4:].split("\t")[0]
                path = path[2:] if path.startswith(("a/", "b/")) else path
                target = path if path in texts else None
                i += 1
                continue
            if l.startswith("@@") and target is not None:
                old, j = [], i + 1
                while j < len(lines) and not lines[j].startswith(("@@", "diff ", "--- ", "+++ ")):
                    h = lines[j]
                    if h.startswith((" ", "-")):
                        old.append(h[1:])
                    elif h == "":
                        old.append("")
                    j += 1
                while old and old[-1] == "":
                    old.pop()
                block = "\n".join(old)
                x = texts[target]
                at = x.find(block + "\n") if block else -1
                if at < 0:
                    where = "NOT FOUND"
                else:
                    a = x[:at].count("\n") + 1
                    where = "%s:%d-%d%s" % (target, a, a + len(old) - 1,
                                            "" if x.count(block + "\n") == 1 else " (found %d times)" % x.count(block + "\n"))
                out.append("%s %s: %s" % (n, l.split("@@")[1].strip(), where))
                i = j
                continue
            i += 1
    return out


def main():
    for t in TARGETS:
        if not os.path.isfile(os.path.join(REPO, t)) or os.path.getsize(os.path.join(REPO, t)) == 0:
            print("pins: missing or empty target %s" % t)
            return 2
    files = [n for n in tracked() if not n.startswith(OWN) and "/runs/" not in n]
    py = [n for n in files if n.endswith(".py") and n.startswith(("tests/", "host/", "tools/", "docs/evidence/"))]
    sh = [n for n in files if n.endswith(".sh")]
    texts = {t: read(t) for t in TARGETS}
    head = subprocess.run(["git", "--no-replace-objects", "-C", REPO, "rev-parse", "HEAD"], capture_output=True,
                          text=True, check=True).stdout.strip()
    print("pins: HEAD %s; tracked files read %d (Python %d, shell %d); targets %d" % (
        head, len(files), len(py), len(sh), len(TARGETS)))

    lits, unread = {}, []
    for n in py:
        try:
            tree = ast.parse(read(n))
        except (SyntaxError, ValueError) as e:
            unread.append("%s (%s)" % (n, type(e).__name__))
            continue
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
                continue
            s = node.value
            for t, x in texts.items():
                if n == t:
                    continue
                code = not t.endswith(".md")
                if (code and len(s) >= 12 and any(c in s for c in CODE_MARKS)) or (not code and len(s) >= 20):
                    if s in x:
                        lits.setdefault((t, s), set()).add("%s %s:%d" % (klass(n), n, node.lineno))
    print("pins: Python files unreadable: %d" % len(unread))
    for u in unread:
        print("  UNREADABLE %s" % u)

    naming, wl, tl, rl = {}, {}, {}, {}
    docs = [n for n in files if n.startswith("docs/tasks/") and n.endswith(".md")] + ["docs/spec-v1.md", "CLAUDE.md"]
    for t in TARGETS:
        base = os.path.basename(t)
        for n in files:
            if n == t or n.endswith((".kev", ".bin", ".png", ".jpg", ".gz")):
                continue
            try:
                lines = read(n).split("\n")
            except OSError:
                continue
            hits = [i for i, l in enumerate(lines, 1) if base in l]
            if not hits:
                continue
            naming.setdefault(t, []).append((n, len(hits), klass(n) if n.endswith((".py", ".sh", ".c")) else "-"))
            if (n.endswith((".py", ".sh", ".c")) or n == "Makefile") and klass(n) != "E":
                for i, l in enumerate(lines, 1):
                    if W_RE.search(l):
                        wl.setdefault(t, []).append("%s %s:%d: %s" % (klass(n), n, i, l.strip()[:150]))
                    if T_RE.search(l):
                        tl.setdefault(t, []).append("%s %s:%d: %s" % (klass(n), n, i, l.strip()[:150]))
            if n in docs:
                for i in hits:
                    win = " ".join(lines[max(0, i - 2):i + 1])
                    if R_RE.search(win):
                        rl.setdefault(t, []).append("%s:%d: %s" % (n, i, lines[i - 1].strip()[:160]))

    fl = []
    for n in py + sh + ["Makefile"]:
        for i, l in enumerate(read(n).split("\n"), 1):
            if F_RE.search(l):
                fl.append("%s %s:%d: %s" % (klass(n), n, i, l.strip()[:150]))

    print()
    print("COUNTS (target: L literals (of them held by an S or C script), N naming files, W hash/blob lines, T tail/count "
          "lines, R ruling lines)")
    for t in TARGETS:
        nl = sum(1 for (m, _s) in lits if m == t)
        ns = sum(1 for (m, _s), w in lits.items() if m == t and any(x[0] in "SC" for x in w))
        print("  %-32s L=%-4d (S/C %-4d) N=%-4d W=%-4d T=%-4d R=%d" % (
            t, nl, ns, len(naming.get(t, [])), len(wl.get(t, [])), len(tl.get(t, [])), len(rl.get(t, []))))
    print("  folder walks F=%d" % len(fl))
    for t in TARGETS:
        x = texts[t]
        mine = sorted(((s, w) for (m, s), w in lits.items() if m == t), key=lambda e: x.find(e[0]))
        print()
        print("== %s (%d lines)" % (t, x.count("\n")))
        print("-- L %d" % len(mine))
        for s, where in mine:
            line = x[:x.find(s)].count("\n") + 1
            print("  L %s:%d count=%d %r <- %s" % (t, line, x.count(s), s[:110], ", ".join(sorted(where))))
        print("-- N %d" % len(naming.get(t, [])))
        for n, c, k in sorted(naming.get(t, [])):
            print("  N %s %s (%d)" % (k, n, c))
        print("-- W %d" % len(wl.get(t, [])))
        for l in wl.get(t, []):
            print("  W " + l)
        print("-- T %d" % len(tl.get(t, [])))
        for l in tl.get(t, []):
            print("  T " + l)
        print("-- R %d" % len(rl.get(t, [])))
        for l in rl.get(t, []):
            print("  R " + l)
    print()
    pl = patch_hunks(files, texts)
    print("== patch contexts P %d hunks" % len(pl))
    for l in pl:
        print("  P " + l)
    print()
    print("== folder walks F %d" % len(fl))
    for l in fl:
        print("  F " + l)
    return 0


if __name__ == "__main__":
    sys.exit(main())
