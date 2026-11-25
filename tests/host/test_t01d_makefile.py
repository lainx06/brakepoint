"""T-01d (plan docs/evidence/T-01d/plan.md section 2, ruling R276; card scope 7 and A3): the Makefile's assignments,
and the frozen readers with the new stamp lines.

  M    reads this repository's Makefile and prints every assignment without `override`; the list must be the seven
       inputs (A3: a plain `:=` seeded into a copy of the Makefile makes it fail, shown once in the evidence)
  Mr   the reader on a text holding every assignment form (a control that it sees each form)
  Mx   the reader against GNU make's own database (`make -p help` in a scratch copy, with a minimal environment so
       no value of the caller's is printed): every variable make reports as set in the Makefile, and how
  M2   a scratch build's program_sha256 lines inserted into a copy of a committed matrix run: evidence.run_problems()
       and host/a6_check.py (both frozen) give the same results as on the unchanged copy (T-01c T17c's method)
  M3   manifest-check's line rules on every committed deploy-manifest.txt (read from git's tree, not the working tree)
Red on the start commit bb0ef31, green after (Mr is a control). Every failure message starts with its tag."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "host"))
import build_tools  # noqa: E402
from scratch_repo import ScratchRepo  # noqa: E402

INPUTS = {"PROFILE", "MUTANT", "SECPOL_MODE", "CTRL", "NAME", "RUN", "RUN_DIR"}
MODS = r"(?:(?:override|export|private)\s+)*"
ASSIGN_RE = re.compile(r"^(?:(?P<targets>[^:#=\s][^:#=]*?)\s*:(?![:=])\s*)?(?P<mods>" + MODS +
                       r")(?P<name>[A-Za-z_.][A-Za-z0-9_.%-]*)\s*(?P<op>:::=|::=|:=|\?=|\+=|!=|=)")
DEFINE_RE = re.compile(r"^(?P<mods>" + MODS + r")define\s+(?P<name>[A-Za-z_.][A-Za-z0-9_.%-]*)")
CONDITIONAL_RE = re.compile(r"^(ifeq|ifneq|ifdef|ifndef|else|endif)\b")


def assignments(text):
    """[(line, name, op, override, target_specific)] for every assignment of a makefile's text: continued lines joined,
    recipe lines (a tab first), comments, conditionals and define bodies skipped."""
    raw = text.split("\n")
    out, i, in_define = [], 0, False
    while i < len(raw):
        start, line = i + 1, raw[i]
        while line.endswith("\\") and i + 1 < len(raw):
            i += 1
            line = line[:-1] + " " + raw[i]
        i += 1
        if in_define:
            if line.strip() == "endef":
                in_define = False
            continue
        if line.startswith("\t"):
            continue
        s = line.strip()
        if not s or s.startswith("#") or CONDITIONAL_RE.match(s):
            continue
        m = DEFINE_RE.match(s)
        if m:
            out.append((start, m.group("name"), "define", "override" in m.group("mods").split(), False))
            in_define = True
            continue
        m = ASSIGN_RE.match(s)
        if m:
            out.append((start, m.group("name"), m.group("op"), "override" in m.group("mods").split(),
                        m.group("targets") is not None))
    return out


def unguarded(text):
    return sorted({n for _, n, _, guarded, _ in assignments(text) if not guarded})


def makefile():
    with open(os.path.join(REPO, "Makefile"), encoding="utf-8") as f:
        return f.read()


def no_git_env():
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


class M(unittest.TestCase):
    longMessage = False

    def test_m_only_the_inputs_lack_override(self):
        found = [(l, n, op) for l, n, op, guarded, _ in assignments(makefile()) if not guarded]
        print("\nM: the Makefile's assignments without override (line, name, operator):")
        for l, n, op in found:
            print("M:   %4d %s %s" % (l, n, op))
        names = sorted({n for _, n, _ in found})
        print("M: names: %s" % " ".join(names))
        self.assertEqual(names, sorted(INPUTS), "M: %d names without override, not the seven inputs: %s"
                         % (len(names), " ".join(sorted(set(names) - INPUTS))))


FORMS = """A := 1
override B := 2
C ?= 3
D += 4
E != echo 5
F = 6
G ::= 7
export H := 8
override export I := 9
t u: J := 10
t: override K := 11
define L
body := not an assignment
endef
override define N
endef
O := a \\
     b
  P := 12
\tQ := 13
# R := 14
ifeq ($(A),1)
  S := 15
endif
export CTRL NAME
.PHONY: help
target: prerequisite
"""


class Mr(unittest.TestCase):
    longMessage = False

    def test_mr_the_reader_sees_every_form(self):
        got = {(n, guarded, ts) for _, n, _, guarded, ts in assignments(FORMS)}
        want = {("A", False, False), ("B", True, False), ("C", False, False), ("D", False, False), ("E", False, False),
                ("F", False, False), ("G", False, False), ("H", False, False), ("I", True, False), ("J", False, True),
                ("K", True, True), ("L", False, False), ("N", True, False), ("O", False, False), ("P", False, False),
                ("S", False, False)}
        self.assertEqual(got, want, "Mr: the reader missed or misread a form: missed %r, extra %r"
                         % (sorted(want - got), sorted(got - want)))


BLOCK_FIRST = "# T-01f (scope 1, ruling R286 A1):"
BLOCK_LAST = "# (end of T-01f's parse-time block)"


def without_block(text):
    """T-01f (R288 Q1): the Makefile without its parse-time block (the line starting BLOCK_FIRST to the line
    BLOCK_LAST), which refuses -p before make reads the rest; refused unless the block is there, its two lines once
    each and in order. The copy differs from the Makefile by exactly those lines."""
    lines = text.split("\n")
    first = [i for i, l in enumerate(lines) if l.startswith(BLOCK_FIRST)]
    last = [i for i, l in enumerate(lines) if l == BLOCK_LAST]
    if len(first) != 1 or len(last) != 1 or last[0] < first[0]:
        raise AssertionError("Mx: the Makefile has no T-01f block (its first and last lines once each, in order)")
    return "\n".join(lines[:first[0]] + lines[last[0] + 1:])


def make_database(root):
    """GNU make's database for `make -p -n help` in a scratch copy, with a minimal environment: {name: kind} for every
    variable set in the Makefile, kind 'override' or 'file' (make's own comment above each). T-01f (R288 Q1): the copy's
    Makefile is the Makefile without T-01f's parse-time block, which refuses -p; -n prints help's recipe instead of
    running it (its first command, make-caller, refuses -p too)."""
    r = ScratchRepo(root)
    with open(r.path("Makefile"), encoding="utf-8") as f:
        text = f.read()
    with open(r.path("Makefile"), "w", encoding="utf-8") as f:
        f.write(without_block(text))
    env = {"PATH": "/usr/bin:/bin", "HOME": root, "LANG": "C"}
    p = subprocess.run(["make", "-p", "-n", "help"], cwd=r.repo, env=env, capture_output=True, text=True, timeout=120)
    if p.returncode != 0:
        raise AssertionError("Mx: make -p help failed\n" + p.stdout[-2000:] + p.stderr)
    out, lines = {}, p.stdout.split("\n")
    for i, line in enumerate(lines[:-1]):
        kind = "override" if line.startswith("# 'override' directive (from 'Makefile', line ") else \
            "file" if line.startswith("# makefile (from 'Makefile', line ") else None
        if kind:
            if re.match(r"^[^\s:=]+: ", lines[i + 1]):
                continue   # a target-specific variable (`target: PATH := ...`): the reader marks those apart
            m = re.match(r"^(?:define )?([^\s:=]+)", lines[i + 1])
            if m:
                out[m.group(1)] = kind
    return out


# Names make's database lists as set in the Makefile that no assignment there sets: the ones make sets itself while it
# reads it (the last $(shell)'s status, the makefile list, GNUMAKEFLAGS emptied once merged into MAKEFLAGS), and the
# names of the Makefile's `unexport` lines (make records them there, empty, when they are not in the environment)
MAKE_OWN = {".SHELLSTATUS", "MAKEFILE_LIST", "GNUMAKEFLAGS"}


def unexported(text):
    return {w for l in text.split("\n") if l.startswith("unexport ") for w in l.split()[1:] if not w.startswith("$")}


class Mx(unittest.TestCase):
    longMessage = False

    def test_mx_the_reader_agrees_with_makes_database(self):
        with tempfile.TemporaryDirectory() as t:
            db = make_database(os.path.join(t, "s"))
        skip = MAKE_OWN | unexported(makefile())
        db = {n: k for n, k in db.items() if n not in skip}
        reader = {}
        for _, n, _, guarded, ts in assignments(makefile()):
            if not ts:
                reader[n] = reader.get(n, True) and guarded
        self.assertTrue(db, "Mx: make -p printed no variable of the Makefile")
        missing = sorted(set(db) - set(reader))
        self.assertEqual(missing, [], "Mx: make reports variables the reader does not see: %s" % " ".join(missing))
        plain_in_make = sorted(n for n, k in db.items() if k == "file")
        print("\nMx: make reports %d variables set in the Makefile; without override: %s"
              % (len(db), " ".join(plain_in_make)))
        both = sorted(set(plain_in_make) | {n for n in reader if not reader[n]})
        self.assertEqual(both, sorted(INPUTS), "Mx: make and the reader list %d names without override, not the "
                         "seven inputs: %s" % (len(both), " ".join(sorted(set(both) - INPUTS))))
        self.assertTrue(unexported(makefile()), "Mx: the Makefile has no unexport line (the names skipped above)")


class M2(unittest.TestCase):
    longMessage = False

    def test_m2_the_frozen_readers_skip_the_program_lines(self):
        import test_t01c_frozen_readers as t17
        with tempfile.TemporaryDirectory() as t:
            r = ScratchRepo(os.path.join(t, "scratch"))
            for target in (["target"], ["image", "PROFILE=hello"]):
                rc, out = r.make(*target)
                self.assertEqual(rc, 0, "M2: the scratch make %s failed\n%s" % (" ".join(target), out))
            prog = [l for l in r.manifest().split("\n") if l.startswith("program_sha256")]
            self.assertTrue(prog, "M2: the scratch build wrote no program_sha256 line")
            run_id = os.path.basename(t17.MATRIX_RUN)
            control, changed = os.path.join(t, "control"), os.path.join(t, "changed")
            for d in (control, changed):
                shutil.copytree(t17.MATRIX_RUN, os.path.join(d, run_id))
            data = t17.insert_lines(os.path.join(changed, run_id), prog, [])
            for l in prog:
                self.assertIn(l.encode("latin-1"), data, "M2: line not inserted: %s" % l)
            locks = os.path.join(REPO, "locks")
            self.assertEqual(t17.evidence.run_problems(os.path.join(changed, run_id), locks),
                             t17.evidence.run_problems(os.path.join(control, run_id), locks),
                             "M2: evidence.run_problems() differs with the program lines")
            self.assertEqual(t17.a6(changed, run_id), t17.a6(control, run_id),
                             "M2: host/a6_check.py differs with the program lines")


class M3(unittest.TestCase):
    longMessage = False

    def test_m3_every_committed_manifest_passes_the_line_rules(self):
        self.assertTrue(hasattr(build_tools, "manifest_line_problems"),
                        "M3: host/build_tools.py has no manifest_line_problems (no manifest check)")
        git = ["/usr/bin/git", "-C", REPO]
        names = subprocess.run(git + ["ls-tree", "-r", "--name-only", "HEAD", "--", "docs/evidence"],
                               capture_output=True, text=True, timeout=120, env=no_git_env()).stdout.split("\n")
        manifests = [n for n in names if n.endswith("/deploy-manifest.txt")]
        print("\nM3: %d committed deploy-manifest.txt files (git ls-tree HEAD)" % len(manifests))
        self.assertGreater(len(manifests), 100, "M3: the listing of committed manifests is short: %d" % len(manifests))
        bad = []
        for n in manifests:
            blob = subprocess.run(git + ["cat-file", "blob", "HEAD:" + n], capture_output=True, timeout=120,
                                  env=no_git_env()).stdout
            self.assertTrue(blob, "M3: %s is empty" % n)
            p = build_tools.manifest_line_problems(blob.decode("utf-8", "surrogateescape"))
            if p:
                bad.append("%s: %s" % (n, "; ".join(p)))
        self.assertEqual(bad, [], "M3: committed manifests the rules refuse:\n" + "\n".join(bad))


if __name__ == "__main__":
    unittest.main()
