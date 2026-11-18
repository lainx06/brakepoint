#!/usr/bin/env python3
"""T-04c milestone 2 (plan.md 2.6: "Mutation pass over the generator"): each mutant of host/run_report.py, applied to
a clean clone of COMMIT, must be caught by the named test of tests/host/test_t04c_report.py (that test fails or
errors), and the unmutated clone must pass the whole file.

    r150_mutants.py COMMIT

The clone lives at build/r150-mutants/ and is removed at the end. Exit 0 only if every CHECK passes."""

import os
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
CLONE = os.path.join(REPO, "build", "r150-mutants")
GEN = "host/run_report.py"
T = "test_t04c_report."
MUTANTS = [   # (name, old text, new text, the test that must catch it)
    ("tolerance two cycles", 'if abs(da) > 1 or abs(dd) > 1 or', 'if abs(da) > 2 or abs(dd) > 2 or',
     T + "KernelFact.test_red_an_interval_shifted_by_two_cycles_is_a_disagreement_and_no_fact"),
    ("no cross-check gate", 'if res.get("crosscheck") != "AGREE":', 'if False:',
     T + "KernelFact.test_red_a_cross_check_that_does_not_agree"),
    ("no REPLY-blocked check", ' or state != "reply":', ':',
     T + "KernelFact.test_red_the_control_thread_not_reply_blocked_at_the_cycle"),
    ("a sentence rewritten", '"sentence": r["sentence"]}', '"sentence": r["sentence"].replace("tick", "cycle")}',
     T + "Report.test_the_checkers_sentences_are_kept_byte_for_byte"),
    ("the tick note left out", '        lines.append(TICK_NOTE)\n', '',
     T + "Report.test_the_first_lines_are_plain_words"),
    ("the filtered text's hash not checked", 'if not m or m.group(2) != sha_file(ft):', 'if not m:',
     T + "KernelFact.test_red_records_that_do_not_hang_together"),
    ("no refusal without the timeline", '        if timeline is None:\n            raise Refused(',
     '        if False:\n            raise Refused(',
     T + "KernelFact.test_red_a_traced_fail_row_without_its_timeline_refuses"),
    ("the tag's blobs not compared", '        if blob != want:', '        if False:',
     T + "Refusals.test_red_verdicts_whose_checker_files_are_not_the_tags"),
    ("an absolute path accepted", '    if os.path.isabs(path) or path.startswith("~"):', '    if False:',
     T + "Refusals.test_red_an_absolute_path"),
    ("no replay command in the page", '            "```", rep["replay"]["command"], "```", "",',
     '            "```", "```", "",', T + "Report.test_one_replay_command_and_it_gives_same"),
    ("the no-trace text changed", 'k = {"kind": "none", "text": "No kernel trace recorded for this row."}',
     'k = {"kind": "none", "text": "No kernel trace."}', T + "KernelFact.test_a_fail_row_with_no_kernel_trace"),
    ("a claim word in the fixed lines", '"A PASS covers this recorded run only:',
     '"A PASS shows the run was safe: covers this recorded run only:',
     T + "Report.test_no_claim_word_and_cycles_in_the_reports_own_words"),
    ("tick in the report's own words", '"- One control cycle is %d ms of simulated time;',
     '"- One control cycle (tick) is %d ms of simulated time;',
     T + "Report.test_no_claim_word_and_cycles_in_the_reports_own_words"),
    ("the V7 serial.log hash not the file's", '"serial_log_sha256": sha_file(os.path.join(REPO, run_dir, "serial.log")),',
     '"serial_log_sha256": sha_file(os.path.join(REPO, run_dir, "env.txt")),',
     T + "Report.test_the_v7_evidence_fields"),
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


def run_tests(names):
    p = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest"] + names,
                       cwd=os.path.join(CLONE, "tests", "host"), capture_output=True, text=True, env=dict(
                           env(), PYTHONPATH=os.path.join(CLONE, "tests", "host")), timeout=1800)
    return p.returncode, p.stdout + p.stderr


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    c = subprocess.run(["git", "-C", REPO, "rev-parse", argv[1] + "^{commit}"], capture_output=True, text=True,
                       env=env()).stdout.strip()
    if os.path.isdir(CLONE):
        shutil.rmtree(CLONE)
    subprocess.run(["git", "clone", "--quiet", "--no-local", REPO, CLONE], check=True, env=env())
    subprocess.run(["git", "-C", CLONE, "checkout", "--quiet", "--detach", c], check=True, env=env())
    print("generator mutants at %s" % c)
    gen = os.path.join(CLONE, GEN)
    with open(gen, encoding="utf-8") as f:
        orig = f.read()
    rc, out = run_tests(["test_t04c_report"])
    check(rc == 0, "the unmutated generator passes tests/host/test_t04c_report.py (%s)" % out.strip().splitlines()[-1])
    for name, old, new, test in MUTANTS:
        n = orig.count(old)
        if n != 1:
            check(False, "mutant %r: its text occurs %d times in %s" % (name, n, GEN))
            continue
        with open(gen, "w", encoding="utf-8") as f:
            f.write(orig.replace(old, new))
        rc, out = run_tests([test])
        caught = rc != 0
        check(caught, "mutant %r caught by %s" % (name, test.split(".", 1)[1]))
    with open(gen, "w", encoding="utf-8") as f:
        f.write(orig)
    shutil.rmtree(CLONE)
    print("generator mutants: %d of %d caught; %s" % (len(MUTANTS) - bad if bad <= len(MUTANTS) else 0, len(MUTANTS),
                                                      "every CHECK passed" if not bad else "%d CHECK(s) failed" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
