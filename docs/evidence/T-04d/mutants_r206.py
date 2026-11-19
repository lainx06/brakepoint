#!/usr/bin/env python3
"""T-04d R206 and R204 (the decoder's fix before LAB_FREEZE 3): one mutant per condition the fix claims (CLAUDE.md T-01
M5 lesson), each run against its named test in a clean clone of NEW_COMMIT. The machinery is mutants_m1.py's.

    mutants_r206.py NEW_COMMIT

A clean clone (`git clone --no-local`) at build/r206-mutants/clone. First every named test is run on the unchanged
clone and must pass and must have run (T-04c lesson: a mutant counts only if its test runs). Then, for each mutant:
one text replacement in one file (the old text must occur exactly once), the named test run with unittest -k, and the
file put back with git checkout. A mutant is CAUGHT when its test fails as an assertion (it ran, no ERROR, and the
failure text holds the mutant's tag). Exit 0 only if every CHECK passes. The clone is removed at the end."""

import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
ROOT = os.path.join(REPO, "build", "r206-mutants")
H = "tests/host"
T6 = "test_t04d_r206.py"
# (id, tag, file, old, new, (test folder, test file, -k name), what the mutant removes)
MUTANTS = [
    ("r206-m1", "R206", "host/ktrace.py", '    if len("EVENT:" + g.group(3)) + len(g.group(4)) != width:',
     "    if False:", (H, T6, "test_refused_one_space_more_or_less_before_the_comma"),
     "the padding is traceprinter's for the event number's width"),
    ("r206-m2", "R206", "host/ktrace.py", "    if b is not None and want != b.group(5):", "    if False:",
     (H, T6, "test_refused_a_str_text_that_is_not_d0s_bytes"), "a STR text equals d0's own bytes"),
    ("r206-m3", "R206", "host/ktrace.py", "    if a is not None and want is not False:", "    if False:",
     (H, T6, "test_refused_no_str_text_for_a_d0_whose_bytes_are_printable"),
     "form A only for a d0 whose bytes are not printable"),
    ("r206-m4", "R206", "host/ktrace.py", "    if want is None:", "    if False:",
     (H, T6, "test_refused_a_d0_with_no_nul_byte"), "a d0 with no NUL byte is refused"),
    ("r206-m5", "R206", "host/ktrace.py", 'USREVENT_A = re.compile(r"^t:0x([0-9a-f]+) CPU:(\\d\\d) USREVENT {8}:EVENT',
     'USREVENT_A = re.compile(r"^t:0x([0-9a-f]+) CPU:(\\d\\d) USREVENT +:EVENT',
     (H, T6, "test_refused_the_class_padded_otherwise"), "the class padded to 16 columns exactly"),
    ("r206-m6", "R206", "host/ktrace.py", "all(0x20 <= c <= 0x7e for c in t)", "all(0x20 <= c <= 0x7f for c in t)",
     (H, T6, "test_red_r206_each_real_line_is_read"), "printable is 0x20 .. 0x7e"),
    ("r206-m7", "R206", "host/ktrace.py", '    b = d0.to_bytes(4, "little")', '    b = d0.to_bytes(4, "big")',
     (H, T6, "test_red_r206_each_real_line_is_read"), "d0's bytes are little endian"),
    ("r206-m8", "R206", "host/ktrace.py", '    result = "DISAGREE" if p else "INCONCLUSIVE" if unseen else "AGREE"',
     '    result = "DISAGREE" if p else "AGREE"',
     (H, T6, "test_new_r206_a_marker_before_any_running_event_on_its_cpu_is_inconclusive"),
     "a marker with no inferred thread makes the check INCONCLUSIVE"),
    ("r206-m9", "R206", "host/ktrace.py",
     '    lines.append(ATTRIBUTION + "; %d marker(s) had no running thread before them on their CPU" % len(unseen))\n',
     "", (H, T6, "test_red_r206_the_trials_traces_are_complete_and_their_markers_agree"),
     "the report states that the thread is inferred"),
    ("r206-m10", "R204", "host/ktrace.py", '        "result": "NOT RUN", "lines": ["markers: NOT RUN',
     '        "result": "DISAGREE", "lines": ["markers: NOT RUN',
     (H, T6, "test_new_r204_a_refused_trace_gets_marker_check_not_run"), "a refused trace's marker check is NOT RUN"),
    ("r206-m11", "R204", "host/run_report.py",
     '    if res is None or res.get("trace") != "COMPLETE" or m is None or m["result"] == "NOT RUN":',
     "    if res is None:", (H, T6, "test_new_r204_a_refused_trace_gets_marker_check_not_run"),
     "the report's 'kernel facts: INCONCLUSIVE; marker check not run'"),
    ("r206-m12", "R204", "host/run_report.py",
     '    return {r: got.count(r) for r in ("AGREE", "DISAGREE", "INCONCLUSIVE", "NOT RUN")}',
     '    return {r: got.count(r) for r in ("AGREE", "DISAGREE", "INCONCLUSIVE")}',
     (H, T6, "test_new_r204_a_refused_trace_gets_marker_check_not_run"), "the refused rows are counted"),
]
bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    bad += 0 if ok else 1


def env():
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


def sh(args, cwd=REPO, timeout=600):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, env=env(), timeout=timeout)
    if p.returncode != 0:
        raise SystemExit("failed: %s\n%s%s" % (" ".join(args), p.stdout, p.stderr))
    return p.stdout


def run_test(d, folder, pattern, name):
    p = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest", "discover",
                        "-s", folder, "-t", folder, "-p", pattern, "-k", name], cwd=d, capture_output=True, text=True,
                       env=env(), timeout=1800)
    text = p.stdout + p.stderr
    m = re.search(r"(?m)^Ran (\d+) tests? in ", text)
    return p.returncode, int(m.group(1)) if m else 0, text


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    new_c = sh(["git", "rev-parse", argv[1] + "^{commit}"]).strip()
    assert ROOT.startswith(os.path.join(REPO, "build") + os.sep)
    if os.path.isdir(ROOT):
        shutil.rmtree(ROOT)
    os.makedirs(ROOT)
    d = os.path.join(ROOT, "clone")
    sh(["git", "clone", "--quiet", "--no-local", REPO, d])
    sh(["git", "-C", d, "checkout", "--quiet", "--detach", new_c])
    print("mutants, R206: clone of %s" % new_c)
    for mid, tag, path, old, new, (folder, pattern, name), what in MUTANTS:
        rc, n, text = run_test(d, folder, pattern, name)
        check(rc == 0 and n >= 1, "%s: its test %s %s passes on the unchanged clone (ran %d)" % (mid, pattern, name, n))
    caught = 0
    for mid, tag, path, old, new, (folder, pattern, name), what in MUTANTS:
        full = os.path.join(d, path)
        with open(full, encoding="utf-8") as f:
            src = f.read()
        if src.count(old) != 1:
            check(False, "%s: its text occurs %d times in %s (must be once)" % (mid, src.count(old), path))
            continue
        with open(full, "w", encoding="utf-8") as f:
            f.write(src.replace(old, new))
        rc, n, text = run_test(d, folder, pattern, name)
        sh(["git", "-C", d, "checkout", "--quiet", "--", path])
        own = rc != 0 and n >= 1 and "\nFAIL: " in text and "\nERROR: " not in text and tag in text
        caught += own
        check(own, "%s CAUGHT by %s (%s; %s)%s" % (mid, name, path, what, "" if own else
                                                  " -- rc=%d ran=%d: %s" % (rc, n, text[-600:].replace(REPO, "<repo>"))))
    print("mutants caught: %d of %d" % (caught, len(MUTANTS)))
    shutil.rmtree(ROOT)
    print("mutants, R206: %s" % ("every CHECK passed" if not bad else "%d CHECK(s) failed" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
