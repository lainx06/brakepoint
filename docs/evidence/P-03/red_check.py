#!/usr/bin/env python3
"""P-03 red and green check (plan.md section 6 items 1-3; R337 Q1-Q3). T-01g's red_check.py
(docs/evidence/T-01g/red_check.py) with P-03's EXPECT and one change, which makes it stricter: a red test's failure
blocks must be exactly the predicted ones, in order (their number and each block's first line), not each one of a set.

  python3 -I -B docs/evidence/P-03/red_check.py [--green] [--suite] RUN_TXT

RUN_TXT is the output of `python3 -I -B -W ignore::ResourceWarning tests/host/run.py docs/evidence/P-01/tools LABEL`.
With --suite it is a `make host-test` record instead, and the check reads only the P-01/tools part of it: the lines
after tests/host's own result line (`host-test: PASS (N tests, M skipped)`, exactly one) up to the line
`host-test (docs/evidence/P-01/tools): ...` (exactly one).

Red (the default): every test of EXPECT with a list FAILed, and the first line of each of its failure blocks is, in
order, exactly the line predicted below from the scripts as they are before P-03 (tools/loop at 5b57b15: 23:40); a
named control (None) and every test EXPECT does not name passed (R337 Q1: the 06:00 cases are controls).
--green: every test of the run passed, EXPECT's included, and no failure block is printed.
Either way the counts are checked against unittest's own "Ran N tests" total, and every test of EXPECT must have run.
It prints one line per test (RED-OK, CONTROL-OK, GREEN-OK or WRONG), the counts, and "red_check: N wrong"; exit 0
when nothing is WRONG. No network, no AI: text in, text out.
"""

import json
import re
import sys

# The texts of the scripts before P-03 (time-guard.sh 23-24, 60; run-block.sh 57, 62) and after it (plan.md 1-3).
OLD_STOP = "Hard stop 23:40 ET (owner rule)"
NEW_STOP = "Hard stop 23:50 ET (owner rule)"
OLD_WARN = "10 minutes to hard stop: finish the step, write the handoff"
NEW_WARN = "Hard stop at 23:50 ET (owner rule), less than 10 minutes away: finish the step, write the handoff"
OLD_HARD = "run-block: REFUSED, hard stop 23:40 ET (owner rule): no block starts before 06:00 New York time"
NEW_HARD = "run-block: REFUSED, hard stop 23:50 ET (owner rule): no block starts before 06:00 New York time"


def warn_json(msg):
    return json.dumps({"systemMessage": msg,
                       "hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": msg}}) + "\n"


def guard_err(stop, hhmm):
    return "%s (New York time %s). Only tools/loop/handoff.sh may run now.\n" % (stop, hhmm)


def fallback_err(stop):
    return stop + " (time-guard.sh: its check failed with exit 1, so the call is blocked)\n"


def outcome(rc, out, err):
    return "exit %d, stdout %r, stderr %r" % (rc, out, err)


def old_would(timeout, left):
    return ("run-block: REFUSED, the block's timeout %d s (+60 s grace) would pass 23:40 ET (%d s left): owner rule "
            "(R218)" % (timeout, left))


def new_would(timeout, left):
    return ("run-block: REFUSED, the block's timeout %d s (+60 s grace) would pass 23:50 ET (%d s left): owner rule "
            "(R218, R336)" % (timeout, left))


def g(tag, when, got, want):
    return "AssertionError: %s: at %s New York: %s; expected %s" % (tag, when, outcome(*got), outcome(*want))


def fb(hm, marker, got, want):
    return "AssertionError: P3-G5: the fallback at %s%s: %s; expected %s" % (
        hm, " with the stop marker" if marker else "", outcome(*got), outcome(*want))


def b_runs(tag, when, timeout, last, ends):
    return ("AssertionError: %s: at %s New York, timeout %d: exit 1, the block ran False, last line %r; expected exit "
            "0, the block run, ends by %s" % (tag, when, timeout, last, ends))


def b_refused(tag, when, timeout, last, want):
    return ("AssertionError: %s: at %s New York, timeout %d: exit 1, the block ran False, last line %r; expected exit "
            "1, the block ran False, last line %r" % (tag, when, timeout, last, want))


SHOWN = "~/.crashlab-loop-sync.lock"
WAIT1 = "lead-sync: another lead-sync.sh holds %s: waiting up to 1 s" % SHOWN
WAIT300 = "lead-sync: another lead-sync.sh holds %s: waiting up to 300 s" % SHOWN
REFUSE1 = "lead-sync: another lead-sync.sh holds %s (waited 1 s): refused, the mirror is unchanged" % SHOWN
SYMLINK = "lead-sync: %s is a symlink: refused, the mirror is unchanged" % SHOWN
OPEN = "lead-sync: cannot open the lock %s: refused, the mirror is unchanged" % SHOWN
BAD_WAIT = ("lead-sync: CRASHLAB_LOOP_SYNC_WAIT must be 1 to 300 (whole seconds, no sign or leading zero) in test "
            "mode: refused, the mirror is unchanged")
TAR = "lead-sync: tar -x failed; the mirror is incomplete (MIRROR_COMMIT.txt says INCOMPLETE)"
L1 = ("run 1 exit %d, still waiting at the release %s, its stderr %r; run 2 exit %d, its stderr's last line %r; "
      "MIRROR_COMMIT.txt %s; .lead-sync tars left %d; the mirror holds HEAD's files %s; _lead/ and _handoff/ kept %s")
LX = "exit %d, stderr lines %r, mirror unchanged %s"
L2B = "still running while the test held the lock %s, exit %d, stderr lines %r, MIRROR_COMMIT.txt %s"
L3 = "exit %d, stderr lines %r, mirror unchanged %s, the link's target unchanged %s"
L5 = "%s, stderr lines %r, mirror unchanged %s"

# test name -> the list of failure-block first lines it must print, in order, or None for a named control.
EXPECT = {
    # test_loop_guard.TimeGuard and RunBlockDeadline: P-01's tests with the values R336 changes (plan.md 4a). Their
    # unchanged assert lines keep unittest's long message ("<standard> : <msg>"), so the tag is not first there.
    "test_a9_warning_from_2340": ["AssertionError: 2 != 0 : A9: the warning blocked a call"],
    "test_a9_blocks_from_2350_to_0600_with_exit_2": [
        "AssertionError: %r not found in %r" % (NEW_STOP, guard_err(OLD_STOP, "23:50"))],
    "test_a9_refuses_a_block_that_would_pass_2350": [
        "AssertionError: %r not found in %r" % ("would pass 23:50 ET", old_would(3600, 2340))],
    "test_a9_refuses_inside_the_stop_window": ["AssertionError: %r not found in %r" % ("hard stop 23:50 ET", OLD_HARD)],
    # test_loop_guard.R336TimeGuard (plan.md 4b)
    "test_p3_g1_no_warning_at_2339": [
        g("P3-G1", w, (0, warn_json(OLD_WARN), ""), (0, "", "")) for w in ("2026-11-21 23:39:00", "2026-11-21 23:39:59")],
    "test_p3_g2_warning_from_2340_names_2350": [
        g("P3-G2", w, (2, "", guard_err(OLD_STOP, w[11:16])), (0, warn_json(NEW_WARN), ""))
        for w in ("2026-11-21 23:40:00", "2026-11-21 23:49:00", "2026-11-21 23:49:59", "2026-07-01 23:45:00")],
    "test_p3_g3_blocked_from_2350_to_0559": [
        g("P3-G3", w, (2, "", guard_err(OLD_STOP, w[11:16])), (2, "", guard_err(NEW_STOP, w[11:16])))
        for w in ("2026-11-21 23:50:00", "2026-11-22 05:59:00", "2026-07-01 23:55:00", "2026-11-22 00:30:00")],
    "test_p3_g4_allowed_at_0600": None,
    "test_p3_g5_fallback_window": [
        fb("2349", False, (2, "", fallback_err(OLD_STOP)), (0, "", "")),
        fb("2350", False, (2, "", fallback_err(OLD_STOP)), (2, "", fallback_err(NEW_STOP))),
        fb("0559", False, (2, "", fallback_err(OLD_STOP)), (2, "", fallback_err(NEW_STOP))),
        fb("1200", True, (2, "", fallback_err(OLD_STOP)), (2, "", fallback_err(NEW_STOP)))],
    "test_p3_g5c_fallback_controls": None,
    # test_loop_guard.R336RunBlock (plan.md 4c)
    "test_p3_b1_runs_at_2339_and_2340": [
        b_runs("P3-B1", "2026-11-21 23:39", 10, old_would(10, 0), "23:40"),
        b_runs("P3-B1", "2026-11-21 23:40", 10, OLD_HARD, "23:41")],
    "test_p3_b2_refused_at_2349_would_pass_2350": [
        b_refused("P3-B2", "2026-11-21 23:49", 10, OLD_HARD, new_would(10, 0))],
    "test_p3_b3_refused_at_2350_and_0559": [
        b_refused("P3-B3", w, 10, OLD_HARD, NEW_HARD) for w in ("2026-11-21 23:50", "2026-11-22 05:59")],
    "test_p3_b4_runs_at_0600": None,
    "test_p3_b5_timeout_that_ends_at_2350": [
        b_runs("P3-B5", "2026-11-21 23:00", 2940, old_would(2940, 2340), "23:50"),
        b_refused("P3-B5", "2026-11-21 23:00", 2941, old_would(2941, 2340), new_would(2941, 2940))],
    # test_loop_mirror.LeadSyncLock (plan.md 4d): before P-03 lead-sync.sh has no lock, so every case syncs at once
    "test_p3_l1_two_runs_at_once": [
        "AssertionError: P3-L1: %s; expected %s" % (L1 % (0, False, "", 1, TAR, "INCOMPLETE", 0, False, True),
                                                    L1 % (0, True, WAIT300 + "\n", 0, "", "HEAD", 0, True, True))],
    "test_p3_l2_refused_after_the_wait": [
        "AssertionError: P3-L2: %s; expected %s" % (LX % (0, [], False), LX % (2, [WAIT1, REFUSE1], True))],
    "test_p3_l2b_the_longest_test_wait_is_accepted": [
        "AssertionError: P3-L2b: %s; expected %s" % (L2B % (False, 0, [], "HEAD"), L2B % (True, 0, [WAIT300], "HEAD"))],
    "test_p3_l3_lock_path_a_symlink": [
        "AssertionError: P3-L3: %s: %s; expected %s" % (k, L3 % (0, [], False, True), L3 % (2, [SYMLINK], True, True))
        for k in ("a link to a file", "a dangling link")],
    "test_p3_l4_lock_path_a_folder": [
        "AssertionError: P3-L4: %s; expected %s" % (LX % (0, [], False), LX % (2, [OPEN], True))],
    "test_p3_l5_wait_override_ignored_without_the_test_switch": [
        "AssertionError: P3-L5: %s: %s; expected %s" % (
            c, L5 % ("exit 0", [], False), L5 % ("still waiting 2.5 s after its waiting line", [WAIT300], True))
        for c in ("CRASHLAB_LOOP_TEST unset", "CRASHLAB_LOOP_TEST=0")],
    "test_p3_l6_bad_wait_override_refused_in_test_mode": [
        "AssertionError: P3-L6: CRASHLAB_LOOP_SYNC_WAIT=%r: %s; expected %s" % (v, LX % (0, [], False),
                                                                             LX % (2, [BAD_WAIT], True))
        for v in ("0", "301", "1x", "", "-1", "05", " 1")],
}


def section(text):
    """The P-01/tools part of a `make host-test` record (see the docstring)."""
    lines = text.split("\n")
    start = [i for i, l in enumerate(lines) if re.fullmatch(r"host-test: PASS \(\d+ tests, \d+ skipped\)", l)]
    end = [i for i, l in enumerate(lines) if l.startswith("host-test (docs/evidence/P-01/tools): ")]
    if len(start) != 1 or len(end) != 1 or end[0] < start[0]:
        return None
    return "\n".join(lines[start[0] + 1:end[0] + 1])


def main(argv):
    green = "--green" in argv
    suite = "--suite" in argv
    rest = [a for a in argv if a not in ("--green", "--suite")]
    if len(rest) != 1:
        print("usage: red_check.py [--green] [--suite] RUN_TXT")
        return 2
    text = open(rest[0], encoding="utf-8", errors="replace").read()
    if suite:
        text = section(text)
        if text is None:
            print("WRONG: not one tests/host result line followed by one P-01/tools result line")
            print("red_check: 1 wrong")
            return 1
    result = {}
    # a test with subTests prints its own line with no result ("... "), then one indented line per failing subTest
    for m in re.finditer(r"(?m)^(test_\w+) \([\w.]+\)(?:\n.*?)? \.\.\. ?(ok|FAIL|ERROR|skipped.*)?$", text):
        result[m.group(1)] = m.group(2) or "ok"
    blocks = {}
    for m in re.finditer(r"(?ms)^(FAIL|ERROR): (test_\w+) \((.*?)\)\n-{20,}\n(.*?)(?=^={20,}|^-{20,}\nRan |\Z)", text):
        body = m.group(4).strip().splitlines()
        first = next((l for l in body if re.match(r"^\w*(Error|Exception)\b", l)), body[-1] if body else "")
        blocks.setdefault(m.group(2), []).append((m.group(1), first))
        if result.get(m.group(2)) == "ok":   # a failing subTest leaves the test's own line at ok in -v mode
            result[m.group(2)] = m.group(1)
    ran = sum(int(n) for n in re.findall(r"(?m)^Ran (\d+) tests? in ", text))
    wrong = red = control = nblocks = 0
    for t in sorted(set(EXPECT) | set(result)):
        exp = EXPECT.get(t, "other")
        got = result.get(t)
        if got is None:
            verdict, why = "WRONG", "did not run"
        elif green or exp is None or exp == "other":
            kind = "a test of EXPECT" if green and isinstance(exp, list) else (
                "a named control" if exp is None else "another test of the run (a control)")
            ok = got == "ok" and t not in blocks
            verdict, why = ((("GREEN-OK" if green else "CONTROL-OK"), "passed") if ok else
                            ("WRONG", "%s did not pass: %s %s" % (kind, got, blocks.get(t, [("", "")])[0][1][:300])))
            control += ok
        else:
            seen = [f for k, f in blocks.get(t, [])]
            kinds = {k for k, f in blocks.get(t, [])}
            if got != "FAIL" or kinds != {"FAIL"}:
                verdict, why = "WRONG", "result %s, block kinds %s" % (got, sorted(kinds))
            elif seen != exp:
                bad = next((i for i in range(max(len(seen), len(exp)))
                            if i >= len(seen) or i >= len(exp) or seen[i] != exp[i]))
                verdict, why = "WRONG", "%d block(s), %d predicted; first difference at block %d: seen %r, predicted %r" % (
                    len(seen), len(exp), bad + 1, seen[bad][:400] if bad < len(seen) else None,
                    exp[bad][:400] if bad < len(exp) else None)
            else:
                verdict, why = "RED-OK", "%d failure block(s), each exactly as predicted" % len(seen)
                red += 1
                nblocks += len(seen)
        wrong += verdict == "WRONG"
        print("%-10s %-58s %s" % (verdict, t, why))
    nred = sum(1 for v in EXPECT.values() if isinstance(v, list))
    print("tests in EXPECT: %d (%d red, %d named controls); tests the run printed: %d; unittest's Ran totals: %d"
          % (len(EXPECT), nred, len(EXPECT) - nred, len(result), ran))
    if green:
        print("green: %d test(s) passed" % control)
    else:
        print("red: %d test(s) RED-OK with %d failure block(s) (predicted: %d tests, %d blocks); %d test(s) passed"
              % (red, nblocks, nred, sum(len(v) for v in EXPECT.values() if isinstance(v, list)), control))
    if ran != len(result) or not all(t in result for t in EXPECT):
        print("WRONG: the counts differ, or a test of EXPECT did not run")
        wrong += 1
    print("red_check: %d wrong" % wrong)
    return 0 if wrong == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
