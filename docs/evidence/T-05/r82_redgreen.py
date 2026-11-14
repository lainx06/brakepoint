#!/usr/bin/env python3
"""T-05, ruling R82 (six polish items after the lead's screenshot check of R81): red then green for each item, each
from a fresh clone; mutants of the new page, each of which a named test must catch (R82's own, and R81's 27 again,
to show that the earlier tests still bite on the polished page); and the page's determinism (twice, and from a
second clone).

  python3 -I docs/evidence/T-05/r82_redgreen.py COMMIT OLD_COMMIT > docs/evidence/T-05/r82-redgreen.txt

COMMIT is the commit under test, OLD_COMMIT the commit whose host/hero_page.py is the page before R82 (the page the
lead's screenshot check accepted). Everything runs in clones made here under build/r82/ (removed first, so nothing
is reused). Red: the clone of COMMIT with host/hero_page.py and the committed page taken from OLD_COMMIT, the tests
unchanged. Green: the clone of COMMIT as it is. Mutants: the clone of COMMIT with one piece of host/hero_page.py
changed; a mutant is "caught" when the named test fails or errors. The clone, test-run and parsing functions are
those of r81_redgreen.py, imported from beside this file. Exit 0 only if every red test failed, every green test
passed, every mutant was caught by its named test and the three generated pages equal the committed one. Prints no
absolute path.
"""

import hashlib
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import r81_redgreen as base  # noqa: E402

base.WORK = os.path.join(base.REPO, "build", "r82")
POLISH = "test_hero_frames.TestR82Polish."
CARDS = "test_hero_page.TestWhatAppearsWhen.test_the_results_cards"
P1 = POLISH + "test_p1_the_other_runs_outline_is_dashed_and_stands_on_the_far_lane_line"
P2 = POLISH + "test_p2_one_face_line_a_quarter_down_and_a_front_edge_at_the_recorded_front"
P3 = POLISH + "test_p3_shelves_are_filled_units_with_item_blocks_in_the_scenery_colour"
P4 = POLISH + "test_p4_results_scenes_are_one_close_up_of_the_last_metre_and_a_half"
P5 = POLISH + "test_p5_the_callouts_two_lines_are_centred_in_their_box"
P6 = POLISH + "test_p6_an_event_is_highlighted_only_while_its_cycle_is_in_the_trace_window"
ITEMS = [
    ("P1 the other run's outline: dashed, on the far lane line, 28 px above the robot's base", [P1]),
    ("P2 one face line a quarter down; the front-edge line at the recorded front", [P2]),
    ("P3 filled shelf units with item blocks, scenery colour only", [P3]),
    ("P4 the Results scenes: one close-up, its caption, the bracket or the contact mark", [P4, CARDS]),
    ("P5 the checker callout's text centred in its box", [P5]),
    ("P6 an event highlighted only while its cycle is in the trace window", [P6]),
]
# (name, what the mutant does, old text, new text, the test that must catch it)
MUTANTS = [
    ("pm1", "the outline not dashed", '"","line",2,{dash:GDASH,d:{row:ghost.row,front:gx}});}',
     '"","line",2,{d:{row:ghost.row,front:gx}});}', P1),
    ("pm2", "the outline on the robot's own base again", 'L.rect(reg,"ghost",gr,fl-FAR-rh,', 'L.rect(reg,"ghost",gr,fl-rh,', P1),
    ("pm3", "the legend sample solid", 'L.rect("scene_dist","ghost_key",84,622,24,14,"","line",2,{dash:GDASH});',
     'L.rect("scene_dist","ghost_key",84,622,24,14,"","line",2);', P1),
    ("pm4", "the far lane line 10 px above the base, as before (the outline floats above it)",
     'L.line(reg,"scenery",x,fl-far,x+w,fl-far,"lane",2,"16 12",{part:"lane_line"});',
     'L.line(reg,"scenery",x,fl-10,x+w,fl-10,"lane",2,"16 12",{part:"lane_line"});', P1),
    ("pm5", "the second face line back (the crosshair)",
     '  /* the contact boundary: a line on the body whose right side is the recorded front */',
     '  L.line(reg,"face",fx-12,fl-rh+4,fx-12,fl-4,"canvas",2,"");', P2),
    ("pm6", "the front-edge line centred on the front (1.5 px past the contact boundary)",
     'L.line(reg,"front_edge",fx-1.5,fl-rh,fx-1.5,fl,', 'L.line(reg,"front_edge",fx,fl-rh,fx,fl,', P2),
    ("pm7", "a shelf unit with an outline box around it", 'part("shelf",ux,uy,t,h);part("shelf",ux+w-t,uy,t,h);',
     'L.rect(reg,"scenery",ux,uy,w,h,"","scenery",2);part("shelf",ux,uy,t,h);part("shelf",ux+w-t,uy,t,h);', P3),
    ("pm8", "item blocks floating 3 px above their boards", "uy+(b[0]+1)*(ch+t)-bh,", "uy+(b[0]+1)*(ch+t)-bh-3,", P3),
    ("pm9", "the Results scenes on the whole-aisle scale again",
     "PX=cu?function(um){return a+(um-cu.left_um)*(b-a)/(cu.right_um-cu.left_um);}:function(um){return sxa(um,a,b);};",
     "PX=function(um){return sxa(um,a,b);};", P4),
    ("pm10", "the second card on its own scale", "return a+(um-cu.left_um)*(b-a)/(cu.right_um-cu.left_um);}",
     "return a+(um-cu.left_um)*(b-a-(i?40:0))/(cu.right_um-cu.left_um);}", P4),
    ("pm11", "the word Contact on a run without a recorded contact", 'if(r.contact!==null){L.line(reg,"end_tick",',
     'if(true){L.line(reg,"end_tick",', P4),
    ("pm12", "the close-up caption missing", "if(cu){L.text(reg,\"end_caption\",", "if(false){L.text(reg,\"end_caption\",", P4),
    ("pm13", "the close-up starts 2.0 m before the person while its caption says 1.5 m", "CLOSEUP_BEFORE_UM = 1500000",
     "CLOSEUP_BEFORE_UM = 2000000", CARDS),
    ("pm14", "the callout's first line where it was (not centred)", 'L.text("checker","callout_label",1296,156,',
     'L.text("checker","callout_label",1296,140,', P5),
    ("pm15", "the latest event always highlighted (the stale highlight)",
     "var last=i===shown.length-1&&e.tick>=win[0]&&e.tick<win[1];", "var last=i===shown.length-1;", P6),
    ("pm16", "an event of the window's first cycle not highlighted",
     "var last=i===shown.length-1&&e.tick>=win[0]&&e.tick<win[1];", "var last=i===shown.length-1&&e.tick>win[0]&&e.tick<win[1];", P6),
]
say, check, sh, clone, run_tests, sha = base.say, base.check, base.sh, base.clone, base.run_tests, base.sha


def main(argv):
    commit, old = argv[1], argv[2]
    if os.path.isdir(base.WORK):
        shutil.rmtree(base.WORK)
    os.makedirs(base.WORK)
    node = shutil.which("nodejs") or shutil.which("node")
    say("T-05 R82: red, green, mutants and determinism of the hero page after the six polish items")
    say("commit under test: %s; the page before R82: host/hero_page.py of %s" % (commit, old))
    say("python3 %s; nodejs %s" % (sys.version.split()[0], sh([node, "--version"], base.REPO).stdout.strip() if node else "MISSING"))
    say("every clone is made here from this repository (build/r82/ removed first); tests run as:")
    for start, pattern in base.SUITES:
        say("  $ python3 -I -W ignore::ResourceWarning -m unittest discover -v -s %s -t %s -p %s" % (start, start, pattern))

    say()
    say("== RED: the tests on the page before R82 ==")
    path, head = clone("red", commit)
    p = sh(["git", "checkout", "-q", old, "--", "host/hero_page.py", base.PAGE], path)
    assert p.returncode == 0, p.stderr
    say("$ git clone . build/r82/red; git checkout %s; git checkout %s -- host/hero_page.py %s" % (head[:7], old, base.PAGE))
    say("host/hero_page.py sha256 %s (the generator before R82)" % sha(os.path.join(path, "host/hero_page.py")))
    red, tails = run_tests(path)
    for t in tails:
        say("  " + t)
    listed = {t for _, tests in ITEMS for t in tests}
    for item, tests in ITEMS:
        bad = [t for t in tests if red.get(t, ["missing"])[0] in ("FAIL", "ERROR")]
        check(len(bad) == len(tests), "RED %s: %d of %d tests fail on the old page" % (item, len(bad), len(tests)))
        for t in tests:
            say("    %-5s %s" % (red.get(t, ["missing", ""])[0], t.split(".", 1)[1]))
            say("          %s" % red.get(t, ["", "did not run"])[1])
    others = sorted(k for k, v in red.items() if v[0] != "ok" and k not in listed)
    check(others == [], "RED nothing else fails on the old page: every other test of both files passes there (%d of %d)" % (
        sum(v[0] == "ok" for k, v in red.items() if k not in listed), len(red) - len(listed)))
    for k in others:
        say("    %-5s %s" % (red[k][0], k))

    say()
    say("== GREEN: the same tests on the commit under test ==")
    path, head = clone("green", commit)
    say("$ git clone . build/r82/green; git checkout %s" % head[:7])
    say("host/hero_page.py sha256 %s" % sha(os.path.join(path, "host/hero_page.py")))
    green, tails = run_tests(path)
    for t in tails:
        say("  " + t)
    for item, tests in ITEMS:
        check(all(green.get(t, [""])[0] == "ok" for t in tests), "GREEN %s: %d of %d tests pass" % (
            item, sum(green.get(t, [""])[0] == "ok" for t in tests), len(tests)))
    check(bool(green) and all(v[0] == "ok" for v in green.values()),
          "GREEN every test of both files passes (%d tests: %d in test_hero_frames.py, %d in test_hero_page.py)" % (
              len(green), sum(k.startswith("test_hero_frames.") for k in green), sum(k.startswith("test_hero_page.") for k in green)))

    for title, mutants in (("R82's mutants", MUTANTS), ("R81's mutants again, on the page after R82", base.MUTANTS)):
        say()
        say("== MUTANTS (%s): one change to host/hero_page.py each, in a fresh clone; the named test must catch it ==" % title)
        for name, what, old_text, new_text, test in mutants:
            path, head = clone(name, commit)
            gen = os.path.join(path, "host/hero_page.py")
            with open(gen, encoding="utf-8") as f:
                source = f.read()
            if source.count(old_text) != 1:
                check(False, "%s: the text to change is in the generator %d times (once needed)" % (name, source.count(old_text)))
                shutil.rmtree(path)
                continue
            with open(gen, "w", encoding="utf-8", newline="") as f:
                f.write(source.replace(old_text, new_text))
            got, _ = run_tests(path)
            more = sorted(k for k, v in got.items() if v[0] != "ok" and k != test)
            state = got.get(test, ["missing", ""])
            check(state[0] in ("FAIL", "ERROR"), "%s caught: %s" % (name, what))
            say("    %s %s" % (state[0], test))
            say("          %s" % state[1])
            say("          also failing: %d other test(s)" % len(more))
            shutil.rmtree(path)

    say()
    say("== DETERMINISM: the page generated twice, and from a second clone ==")
    committed = os.path.join(base.REPO, base.PAGE)
    in_commit = sh(["git", "show", "%s:%s" % (commit, base.PAGE)], base.REPO).stdout.encode("utf-8")
    with open(committed, "rb") as f:
        on_disk = f.read()
    check(len(on_disk) > 100000 and on_disk == in_commit, "the page in the working tree is the page of %s (%d B, sha256 %s)" % (
        commit[:7], len(on_disk), hashlib.sha256(on_disk).hexdigest()))
    outs = []
    for label in ("first", "second"):
        out = os.path.join(base.WORK, "page-%s.html" % label)
        p = sh(base.GEN + ["--out", out], os.path.join(base.WORK, "green"))
        say("$ (cd build/r82/green && %s --out ../page-%s.html)" % (" ".join(base.GEN), label))
        say(p.stdout.strip())
        outs.append((label, out))
    path, head = clone("clone2", commit)
    out = os.path.join(path, "page-clone2.html")
    p = sh(base.GEN + ["--out", "page-clone2.html"], path)
    say("$ git clone . build/r82/clone2; (cd build/r82/clone2 && %s --out page-clone2.html)" % " ".join(base.GEN))
    say(p.stdout.strip())
    outs.append(("second clone", out))
    for label, out in outs:
        ok = os.path.exists(out) and os.path.getsize(out) == len(on_disk) and len(on_disk) > 100000
        if ok:
            with open(out, "rb") as f:
                ok = f.read() == on_disk
        check(ok, "identical to the committed page: %s (%d B)" % (label, os.path.getsize(out) if os.path.exists(out) else 0))
    say()
    say("r82 red/green: %s" % ("ALL PASS" if base.FAILED == 0 else "%d FAILED" % base.FAILED))
    return 0 if base.FAILED == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
