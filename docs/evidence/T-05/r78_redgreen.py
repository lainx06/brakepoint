#!/usr/bin/env python3
"""T-05, ruling R78 (acceptance): red then green for items 2, 4, 5, 7 and the every-tick equality, each from a
fresh clone; mutants of the new page, each of which a named test must catch; and the page's determinism (twice,
and from a second clone).

  python3 -I docs/evidence/T-05/r78_redgreen.py COMMIT OLD_COMMIT > docs/evidence/T-05/r78-redgreen.txt

COMMIT is the Tier 1 commit under test, OLD_COMMIT the commit whose host/hero_page.py is the page before R78.
Everything runs in clones made here under build/r78/ (removed first, so nothing is reused). Red: the clone of COMMIT
with host/hero_page.py and the committed page taken from OLD_COMMIT, the new tests unchanged. Green: the clone of
COMMIT as it is. One test has no red on the old page and is listed apart (HELD_BEFORE): the old page, too, drew the
same thing whichever way a tick was reached; that this test can fail is shown by mutant hm14. Mutants: the clone of COMMIT with one line of host/hero_page.py changed; a mutant is "caught" when
the named test fails or errors. Exit 0 only if every red item failed, every green test passed, every mutant was
caught by its named test and the three generated pages equal the committed one. Prints no absolute path.
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
WORK = os.path.join(REPO, "build", "r78")
RUN = "lab-20261114T043339Z"
EV = "docs/evidence/T-05"
PAGE = EV + "/hero/hero.html"
GEN = ["python3", "-I", "host/hero_page.py", "--run", "%s/runs/%s" % (EV, RUN), "--rows", "C7,C6", "--verdicts",
       "%s/verdicts/%s" % (EV, RUN), "--timeline", "%s/timeline/%s" % (EV, RUN), "--checker-label", "checker-v1"]
SUITES = (("tests/hero", "test_hero_frames.py"), ("tests/host", "test_hero_page.py"))
# the acceptance items and the tests that stand for them (module.Class.test)
ITEMS = [
    ("item 2 (findings in time order)", [
        "test_hero_frames.TestItem2FindingsInTimeOrder.test_no_verdict_word_and_no_checker_finding_before_its_tick",
        "test_hero_frames.TestItem2FindingsInTimeOrder.test_the_whole_run_strips_only_at_the_last_tick_with_the_checkers_numbers",
        "test_hero_frames.TestItem2FindingsInTimeOrder.test_the_finding_line_is_the_latest_recorded_event"]),
    ("item 4 (event markers, the wait bar)", [
        "test_hero_frames.TestItem4EventMarkers.test_each_flag_from_its_tick_on_and_not_one_tick_earlier",
        "test_hero_frames.TestItem4EventMarkers.test_the_red_wait_bar_ends_where_the_displayed_tick_ends",
        "test_hero_frames.TestItem4EventMarkers.test_nothing_of_the_wait_is_drawn_before_its_tick",
        "test_hero_frames.TestItem4EventMarkers.test_the_wait_bracket_from_the_reply_tick"]),
    ("item 5 (the demo sequence)", [
        "test_hero_frames.TestItem5DemoSequence.test_the_tick_at_every_millisecond",
        "test_hero_frames.TestItem5DemoSequence.test_the_d_key_through_an_uneven_animation_frame_clock"]),
    ("item 7 (the brake-by-here marker)", [
        "test_hero_frames.TestItem7BrakeByHereMarker.test_passed_exactly_when_the_checkers_k2_function_says_fail",
        "test_hero_frames.TestItem7BrakeByHereMarker.test_passed_exactly_when_the_k2_margin_is_negative",
        "test_hero_frames.TestItem7BrakeByHereMarker.test_c6_is_never_told_it_passed_anything"]),
    ("every-tick equality, backward scrubbing", [
        "test_hero_frames.TestEveryTickEqualsTheData.test_the_frame_holds_the_recorded_values",
        "test_hero_frames.TestEveryTickEqualsTheData.test_what_is_drawn_is_the_recorded_values"]),
]
# held on the old page as well (reported, not a red): scrubbing backward gives the same frame
HELD_BEFORE = "test_hero_frames.TestEveryTickEqualsTheData.test_scrubbing_backward_and_jumping_give_the_same_frames"
# (name, what the mutant does, old text, new text, the test that must catch it)
MUTANTS = [
    ("hm1", "the whole-run strip one tick early", "f.final=kk>=rs[0].ticks;", "f.final=kk>=rs[0].ticks-1;",
     "test_hero_frames.TestItem2FindingsInTimeOrder.test_the_whole_run_strips_only_at_the_last_tick_with_the_checkers_numbers"),
    ("hm2", "every finding and flag one tick early", "if(e.tick>k){continue;}", "if(e.tick>k+1){continue;}",
     "test_hero_frames.TestItem2FindingsInTimeOrder.test_no_verdict_word_and_no_checker_finding_before_its_tick"),
    ("hm3", "the K2 finding dated one tick early by the generator", 'add(f["first_break_tick"], "k2_break",',
     'add(f["first_break_tick"] - 1, "k2_break",',
     "test_hero_page.TestR78WhatAppearsWhen.test_the_findings_and_flags_of_c7"),
    ("hm4", "the wait bar drawn whole from its first tick", "to:Math.min(b.to,f.cut)", "to:b.to",
     "test_hero_frames.TestItem4EventMarkers.test_the_red_wait_bar_ends_where_the_displayed_tick_ends"),
    ("hm5", "the wait bracket before the reply", "done:k>=b.reply", "done:true",
     "test_hero_frames.TestItem4EventMarkers.test_the_wait_bracket_from_the_reply_tick"),
    ("hm6", "the hold advances the tick", "return st.hold!==undefined?st.hold:st.from+Math.floor(a.t/st.ms);}",
     "return st.hold!==undefined?st.hold+Math.floor(a.t/1000):st.from+Math.floor(a.t/st.ms);}",
     "test_hero_frames.TestItem5DemoSequence.test_the_tick_at_every_millisecond"),
    ("hm7", "the evidence key stops playback", "function evidence(on){S.ev=on;", "function evidence(on){halt();S.ev=on;",
     "test_hero_frames.TestItem5DemoSequence.test_the_evidence_key_never_moves_the_clock"),
    ("hm8", "the marker shown as passed one tick early", "var passed=mk.passed!==null&&k>=mk.passed;",
     "var passed=mk.passed!==null&&k>=mk.passed-1;",
     "test_hero_frames.TestItem7BrakeByHereMarker.test_passed_exactly_when_the_checkers_k2_function_says_fail"),
    ("hm9", "the marker without the speed condition (C6's robot drawn beyond it)", "if(passed||r.v[k]===mk.v_um_s){",
     "if(passed||r.v[k]>0){", "test_hero_frames.TestItem7BrakeByHereMarker.test_where_and_when_the_marker_is_drawn"),
    ("hm10", "the marker passed by position alone (so also in C6)", "var passed=mk.passed!==null&&k>=mk.passed;",
     "var passed=r.x[k]>mk.x_um;",
     "test_hero_frames.TestItem7BrakeByHereMarker.test_passed_exactly_when_the_k2_margin_is_negative"),
    ("hm11", "the robot drawn one tick ahead of the displayed tick", "x_um:r.x[k],", "x_um:r.x[Math.min(k+1,r.ticks)],",
     "test_hero_frames.TestEveryTickEqualsTheData.test_the_frame_holds_the_recorded_values"),
    ("hm12", "the robot drawn halfway to the next tick (interpolation)", "var rx=sx(f.x_um-r.robot_um),fx=sx(f.x_um);",
     "var nx=(f.x_um+r.x[Math.min(f.tick+1,r.ticks)])/2,rx=sx(nx-r.robot_um),fx=sx(nx);",
     "test_hero_frames.TestEveryTickEqualsTheData.test_what_is_drawn_is_the_recorded_values"),
    ("hm13", "the lane not cut at the displayed tick", "end=Math.min(fr.cut,pe);", "end=pe;",
     "test_hero_frames.TestEveryTickEqualsTheData.test_the_lane_is_cut_at_the_end_of_the_displayed_tick"),
    ("hm14", "a state kept between ticks (the contact colour is never reset)",
     'el("gap-"+r.row).className="key"+(fr.contact?" red":"");}', 'if(fr.contact){el("gap-"+r.row).className="key red";}}',
     "test_hero_frames.TestEveryTickEqualsTheData.test_scrubbing_backward_and_jumping_give_the_same_frames"),
    ("hm15", "a brief wait drawn as running", "return 3                                      # Q78-5: brief waits, never drawn as running",
     "return 0", "test_hero_page.TestWhatItShows.test_the_kernel_lane_and_the_blocked_write"),
    ("hm16", "a font of 18 px", "#foot{position:absolute;left:32px;top:1042px;width:1856px;font-size:20px;",
     "#foot{position:absolute;left:32px;top:1042px;width:1856px;font-size:18px;",
     "test_hero_page.TestReadability.test_no_font_under_the_minimum_and_key_numbers_at_56"),
    ("hm17", "R78's own red, 5.87:1 on the surface", '"run": "#62c8ff", "person": "#ffd078", "fail": "#ff836e",',
     '"run": "#62c8ff", "person": "#ffd078", "fail": "#ff665e",',
     "test_hero_page.TestReadability.test_every_text_colour_has_contrast_7_against_its_background"),
    ("hm18", "a transition of 400 ms", "transition:opacity 200ms linear}", "transition:opacity 400ms linear}",
     "test_hero_page.TestReadability.test_transitions_are_short_touch_only_opacity_and_nothing_else_moves_by_itself"),
    ("hm19", "a transition on the robot's position", "svg{display:block}", "svg{display:block}\nsvg rect{transition:x 100ms linear}",
     "test_hero_page.TestReadability.test_transitions_are_short_touch_only_opacity_and_nothing_else_moves_by_itself"),
    ("hm20", "the comparison counts from the other row's log write (the 15-tick wording)",
     'n = r["slow"]["tick"] - before[-1][0]', 'n = r["slow"]["tick"] - min(q["kernel"]["sends"][-1][0] for q in rows) - 1',
     "test_hero_page.TestR78WhatAppearsWhen.test_the_comparison_says_only_what_was_confirmed"),
]
FAILED = 0


def say(text=""):
    print(text.replace(REPO, "<repo>").replace(os.path.expanduser("~"), "~"))


def check(ok, text):
    global FAILED
    say("CHECK %s %s" % ("PASS" if ok else "FAIL", text))
    if not ok:
        FAILED += 1


def sh(args, cwd, timeout=900):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)


def clone(name, commit):
    path = os.path.join(WORK, name)
    p = sh(["git", "clone", "-q", REPO, path], REPO)
    assert p.returncode == 0, p.stderr
    p = sh(["git", "checkout", "-q", "--detach", commit], path)
    assert p.returncode == 0, p.stderr
    head = sh(["git", "rev-parse", "HEAD"], path).stdout.strip()
    assert sh(["git", "status", "--porcelain"], path).stdout == "", "the clone is not clean"
    return path, head


def run_tests(path):
    """{module.Class.test: (ok|FAIL|ERROR, first line of the reason)} over both suites, and the two runner lines."""
    results, tails = {}, []
    for start, pattern in SUITES:
        p = sh(["python3", "-I", "-W", "ignore::ResourceWarning", "-m", "unittest", "discover", "-v", "-s", start, "-t",
                start, "-p", pattern], path)
        text = p.stderr + p.stdout
        for m in re.finditer(r"(?m)^(\w+) \((\w+)\.(\w+)\.\w+\)(?:\n.*?)? \.\.\. (ok|FAIL|ERROR)$", text):
            results["%s.%s.%s" % (m.group(2), m.group(3), m.group(1))] = [m.group(4), ""]
        # a failure inside a subTest has no "... FAIL" result line of its own: its block names the test and the case
        for m in re.finditer(r"(?ms)^(FAIL|ERROR): (\w+) \((\w+)\.(\w+)\.\w+\)(?: \([^\n]*\))?\n-+\n(.*?)(?=^=+$|^-+\nRan )",
                             text):
            key = "%s.%s.%s" % (m.group(3), m.group(4), m.group(2))
            reason = [l for l in m.group(5).strip().split("\n") if l and not l.startswith(("  ", "Traceback"))]
            if results.get(key, ["ok", ""])[1] == "":
                results[key] = [m.group(1), (reason[0] if reason else "")[:230]]
        setup = re.search(r"(?m)^ERROR: setUpModule \((\w+)\)", text)
        tails.append("%s: %s%s" % (pattern, (text.strip().split("\n") or [""])[-1],
                                   "; setUpModule of %s failed" % setup.group(1) if setup else ""))
    return results, tails


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main(argv):
    commit, old = argv[1], argv[2]
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)
    node = shutil.which("nodejs") or shutil.which("node")
    say("T-05 R78: red, green, mutants and determinism of the hero page")
    say("commit under test: %s; the page before R78: host/hero_page.py of %s" % (commit, old))
    say("python3 %s; nodejs %s" % (sys.version.split()[0], sh([node, "--version"], REPO).stdout.strip() if node else "MISSING"))
    say("every clone is made here from this repository (build/r78/ removed first); tests run as:")
    for start, pattern in SUITES:
        say("  $ python3 -I -W ignore::ResourceWarning -m unittest discover -v -s %s -t %s -p %s" % (start, start, pattern))

    say()
    say("== RED: the new tests on the page before R78 ==")
    path, head = clone("red", commit)
    p = sh(["git", "checkout", "-q", old, "--", "host/hero_page.py", PAGE], path)
    assert p.returncode == 0, p.stderr
    say("$ git clone . build/r78/red; git checkout %s; git checkout %s -- host/hero_page.py %s" % (head[:7], old, PAGE))
    say("host/hero_page.py sha256 %s (the old generator)" % sha(os.path.join(path, "host/hero_page.py")))
    red, tails = run_tests(path)
    for t in tails:
        say("  " + t)
    for item, tests in ITEMS:
        bad = [t for t in tests if red.get(t, ["missing"])[0] in ("FAIL", "ERROR")]
        check(len(bad) == len(tests), "RED %s: %d of %d tests fail on the old page" % (item, len(bad), len(tests)))
        for t in tests:
            say("    %-5s %s" % (red.get(t, ["missing", ""])[0], t.split(".", 1)[1]))
            say("          %s" % red.get(t, ["", "did not run"])[1])
    held = red.get(HELD_BEFORE, ["missing", ""])
    check(held[0] == "ok", "the old page, too, drew the same frame whichever way a tick was reached (no red for this test; "
                           "mutant hm14 shows it failing): %s" % HELD_BEFORE.split(".", 1)[1])

    say()
    say("== GREEN: the same tests on the commit under test ==")
    path, head = clone("green", commit)
    say("$ git clone . build/r78/green; git checkout %s" % head[:7])
    say("host/hero_page.py sha256 %s" % sha(os.path.join(path, "host/hero_page.py")))
    green, tails = run_tests(path)
    for t in tails:
        say("  " + t)
    for item, tests in ITEMS:
        check(all(green.get(t, [""])[0] == "ok" for t in tests), "GREEN %s: %d of %d tests pass" % (
            item, sum(green.get(t, [""])[0] == "ok" for t in tests), len(tests)))
    check(green.get(HELD_BEFORE, [""])[0] == "ok", "GREEN scrubbing backward and jumping give the same frames")
    check(bool(green) and all(v[0] == "ok" for v in green.values()),
          "GREEN every test of both files passes (%d tests: %d in test_hero_frames.py, %d in test_hero_page.py)" % (
              len(green), sum(k.startswith("test_hero_frames.") for k in green), sum(k.startswith("test_hero_page.") for k in green)))

    say()
    say("== MUTANTS: one change to host/hero_page.py each, in a fresh clone; the named test must catch it ==")
    for name, what, old_text, new_text, test in MUTANTS:
        path, head = clone(name, commit)
        gen = os.path.join(path, "host/hero_page.py")
        with open(gen, encoding="utf-8") as f:
            source = f.read()
        if source.count(old_text) != 1:
            check(False, "%s: the line to change is in the generator %d times (once needed)" % (name, source.count(old_text)))
            continue
        with open(gen, "w", encoding="utf-8", newline="") as f:
            f.write(source.replace(old_text, new_text))
        got, _ = run_tests(path)
        others = sorted(k for k, v in got.items() if v[0] != "ok" and k != test)
        state = got.get(test, ["missing", ""])
        check(state[0] in ("FAIL", "ERROR"), "%s caught: %s" % (name, what))
        say("    %s %s" % (state[0], test))
        say("          %s" % state[1])
        say("          also failing: %d other test(s)" % len(others))
        shutil.rmtree(path)

    say()
    say("== DETERMINISM: the page generated twice, and from a second clone ==")
    committed = os.path.join(REPO, PAGE)
    in_commit = sh(["git", "show", "%s:%s" % (commit, PAGE)], REPO).stdout.encode("utf-8")
    with open(committed, "rb") as f:
        on_disk = f.read()
    check(len(on_disk) > 100000 and on_disk == in_commit, "the page in the working tree is the page of %s (%d B, sha256 %s)" % (
        commit[:7], len(on_disk), hashlib.sha256(on_disk).hexdigest()))
    outs = []
    for label, cwd in (("first", os.path.join(WORK, "green")), ("second", os.path.join(WORK, "green"))):
        out = os.path.join(WORK, "page-%s.html" % label)
        p = sh(GEN + ["--out", out], cwd)
        say("$ (cd build/r78/green && %s --out ../page-%s.html)" % (" ".join(GEN), label))
        say(p.stdout.strip())
        outs.append((label, out))
    path, head = clone("clone2", commit)
    out = os.path.join(path, "page-clone2.html")
    p = sh(GEN + ["--out", "page-clone2.html"], path)
    say("$ git clone . build/r78/clone2; (cd build/r78/clone2 && %s --out page-clone2.html)" % " ".join(GEN))
    say(p.stdout.strip())
    outs.append(("second clone", out))
    for label, out in outs:
        ok = os.path.exists(out) and os.path.getsize(out) == len(on_disk) and len(on_disk) > 100000
        if ok:
            with open(out, "rb") as f:
                ok = f.read() == on_disk
        check(ok, "identical to the committed page: %s (%d B)" % (label, os.path.getsize(out) if os.path.exists(out) else 0))
    say()
    say("r78 red/green: %s" % ("ALL PASS" if FAILED == 0 else "%d FAILED" % FAILED))
    return 0 if FAILED == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
