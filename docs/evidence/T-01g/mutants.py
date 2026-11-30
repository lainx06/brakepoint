#!/usr/bin/env python3
"""T-01g mutants m1-m10 (plan.md section 2, R316; m10 added after the first try): each new test shown failing on a
mutant of the fix. T-01f's
mutants.py form (docs/evidence/T-01f/mutants.py): in a clean clone of COMMIT (the fix commit) under
build/t01g/mutants/, each mutant is one str.replace in host/build_tools.py or the Makefile whose search text must occur
exactly once (checked before the run); for each, its named tests run (`python3 -I -B -m unittest discover -v ... -k
TEST`, one test at a time, under env -i with named variables only; HOME and TMPDIR folders outside the repository).
A mutant's run counts only if its named test ran (Ran 1 test) and FAILed, and the first line of its first failure
block starts with the test's tag and holds the text this script names for that mutant: the failure comes from what the
mutant changed, not from an earlier refusal. Then every named test runs on the clean fix and must pass. One line per
run, then `mutants: N wrong`.

  env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C python3 -I -B docs/evidence/T-01g/mutants.py COMMIT \\
    > build/t01g/mutants.txt 2>&1 < /dev/null
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
TOP = os.path.join(ROOT, "build", "t01g", "mutants")
GIT = ["/usr/bin/git"]
GIT_ENV = {"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null"}
BT, MK = "host/build_tools.py", "Makefile"
CHAIN, UNITS = "test_t01g_build_chain", "test_t01g_units"
TWICE = "build_tools: refusing: the stamp names the program reference twice"
COND = "    if ctrl not in own or len(have) != 1:   # not the calibration build: the line is appended as before T-01g\n"

# (id, file, search text, replacement, [(module, test, tag, the text its first failure line must hold)])
MUTANTS = [
    ("m1", BT, COND, "    if True:   # mutant m1: never the calibration case\n",
     [(CHAIN, "test_gc0_the_calibration_build", "GC0",
       "make image PROFILE=matrix exited 2, not 0; its refusing lines: " + TWICE),
      (CHAIN, "test_gc0m_the_calibration_build_through_make_matrix", "GC0m",
       "exited 2, not 0 (the runner ran 0 time(s)); its refusing lines: " + TWICE),
      (UNITS, "test_gu1_the_calibration_case_equal_hashes", "GU1", "matrix-program printed 'program_sha256 ")]),
    ("m2", BT, COND, "    if len(have) != 1:   # mutant m2: no own-source condition\n",
     [(CHAIN, "test_gs2c_ctrl_a_copy_outside_the_source_groups", "GS2c", "make image PROFILE=matrix exited 0, not 2"),
      (CHAIN, "test_gs2b_name_not_a_lab_program", "GS2b",
       "make matrix-ctl exited 2, not 0; its refusing lines: build_tools: refusing: the calibration build's ctl-x has "
       "sha256 "),
      (UNITS, "test_gu3_ctrl_not_the_programs_own_source", "GU3", "matrix-program printed '', not 'program_sha256 ")]),
    ("m3", BT, "    if m.group(1) != have[0]:\n", "    if False:   # mutant m3: no SHA-256 comparison\n",
     [(CHAIN, "test_gc1_a_rebuilt_binary_that_differs", "GC1",
       "make matrix-ctl exited 0, not 2 (make image PROFILE=matrix exited 2; its refusing lines: build_tools: "
       "refusing: build/target/x86_64/reference has sha256 "),
      (UNITS, "test_gu2_the_calibration_case_different_hashes", "GU2", "matrix-program exited 0, not 1")]),
    ("m4", BT, "    if m.group(1) != have[0]:\n",
     "    if m.group(1) != [x.group(1) for x in map(PROGRAM_LINE_RE.match, stamp_lines) if x][0]:   # mutant m4\n",
     [(CHAIN, "test_gc0_the_calibration_build", "GC0",
       "make matrix-ctl exited 2, not 0; its refusing lines: build_tools: refusing: the calibration build's reference "
       "has sha256 "),
      (UNITS, "test_gu1_the_calibration_case_equal_hashes", "GU1",
       "matrix-program exited 1, not 0; stderr begins: build_tools: refusing: the calibration build's")]),
    ("m5", BT, '    stamp_lines = lines_of(read_text(stamp, "the stamp"))\n',
     '    stamp_lines = lines_of(read_text(stamp, "the stamp"))\n'
     '    stamp_programs(read_text(stamp, "the stamp"))   # mutant m5: every program line checked here\n',
     [(CHAIN, "test_gs2m_a_malformed_program_line", "GS2m",
       'make matrix-ctl exited 2, not 0; its refusing lines: build_tools: refusing: the stamp has a malformed program '
       'line: "program_sha256 xyz hello"'),
      (UNITS, "test_gu5_a_malformed_line_for_name", "GU5",
       "matrix-program exited 1, not 0; stderr begins: build_tools: refusing: the stamp has a malformed")]),
    ("m6", BT, "len(have) != 1:", "len(have) > 1:",
     [(UNITS, "test_gu4_not_exactly_one_stamp_line_for_name", "GU4",
       "matrix-program exited 1, not 0; stderr begins: Traceback (most recent call last):")]),
    ("m7", BT, "    m = PROGRAM_LINE_RE.match(new[0]) if len(new) == 1 else None\n    if m is None or m.group(2) != name:\n",
     "    m = PROGRAM_LINE_RE.match(new[0]) if new else None   # mutant m7: no count, no name\n    if m is None:\n",
     [(UNITS, "test_gu6_the_elf_check_output_not_one_line_for_name", "GU6", "matrix-program exited 0, not 1")]),
    ("m8", BT, COND,
     '    if not any(l.startswith("program_sha256") for l in stamp_lines):   # mutant m8\n        return []\n' + COND,
     [(CHAIN, "test_gs2n_no_program_line", "GS2n",
       "make image's build_tools lines, up to the first ';', are ['build_tools: refusing: the stamp has no "
       "program_sha256 line (run make target again)']")]),
    ("m9", MK, "\t  cat $(BUILD)/target/matrix-program.txt\n", "\t  : mutant m9: nothing from matrix-program\n",
     [(CHAIN, "test_gk_the_honest_ctl_x_build", "GK",
       "make image PROFILE=matrix exited 2, not 0; its refusing lines: build_tools: refusing: build/target/x86_64 "
       "holds ctl-x, which the stamp's program list for it does not name")]),
    # m10 (not in the plan's table; added after the first try, mutants-try1.txt, named no mutant for GU7): the
    # argument count checked one short, so four arguments (no GROUP) are read as a case with no own source
    ("m10", BT, "    if len(args) < 5:\n", "    if len(args) < 4:   # mutant m10\n",
     [(UNITS, "test_gu7_arguments_and_an_unreadable_stamp", "GU7", "matrix-program exited 0, not 1")]),
]


def git(*args, cwd=None):
    return subprocess.run(GIT + list(args), cwd=cwd, env=GIT_ENV, capture_output=True, text=True, timeout=300,
                          check=True).stdout


def run_test(repo, module, test, home, tmp):
    """(unittest's exit status, the Ran count, the first line of the first failure block, its kind)"""
    p = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest", "discover",
                        "-v", "-s", "tests/host", "-t", "tests/host", "-p", module + ".py", "-k", test], cwd=repo,
                       env={"PATH": "/usr/bin:/bin", "HOME": home, "LC_ALL": "C", "TMPDIR": tmp},
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=1200)
    out = p.stdout + p.stderr
    ran = re.findall(r"(?m)^Ran (\d+) tests? in ", out)
    m = re.search(r"(?ms)^(FAIL|ERROR): %s \(.*?\)\n-{20,}\n(.*?)(?=^={20,}|^-{20,}\nRan |\Z)" % re.escape(test), out)
    first, kind = "", "none"
    if m:
        kind = m.group(1)
        body = m.group(2).strip().splitlines()
        first = next((l for l in body if re.match(r"^\w*(Error|Exception)\b", l)), body[-1] if body else "")
    return p.returncode, (ran[0] if ran else "0"), first, kind


def main(argv):
    if len(argv) != 1:
        print("usage: mutants.py COMMIT")
        return 2
    commit = git("-C", ROOT, "rev-parse", "--verify", "-q", argv[0] + "^{commit}").strip()
    if os.path.lexists(TOP):
        shutil.rmtree(TOP)
    os.makedirs(TOP)
    repo = os.path.join(TOP, "repo")
    git("clone", "--quiet", "--no-local", "--", ROOT, repo)
    git("-C", repo, "-c", "advice.detachedHead=false", "checkout", "--quiet", commit)
    print("mutants: commit=%s; python %s" % (commit, sys.version.split()[0]))
    clean = {}
    for rel in (BT, MK):
        with open(os.path.join(repo, rel), encoding="utf-8") as f:
            clean[rel] = f.read()
    wrong = 0
    t = tempfile.mkdtemp()
    try:
        for name, rel, old_text, new_text, tests in MUTANTS:
            n = clean[rel].count(old_text)
            print("%s: %s: replace %r with %r: %d place(s)" % (name, rel, old_text, new_text, n))
            if n != 1:
                print("%s: WRONG (the text must occur exactly once)" % name)
                wrong += 1
                continue
            with open(os.path.join(repo, rel), "w", encoding="utf-8") as f:
                f.write(clean[rel].replace(old_text, new_text))
            for module, test, tag, needle in tests:
                home, tmp = tempfile.mkdtemp(dir=t), tempfile.mkdtemp(dir=t)
                rc, ran, first, kind = run_test(repo, module, test, home, tmp)
                ok = (rc != 0 and ran == "1" and kind == "FAIL" and first.startswith("AssertionError: %s: " % tag)
                      and needle in first)
                wrong += not ok
                print("%s %-52s rc=%d ran=%s %s %s | %s" % (name, test, rc, ran, kind, "CAUGHT" if ok else "WRONG",
                                                            first[:400]))
            with open(os.path.join(repo, rel), "w", encoding="utf-8") as f:
                f.write(clean[rel])
        named = sorted({(m, x) for mu in MUTANTS for m, x, _, _ in mu[4]})
        for module, test in named:   # control: each named test on the clean fix
            home, tmp = tempfile.mkdtemp(dir=t), tempfile.mkdtemp(dir=t)
            rc, ran, first, kind = run_test(repo, module, test, home, tmp)
            ok = rc == 0 and ran == "1" and kind == "none"
            wrong += not ok
            print("clean %-52s rc=%d ran=%s %s" % (test, rc, ran, "PASS" if ok else "WRONG " + first[:200]))
    finally:
        shutil.rmtree(t)
        shutil.rmtree(repo)
    print("mutants: %d wrong" % wrong)
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
