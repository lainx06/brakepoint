#!/usr/bin/env python3
"""T-05, ruling R81 (the page of docs/design/hero-design.md): red then green for what R81 asks to be tested (pixel
regions, the 7:1 pairs, the 20 px minimum, no line within 8 px of a text, 0 ms transitions, the lidar beam's end,
the Results view, the stacked layout, "cycle" for "tick"), each from a fresh clone; mutants of the new page, each of
which a named test must catch; and the page's determinism (twice, and from a second clone).

  python3 -I docs/evidence/T-05/r81_redgreen.py COMMIT OLD_COMMIT > docs/evidence/T-05/r81-redgreen.txt

COMMIT is the commit under test, OLD_COMMIT the commit whose host/hero_page.py is the page before R81 (R78 Tier 1).
Everything runs in clones made here under build/r81/ (removed first, so nothing is reused). Red: the clone of COMMIT
with host/hero_page.py and the committed page taken from OLD_COMMIT, the new tests unchanged. Green: the clone of
COMMIT as it is. One test is not counted as a red and is listed apart (NOT_A_RED): scrubbing backward gives the
same frame. R78's record shows that the old page held this too. Under this card's harness the old page fails it for
a reason that is the harness's, not the page's (the old page made one element per row, and this harness no longer
drops such elements when the mode changes); its state on the old page is printed, not judged. That the test can
fail on the new page is shown by mutant rm26. Mutants: the clone of
COMMIT with one line of host/hero_page.py changed; a mutant is "caught" when the named test fails or errors. Exit 0
only if every red item failed, every green test passed, every mutant was caught by its named test and the three
generated pages equal the committed one. Prints no absolute path.
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
WORK = os.path.join(REPO, "build", "r81")
RUN = "lab-20261114T043339Z"
EV = "docs/evidence/T-05"
PAGE = EV + "/hero/hero.html"
GEN = ["python3", "-I", "host/hero_page.py", "--run", "%s/runs/%s" % (EV, RUN), "--rows", "C7,C6", "--verdicts",
       "%s/verdicts/%s" % (EV, RUN), "--timeline", "%s/timeline/%s" % (EV, RUN), "--checker-label", "checker-v1"]
SUITES = (("tests/hero", "test_hero_frames.py"), ("tests/host", "test_hero_page.py"))
# what R81 asks to be tested, and the tests that stand for it (module.Class.test)
ITEMS = [
    ("pixel regions", [
        "test_hero_frames.TestPixelRegions.test_the_regions_are_the_specs",
        "test_hero_frames.TestPixelRegions.test_every_item_lies_inside_its_region"]),
    ("the 7:1 pairs of the token table", [
        "test_hero_page.TestSpecTokens.test_the_palette_is_the_token_table_and_its_ratios",
        "test_hero_page.TestSpecTokens.test_every_permitted_text_pair_reaches_7",
        "test_hero_frames.TestTextRules.test_sizes_pairs_and_words"]),
    ("the 20 px minimum and the type sizes", [
        "test_hero_page.TestSpecTokens.test_type_sizes_and_stacks"]),
    ("no line within 8 px of a text box", [
        "test_hero_frames.TestNoLineWithin8pxOfText.test_on_every_sampled_frame"]),
    ("0 ms data transitions", [
        "test_hero_page.TestSpecTokens.test_nothing_moves_by_itself"]),
    ("the lidar beam ends at front + reported range", [
        "test_hero_frames.TestTheSceneIsTheRecordedValues.test_the_lidar_beam_ends_exactly_at_front_plus_reported_range"]),
    ("the Results view", [
        "test_hero_frames.TestResultsView.test_verdicts_are_the_checkers_and_metrics_are_recorded",
        "test_hero_frames.TestResultsView.test_the_speed_chart_is_the_recorded_speeds",
        "test_hero_frames.TestResultsView.test_the_common_trace_window"]),
    ("the stacked layout", [
        "test_hero_frames.TestTheSceneIsTheRecordedValues.test_both_scenes_share_one_scale_and_one_cycle"]),
    ("cycle for tick; the checker's words only in the evidence panel", [
        "test_hero_page.TestWhatItShows.test_the_labels_and_where_the_checkers_words_are"]),
    ("the additions: the other run's outline, the title card", [
        "test_hero_frames.TestTheSceneIsTheRecordedValues.test_the_other_runs_outline_only_in_the_slow_log_single_view",
        "test_hero_frames.TestPlayback.test_the_cycle_at_every_millisecond",
        "test_hero_frames.TestPlayback.test_the_title_card_exists_only_in_the_demo"]),
]
# reported, not judged, on the old page (see the text above): scrubbing backward gives the same frame
NOT_A_RED = "test_hero_frames.TestTheTimeRule.test_scrubbing_backward_and_jumping_give_the_same_frames"
# (name, what the mutant does, old text, new text, the test that must catch it)
MUTANTS = [
    ("rm1", "the beam's end 3 px off", "var ex=fx+fr.lidar.um*scale,hh;", "var ex=fx+fr.lidar.um*scale+3,hh;",
     "test_hero_frames.TestTheSceneIsTheRecordedValues.test_the_lidar_beam_ends_exactly_at_front_plus_reported_range"),
    ("rm2", "a beam on a cycle without a reading", "if(!fr.lidar.valid||fx>=xmax){return;}", "if(fx>=xmax){return;}",
     "test_hero_frames.TestTheSceneIsTheRecordedValues.test_the_lidar_beam_ends_exactly_at_front_plus_reported_range"),
    ("rm3", "a line through a text box (under the headline)",
     'L.text("caption","headline",48,154,fr.caption[0],56,"primary","canvas",{bold:true});',
     'L.text("caption","headline",48,154,fr.caption[0],56,"primary","canvas",{bold:true});L.line("caption","x",48,170,600,170,"line",2,"");',
     "test_hero_frames.TestNoLineWithin8pxOfText.test_on_every_sampled_frame"),
    ("rm4", "a text in the instrument-line colour (6.81:1 on the surface, not a text token)",
     'L.text("readouts","speed_label",1280,272,"SPEED · m/s",20,"secondary","canvas");',
     'L.text("readouts","speed_label",1280,272,"SPEED · m/s",20,"line","canvas");',
     "test_hero_frames.TestTextRules.test_sizes_pairs_and_words"),
    ("rm5", "a text of 18 px", 'L.text("footer","footer",48,1060,D.footer,20,"secondary","canvas");',
     'L.text("footer","footer",48,1060,D.footer,18,"secondary","canvas");', "test_hero_frames.TestTextRules.test_sizes_pairs_and_words"),
    ("rm6", "a transition on the robot's position", "svg{display:block}", "svg{display:block}\nsvg rect{transition:x 100ms linear}",
     "test_hero_page.TestSpecTokens.test_nothing_moves_by_itself"),
    ("rm7", "a minimum width on lane intervals", 'L.rect("trace","iv",X(a),y,(e-a)*zs,h,c===1?"coral":"cyan","",0,',
     'L.rect("trace","iv",X(a),y,Math.max((e-a)*zs,2),h,c===1?"coral":"cyan","",0,',
     "test_hero_frames.TestTheTimeRule.test_the_lane_shows_nothing_after_the_displayed_cycle"),
    ("rm8", "the lane not cut at the displayed cycle", "end=whole?pe:Math.min(cut,pe),iv,", "end=pe,iv,",
     "test_hero_frames.TestTheTimeRule.test_the_lane_shows_nothing_after_the_displayed_cycle"),
    ("rm9", "every event one cycle early", "if(r.events[i].tick<=k){f.events.push(i);}", "if(r.events[i].tick<=k+1){f.events.push(i);}",
     "test_hero_frames.TestTheTimeRule.test_the_event_list_is_the_latest_recorded_events"),
    ("rm10", "the marker shown as crossed one cycle early", "var passed=mk.passed!==null&&k>=mk.passed;",
     "var passed=mk.passed!==null&&k>=mk.passed-1;",
     "test_hero_frames.TestBrakeByHereMarker.test_crossed_exactly_when_the_checkers_k2_function_says_fail"),
    ("rm11", "the marker crossed by position alone (so also in C6)", "var passed=mk.passed!==null&&k>=mk.passed;",
     "var passed=r.x[k]>mk.x_um;", "test_hero_frames.TestBrakeByHereMarker.test_crossed_exactly_when_the_k2_margin_is_negative"),
    ("rm12", "the robot drawn one cycle ahead", "x_um:r.x[k],v_um_s:r.v[k],", "x_um:r.x[Math.min(k+1,r.ticks)],v_um_s:r.v[k],",
     "test_hero_frames.TestTheSceneIsTheRecordedValues.test_robot_person_gap_and_readouts_at_every_cycle"),
    ("rm13", "the two stacked scenes on different scales", "P=actors(L,reg,r,fr,96,1000,fl,72,104,1048,null);",
     "P=actors(L,reg,r,fr,96,i?900:1000,fl,72,104,1048,null);",
     "test_hero_frames.TestTheSceneIsTheRecordedValues.test_both_scenes_share_one_scale_and_one_cycle"),
    ("rm14", "a verdict word that is not the checker's", 'return {"word": out["worst"], "token": VERDICT_TOKEN[out["worst"]],',
     'return {"word": "PASS", "token": "green",', "test_hero_frames.TestResultsView.test_verdicts_are_the_checkers_and_metrics_are_recorded"),
    ("rm15", "a contact speed of zero for a run without contact", 'speed = {"text": "No contact"}', 'speed = {"value": m2(0)}',
     "test_hero_frames.TestResultsView.test_verdicts_are_the_checkers_and_metrics_are_recorded"),
    ("rm16", "the speed chart smoothed between cycles", "pts.push([X(j),Y(r.v[j])]);pts.push([X(j+1),Y(r.v[j])]);",
     "pts.push([X(j),Y(r.v[j])]);pts.push([X(j+1),Y(r.v[j+1])]);", "test_hero_frames.TestResultsView.test_the_speed_chart_is_the_recorded_speeds"),
    ("rm17", "the title card advances the cycle", '{"hold": 0, "ms": 2000, "label": "Title card", "card": TITLE_CARD}',
     '{"from": 0, "to": 20, "ms": 100, "label": "Title card", "card": TITLE_CARD}', "test_hero_frames.TestPlayback.test_the_cycle_at_every_millisecond"),
    ("rm18", "the other run's outline in every single view", "if(D.compare&&r.log_latency>0){", "if(D.compare){",
     "test_hero_frames.TestTheSceneIsTheRecordedValues.test_the_other_runs_outline_only_in_the_slow_log_single_view"),
    ("rm19", "the speed plate not kept inside its band", "px0=Math.max(72,Math.min(body-144,1232-288));", "px0=body-144;",
     "test_hero_frames.TestPixelRegions.test_every_item_lies_inside_its_region"),
    ("rm20", "tick for cycle in the clock", 'f.clock_cycle="Cycle "+kk;', 'f.clock_cycle="Tick "+kk;', "test_hero_frames.TestTextRules.test_sizes_pairs_and_words"),
    ("rm21", "a verdict word in the replay (the checker callout)", '"K2": "Stopping-distance rule broken"', '"K2": "FAIL: stopping-distance rule broken"',
     "test_hero_frames.TestTextRules.test_sizes_pairs_and_words"),
    ("rm22", "flag plates allowed to overlap", "if(p.t===t&&x<p.x+p.w+12&&p.x<x+w+12){ok=false;}", "if(false){ok=false;}",
     "test_hero_frames.TestTheTimeRule.test_flag_plates_never_overlap_and_no_stem_passes_a_plate"),
    ("rm23", "R78's first red in place of the token (5.87:1 on R78's surface)", '"coral": "#ff9b8a",', '"coral": "#ff665e",',
     "test_hero_page.TestSpecTokens.test_the_palette_is_the_token_table_and_its_ratios"),
    ("rm24", "a brief wait drawn as running", "return 3                                      # A5: brief waits, never drawn as running",
     "return 0", "test_hero_page.TestWhatItShows.test_the_kernel_lane_and_the_blocked_write"),
    ("rm25", "the comparison counts from the other row's log write (the 15-cycle wording)",
     'n = r["slow"]["tick"] - before[-1][0]', 'n = r["slow"]["tick"] - min(q["kernel"]["sends"][-1][0] for q in rows) - 1',
     "test_hero_page.TestWhatAppearsWhen.test_the_comparison_says_only_what_was_confirmed"),
    ("rm26", "a state kept between cycles (the scrubber never goes back)", 'el("scrub").value=S.tick;',
     'if(S.tick>=el("scrub").value){el("scrub").value=S.tick;}', "test_hero_frames.TestTheTimeRule.test_scrubbing_backward_and_jumping_give_the_same_frames"),
    ("rm27", "the checker's sentence on the main view", 'L.text("caption","explain",48,192,fr.caption[1],24,"secondary","canvas");',
     'L.text("caption","explain",48,192,r.rules[0].sentence,24,"secondary","canvas");',
     "test_hero_page.TestWhatItShows.test_the_labels_and_where_the_checkers_words_are"),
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
                start, "-p", pattern], path, 1200)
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
    say("T-05 R81: red, green, mutants and determinism of the hero page")
    say("commit under test: %s; the page before R81: host/hero_page.py of %s" % (commit, old))
    say("python3 %s; nodejs %s" % (sys.version.split()[0], sh([node, "--version"], REPO).stdout.strip() if node else "MISSING"))
    say("every clone is made here from this repository (build/r81/ removed first); tests run as:")
    for start, pattern in SUITES:
        say("  $ python3 -I -W ignore::ResourceWarning -m unittest discover -v -s %s -t %s -p %s" % (start, start, pattern))

    say()
    say("== RED: the new tests on the page before R81 ==")
    path, head = clone("red", commit)
    p = sh(["git", "checkout", "-q", old, "--", "host/hero_page.py", PAGE], path)
    assert p.returncode == 0, p.stderr
    say("$ git clone . build/r81/red; git checkout %s; git checkout %s -- host/hero_page.py %s" % (head[:7], old, PAGE))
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
    held = red.get(NOT_A_RED, ["missing", ""])
    say("not a red, not judged (the old page under this card's harness; R78's record shows the old page held it):")
    say("    %-5s %s" % (held[0], NOT_A_RED.split(".", 1)[1]))
    say("          %s" % held[1])

    say()
    say("== GREEN: the same tests on the commit under test ==")
    path, head = clone("green", commit)
    say("$ git clone . build/r81/green; git checkout %s" % head[:7])
    say("host/hero_page.py sha256 %s" % sha(os.path.join(path, "host/hero_page.py")))
    green, tails = run_tests(path)
    for t in tails:
        say("  " + t)
    for item, tests in ITEMS:
        check(all(green.get(t, [""])[0] == "ok" for t in tests), "GREEN %s: %d of %d tests pass" % (
            item, sum(green.get(t, [""])[0] == "ok" for t in tests), len(tests)))
    check(green.get(NOT_A_RED, [""])[0] == "ok", "GREEN scrubbing backward and jumping give the same frames")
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
        say("$ (cd build/r81/green && %s --out ../page-%s.html)" % (" ".join(GEN), label))
        say(p.stdout.strip())
        outs.append((label, out))
    path, head = clone("clone2", commit)
    out = os.path.join(path, "page-clone2.html")
    p = sh(GEN + ["--out", "page-clone2.html"], path)
    say("$ git clone . build/r81/clone2; (cd build/r81/clone2 && %s --out page-clone2.html)" % " ".join(GEN))
    say(p.stdout.strip())
    outs.append(("second clone", out))
    for label, out in outs:
        ok = os.path.exists(out) and os.path.getsize(out) == len(on_disk) and len(on_disk) > 100000
        if ok:
            with open(out, "rb") as f:
                ok = f.read() == on_disk
        check(ok, "identical to the committed page: %s (%d B)" % (label, os.path.getsize(out) if os.path.exists(out) else 0))
    say()
    say("r81 red/green: %s" % ("ALL PASS" if FAILED == 0 else "%d FAILED" % FAILED))
    return 0 if FAILED == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
