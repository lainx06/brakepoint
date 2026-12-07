#!/usr/bin/env python3
"""T-11b step 4 (plan.md sections 6 and 10 step 4; R374 item 2; R379): REJECT's mutants, each one change in the core
(target/include/sim_core.h), simd (target/sim/simd.c) or the model (tests/host/sim_model.py), each run against its
named test in tests/host/test_t11b_reject.py (A5), test_t11b_simd_source.py, test_t07_form.py or
test_t17_sections.py on a copy under build/t11b/mutants4/ (CLAUDE.md lessons T-04c: a mutant counts only if its named
test runs; T-07 M2, M3 and T-01f: each change is anchored on text that occurs once, tried against the source before the
run). The plan's mutants of this step: the buffer 4095 or 4097; an overflow setting lost; reject_total not counting a
dropped record; the scan wrapper missing; the motor wrapper noting EIO. Added: a refusal after the run's end counted,
the REJECT lines printed after the tick's other lines, the log's two reason names exchanged, SUMMARY's reject_total
from the kept records, the motor wrapper taking the rejected count after its handler, and the two model changes of P1
and P2 (R379 item 4). The script is step 3's (docs/evidence/T-11b/step3/mutants.py) with this list; its rules follow.
Throwaway evidence code, stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/step4/mutants.py

For the control and for each mutant: a fresh copy under build/t11b/mutants4/<name> (a fixed path, emptied first) of
target/, tests/host/ and docs/scenario-format.md; a mutant whose named tests read git (test_t11b_simd_source.py: simd.c
at BEFORE) gets a shared local clone of the repository (`git clone -q --shared`, HEAD's files) with the working tree's
target/, tests/host/ and docs/scenario-format.md copied over it, removed after its run (a checkout is about 650 MB).
Then the mutant's edits, each refused unless its old text occurs exactly once in its file; then each named test by
itself in the copy, `python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p
<module> -k <Class.method>`, environment PATH and HOME only. The tests build their drivers with gcc into fresh
temporary folders, so every run is a clean build.
  control  every named test, on an unmutated copy of each kind: each must run and pass (`... ok`, OK);
  mutant   each of its named tests must run and fail: at least one FAIL block for that method whose AssertionError
           line starts with the named tag (lesson T-04c), or, in a class that leaves unittest's longMessage on, whose
           message holds " : " and the named tag (lesson T-01d; test_t07_form.py); an ERROR (a driver that does not
           build, a crash) is not a catch, nor is a FAIL whose message is a build failure's (its tag is <tag>-build).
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
OUT = os.path.join(REPO, "build", "t11b", "mutants4")
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
CORE = "target/include/sim_core.h"
SIMD = "target/sim/simd.c"
MODEL = "tests/host/sim_model.py"
FILES = (CORE, SIMD, MODEL)
FLOOD = ("test_t11b_reject.py", "TestReject.test_flood", "A5-flood: ")
END = ("test_t11b_reject.py", "TestReject.test_end", "A5-end: ")
MOTOR4 = ("test_t11b_reject.py", "TestReject.test_motor_v4", "A5-motor4: ")
ORDER = ("test_t11b_reject.py", "TestReject.test_order", "A5-order: ")
LOG = ("test_t11b_reject.py", "TestReject.test_log", "A5-log: ")
TABLES = ("test_t11b_simd_source.py", "TestRejectSource.test_tables", "S-tables: ")
WRAP = ("test_t11b_simd_source.py", "TestRejectSource.test_wrappers", "S-wrappers: ")
M1 = ("test_t07_form.py", "TestReplayNew.test_without_the_new_lines_it_is_the_committed_form", "M1-old-form: ")
SECT = ("test_t17_sections.py", "TestSections.test_fixtures", "A4-fixture ")
GIT_TESTS = ("test_t11b_simd_source.py",)
NOTE_HEAD = "    if (s->done) {\n        return;\n    }\n    s->reject_total++;\n"
CAP_TEST = "    if (s->nrej >= s->rej_cap) {\n        return;\n    }\n"
MOTOR_HEAD = ("    uint64_t rejected_before = S.st.rejected;\n    size_t nbytes = _IO_WRITE_GET_NBYTES(msg);\n"
              "    int status = motor_write(ctp, msg, ocb);\n")

MUTANTS = (
    ("m-cap-4095", "the buffer 4095 records", CORE,
     (("#define SIM_REJECT_CAP 4096u", "#define SIM_REJECT_CAP 4095u"),), (FLOOD,)),
    ("m-cap-4097", "the buffer 4097 records", CORE,
     (("#define SIM_REJECT_CAP 4096u", "#define SIM_REJECT_CAP 4097u"),), (FLOOD,)),
    ("m-lost", "an overflow setting lost", CORE,
     ((CAP_TEST, "    if (s->nrej >= s->rej_cap) {\n        s->lost++;\n        return;\n    }\n"),), (FLOOD,)),
    ("m-total", "reject_total not counting a dropped record", CORE,
     (("    s->reject_total++;\n" + CAP_TEST, CAP_TEST + "    s->reject_total++;\n"),), (FLOOD,)),
    ("m-end", "a refusal after the run's end kept and counted", CORE,
     ((NOTE_HEAD, "    s->reject_total++;\n"),), (END,)),
    ("m-eio", "the motor note without the rejected count's growth (an EIO noted)", CORE,
     (("if (s->st.rejected == rejected_before || s->evlog.total == 0u) {",
       "if (s->st.rejected < rejected_before || s->evlog.total == 0u) {"),),
     (MOTOR4,)),
    ("m-order", "a tick's REJECT lines printed after its other lines", CORE,
     (("            ri = sim_print_rejects(s, f, k, ei, ri);   /* T-11b: the REJECTs made before this record */\n",
       ""),), (ORDER,)),
    ("m-names", "the log's SIZE and EMPTY names exchanged", CORE,
     (('"YAW", "SIZE",\n                                        "EMPTY", "SHORT"};',
       '"YAW", "EMPTY",\n                                        "SIZE", "SHORT"};'),), (LOG,)),
    ("m-kept", "SUMMARY's reject_total from the kept records", CORE,
     (("(long long)s->max_lateness_ns, (unsigned long long)s->reject_total, (unsigned long long)s->lost,",
       "(long long)s->max_lateness_ns, (unsigned long long)s->nrej, (unsigned long long)s->lost,"),), (FLOOD,)),
    ("m-scan-wrapper", "the scan wrapper missing (the scan's read set to scan_read)", SIMD,
     (("scan_io_funcs.read = scan_read_rec;", "scan_io_funcs.read = scan_read;"),), (TABLES,)),
    ("m-motor-after", "the motor wrapper taking the rejected count after its handler", SIMD,
     ((MOTOR_HEAD, "    size_t nbytes = _IO_WRITE_GET_NBYTES(msg);\n    int status = motor_write(ctp, msg, ocb);\n"
       "    uint64_t rejected_before = S.st.rejected;\n"),), (WRAP,)),
    ("m-model-form", "the model: to_committed_form keeping reject_total (P1)", MODEL,
     (('if not t.startswith("reject_total=")', 'if True'),), (M1,)),
    ("m-model-summary", "the model: section_lines' SUMMARY without reject_total (P2)", MODEL,
     (('"reject_total=0 lost=0 complete=1" % (sc["ticks_total"], sc["ticks_total"] + 1, count["ACCEPT"],',
       '"lost=0 complete=1" % (sc["ticks_total"], sc["ticks_total"] + 1, count["ACCEPT"],'),), (SECT,)),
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
