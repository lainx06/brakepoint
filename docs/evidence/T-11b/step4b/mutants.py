#!/usr/bin/env python3
"""T-11b step 4b (NEXT 105 item 3; R375 T11-01 and T11-02): the step's mutants, each one change in the runner's reader
(target/include/run_faults.h), the runner (target/runner/runner.c) or docs/trace-format.md, each run against its named
test in tests/host/test_t11_reader.py (R2, R6-R8) or test_t11b_exit_order.py (X1-X4) on a copy under
build/t11b/mutants4b/ (CLAUDE.md lessons T-04c: a mutant counts only if its named test runs; T-07 M2, M3 and T-01f:
each change is anchored on text that occurs once, tried against the source before the run). The mutants: each 2D
value rule's limit or test loosened (G2-G11), the obstacle count read after the numbers, a 2D value rule skipped in a
v4 file (an order mutant: OR8 would refuse first), the 9 set whatever the earlier code, the attach failure jumping
past the overflow's measure, and the document's sentence changed. The script is step 4's
(docs/evidence/T-11b/step4/mutants.py) with this list, docs/trace-format.md copied as well, and no clone (no named
test reads git); its rules follow. Throwaway evidence code, stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/step4b/mutants.py

For the control and for each mutant: a fresh copy under build/t11b/mutants4b/<name> (a fixed path, emptied first) of
target/, tests/host/, docs/scenario-format.md and docs/trace-format.md. Then the mutant's edits, each refused unless its
old text occurs exactly once in its file; then each named test by itself in the copy, `python3 -I -B -W
ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p <module> -k <Class.method>`,
environment PATH and HOME only. The tests build their drivers with gcc into fresh temporary folders, so every run is a
clean build.
  control  every named test, on an unmutated copy: each must run and pass (`... ok`, OK);
  mutant   each of its named tests must run and fail: at least one FAIL block for that method whose AssertionError
           line starts with the named tag (lesson T-04c), or holds " : " and the named tag (lesson T-01d); an ERROR (a
           driver that does not build, a crash) is not a catch.
           The tags of every FAIL block's first line are printed.
Prints the copy's mutated file's sha256 and, per run, the command, the result lines, the first FAIL message (cut at
200 characters) and its verdict. Last line: MUTANTS=PASS|FAIL caught=<n>/<m> control=ok|FAIL; exit 0 PASS, 1 FAIL,
2 on a usage fault or an anchor that does not occur once."""

import hashlib
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
OUT = os.path.join(REPO, "build", "t11b", "mutants4b")
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
RF = "target/include/run_faults.h"
RUNNER = "target/runner/runner.c"
DOC = "docs/trace-format.md"
FILES = (RF, RUNNER, DOC)
R2 = ("test_t11_reader.py", "TestSameReason.test_r2_valid_files_accepted", "R2: ")
R6 = ("test_t11_reader.py", "TestSameReason.test_r6_each_2d_value_rule_same_reason", "R6: ")
R7 = ("test_t11_reader.py", "TestSameReason.test_r7_two_faults_same_first_reason", "R7: ")
R8 = ("test_t11_reader.py", "TestSameReason.test_r8_seeded_2d_lines", "R8: ")
X1 = ("test_t11b_exit_order.py", "TestExitOrder.test_x1_attach_failure_jumps_before_the_measure", "X1: ")
X2 = ("test_t11b_exit_order.py", "TestExitOrder.test_x2_later_codes_only_when_rc_is_0", "X2: ")
X3 = ("test_t11b_exit_order.py", "TestExitOrder.test_x3_both_paths_run", "X3: ")
X4 = ("test_t11b_exit_order.py", "TestExitOrder.test_x4_the_document_states_the_order", "X4: ")
GIT_TESTS = ()
COUNT = "            if (n_obstacles == RF_OBSTACLES_MAX) {\n                ok = 0;\n"
NINE = "    if (rc == 0 && launch_overflow) {"
ATTACH = "            rc = attach_rc == -3 ? 2 : 8;   /* 8: HAM's set-up failed, no arm */\n            goto stop;\n"

MUTANTS = (
    ("m-g2-count", "a 17th obstacle accepted (the count test > 16)", RF,
     ((COUNT, COUNT.replace("==", ">")),), (R6,)),
    ("m-g2-order", "the obstacle count read after the numbers (a malformed 17th: obstacle_out_of_range)", RF,
     ((COUNT, COUNT.replace("== RF_OBSTACLES_MAX) {", "== RF_OBSTACLES_MAX && rf_numbers(val, vlen, xy, "
                            "2u * RF_POLY_VERTICES_MAX, &cnt) && cnt >= 6u) {")),), (R6,)),
    ("m-pos-max", "positions up to 100001", RF,
     (("#define RF_POS_MAX_MM 100000u ", "#define RF_POS_MAX_MM 100001u "),), (R6,)),
    ("m-heading", "a heading up to 360000", RF,
     (("#define RF_HEADING_MAX_MDEG 359999u ", "#define RF_HEADING_MAX_MDEG 360000u "),), (R6,)),
    ("m-radius", "the radius read against the position limit", RF,
     (("ok = rf_uint(val, vlen, RF_RADIUS_MAX_MM, &v);", "ok = rf_uint(val, vlen, RF_POS_MAX_MM, &v);"),), (R6,)),
    ("m-yaw-step", "yaw_accel_mrad_s2 without the multiple of 100", RF,
     (("&& v >= RF_YAW_ACCEL_MIN && v % 100u == 0;", "&& v >= RF_YAW_ACCEL_MIN;"),), (R6,)),
    ("m-yaw-min", "yaw_accel_mrad_s2 from 0", RF,
     (("&& v >= RF_YAW_ACCEL_MIN && v % 100u == 0;", "&& v + 100u >= RF_YAW_ACCEL_MIN && v % 100u == 0;"),), (R6,)),
    ("m-g7-even", "an odd count of obstacle numbers accepted", RF,
     (("&cnt) && cnt >= 6u && cnt % 2u == 0;", "&cnt) && cnt >= 6u;"),), (R6,)),
    ("m-g7-min", "an obstacle of four numbers accepted", RF,
     (("&cnt) && cnt >= 6u && cnt % 2u == 0;", "&cnt) && cnt >= 4u && cnt % 2u == 0;"),), (R8,)),
    ("m-trailing-comma", "a trailing comma accepted", RF,
     (("        at++;   /* past the comma */\n",
       "        at++;   /* past the comma */\n        if (at == n) {\n            return 1;\n        }\n"),), (R6,)),
    ("m-numbers-limit", "the list's numbers read against the heading limit", RF,
     (("rf_uint(s + from, at - from, RF_POS_MAX_MM, &out[*count])",
       "rf_uint(s + from, at - from, RF_HEADING_MAX_MDEG, &out[*count])"),), (R6,)),
    ("m-clockwise", "a clockwise obstacle accepted", RF,
     (("                if (turn == 1) {\n", "                if (turn == 3) {\n"),), (R6,)),
    ("m-on-line", "a vertex on an edge's line not counted", RF,
     (("            on |= cross == 0;\n", ""),), (R6,)),
    ("m-goal-order", "a goal with x1 = x2 accepted", RF,
     (("(box[0] >= box[2] || box[1] >= box[3])", "(box[0] > box[2] || box[1] >= box[3])"),), (R6,)),
    ("m-goal-y", "a goal's y order unchecked", RF,
     (("(box[0] >= box[2] || box[1] >= box[3])", "(box[0] >= box[2])"),), (R6,)),
    ("m-goal-count", "a goal of three numbers read (the fourth 0)", RF,
     (("            unsigned box[4];\n", "            unsigned box[4] = {0, 0, 0, 0};\n"),
      ("&cnt) && cnt == 4u;", "&cnt) && cnt >= 3u;")), (R8,)),
    ("m-v4-skip", "the heading's value rule skipped outside a contract-5 file (OR8 refuses first)", RF,
     (("ok = rf_uint(val, vlen, RF_HEADING_MAX_MDEG, &v);",
       "ok = contract != 5u || rf_uint(val, vlen, RF_HEADING_MAX_MDEG, &v);"),), (R7,)),
    ("m-too-strict", "a hexagon refused (at most five vertices)", RF,
     (("#define RF_POLY_VERTICES_MAX 6u ", "#define RF_POLY_VERTICES_MAX 5u "),), (R2,)),
    ("m-x-nine", "the 9 set whatever the earlier code", RUNNER,
     ((NINE, "    if (launch_overflow) {"),), (X2, X3)),
    ("m-x-attach", "the attach failure jumping past the overflow's measure", RUNNER,
     ((ATTACH, ATTACH.replace("goto stop;", "goto report;")),), (X1,)),
    ("m-x-doc", "the document's sentence changed", DOC,
     (("keeps that code, and its EXIT line still shows", "keeps that code, and its EXIT line may show"),), (X4,)),
)


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def git(args):
    p = subprocess.run(["git"] + args, capture_output=True, env=ENV, timeout=600, stdin=subprocess.DEVNULL)
    if p.returncode != 0:
        raise SystemExit("mutants: git %s: exit %d: %s" % (args[0], p.returncode, p.stderr.decode()[:300]))
    return p.stdout.decode()


def overlay(root):
    for sub in ("target", os.path.join("tests", "host")):
        if os.path.lexists(os.path.join(root, sub)):
            shutil.rmtree(os.path.join(root, sub))
        shutil.copytree(os.path.join(REPO, sub), os.path.join(root, sub), ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(os.path.join(REPO, "docs", "scenario-format.md"), os.path.join(root, "docs", "scenario-format.md"))
    shutil.copy2(os.path.join(REPO, "docs", "trace-format.md"), os.path.join(root, "docs", "trace-format.md"))


def copy(name, clone):
    root = os.path.join(OUT, name)
    if os.path.lexists(root):
        shutil.rmtree(root)
    os.makedirs(OUT, exist_ok=True)
    if clone:
        git(["clone", "-q", "--shared", REPO, root])
        print("  copy: a shared clone at %s, then the working tree's files" % git(["-C", root, "rev-parse",
                                                                                     "HEAD"]).strip())
    else:
        os.makedirs(os.path.join(root, "tests"))
        os.makedirs(os.path.join(root, "docs"))
    overlay(root)
    return root


def tag_of(msg):
    """A failure message's tag: its first word."""
    m = re.match(r"([A-Z][A-Za-z0-9]*-[A-Za-z0-9-]*)", msg)
    return m.group(1) if m else "?"


def run_test(root, test):
    module, method, tag = test
    cmd = [sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest", "discover", "-v", "-s",
           "tests/host", "-t", "tests/host", "-p", module, "-k", method]
    p = subprocess.run(cmd, capture_output=True, env=ENV, cwd=root, timeout=3000, stdin=subprocess.DEVNULL)
    text = p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace")
    print("  $ python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p %s -k %s"
          % (module, method))
    short = method.split(".")[1]
    ran = re.search(r"^Ran (\d+) tests? in", text, re.M)
    passed = re.search(r"^%s \(\S+\) \.\.\. ok$" % re.escape(short), text, re.M) is not None
    # each FAIL block's message, to the block's end (lesson T-01d: unittest puts its own text first unless the class
    # sets longMessage = False, and then the message follows " : "; test_t07_form.py's classes do not set it)
    blocks = re.findall(r"^FAIL: %s \(\S+\)[^\n]*\n-+\n((?:.*\n)*?)(?=^(?:=+|-+)$)" % re.escape(short), text, re.M)
    msgs = [b.split("AssertionError: ", 1)[1] if "AssertionError: " in b else "" for b in blocks]
    fails = [m.split("\n", 1)[0] for m in msgs]
    errors = re.findall(r"^ERROR: (\S+)", text, re.M)
    print("    exit %d, ran %s, %s, FAIL blocks %d, ERROR blocks %d" % (
        p.returncode, ran.group(1) if ran else "?", "ok" if passed else "not ok", len(fails), len(errors)))
    tagged = [m for m in msgs if m.startswith(tag) or " : " + tag in m]
    if fails:
        print("    first FAIL message: %s" % fails[0][:200])
        print("    FAIL tags: %s; with the named tag %r: %d" % (" ".join(sorted({tag_of(f) for f in fails})), tag,
                                                                    len(tagged)))
    return {"ran": ran is not None and int(ran.group(1)) >= 1, "ok": passed and p.returncode == 0,
            "caught": p.returncode != 0 and not errors and len(tagged) >= 1}


def needs_clone(tests):
    return any(t[0] in GIT_TESTS for t in tests)


def main(argv):
    if argv:
        print(__doc__, file=sys.stderr)
        return 2
    if any(k.startswith("GIT_") for k in os.environ):
        print("mutants: refusing: a GIT_* variable is set (R43)")
        return 2
    for p in FILES:
        print("mutants: working tree %s sha256 %s" % (p, sha(os.path.join(REPO, p))))
    for name, _, path, edits, _ in MUTANTS:   # every anchor tried before any run (lesson T-01f)
        with open(os.path.join(REPO, path), encoding="utf-8") as f:
            text = f.read()
        for old, _ in edits:
            if text.count(old) != 1:
                print("%s: refusing: its old text occurs %d times in %s: %r" % (name, text.count(old), path, old))
                return 2
    named = sorted({t[:2] for m in MUTANTS for t in m[4]})
    control = True
    for clone in (False, True):
        tests = [t for t in named if (t[0] in GIT_TESTS) == clone]
        if not tests:   # step 4b: no named test reads git, so no clone is made
            continue
        root = copy("control-clone" if clone else "control", clone)
        print("control%s: the unmutated copy, every named test" % (" (clone)" if clone else ""))
        control = all([run_test(root, t + ("",))["ok"] for t in tests]) and control
        if clone:
            shutil.rmtree(root)
    print("control: %s" % ("ok" if control else "FAIL"))
    caught = 0
    for name, what, path, edits, tests in MUTANTS:
        root = copy(name, needs_clone(tests))
        f = os.path.join(root, path)
        with open(f, encoding="utf-8") as fh:
            text = fh.read()
        for old, new in edits:
            text = text.replace(old, new)
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(text)
        print("%s (%s): %s sha256 %s" % (name, what, path, sha(f)))
        res = [run_test(root, t) for t in tests]
        ok = all(r["ran"] and r["caught"] for r in res)
        caught += ok
        print("%s: %s by %s" % (name, "CAUGHT" if ok else "NOT CAUGHT", ", ".join("%s %s %s" % (
            t[0][:-3], t[1], t[2].rstrip(": ")) for t in tests)))
        if needs_clone(tests):
            shutil.rmtree(root)
    good = control and caught == len(MUTANTS)
    print("MUTANTS=%s caught=%d/%d control=%s" % ("PASS" if good else "FAIL", caught, len(MUTANTS),
                                                  "ok" if control else "FAIL"))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
