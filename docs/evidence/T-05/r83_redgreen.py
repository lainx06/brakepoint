#!/usr/bin/env python3
"""T-05, ruling R83 (the final polish from the design review of the R82 screenshots): red then green for each of
its thirteen items, each from a fresh clone; mutants of the new page, each of which a named test must catch (R83's
own, then R82's 16 and R81's 27 again, to show that the earlier tests still bite); and the page's determinism
(twice, and from a second clone).

  python3 -I docs/evidence/T-05/r83_redgreen.py COMMIT OLD_COMMIT > docs/evidence/T-05/r83-redgreen.txt

COMMIT is the commit under test, OLD_COMMIT the commit whose host/hero_page.py is the page before R83 (R82's).
Everything runs in clones made here under build/r83/ (removed first, so nothing is reused). Red: the clone of COMMIT
with host/hero_page.py and the committed page taken from OLD_COMMIT, the tests unchanged. Besides the tests listed
per item, ALSO_RED names the older tests whose expected numbers R83 itself changed (the paired lanes' rows, the
slider's width); they fail on the old page for that reason, and nothing else may fail there. Green: the clone of
COMMIT as it is. Mutants: the clone of COMMIT with one piece of host/hero_page.py changed; a mutant is "caught"
when the named test fails or errors. Three earlier mutants change a line that R83 rewrote; CARRIED gives the same
change on the line as it now stands. The clone, test-run and parsing functions are those of r81_redgreen.py. Exit
0 only if every red test failed, every green test passed, every mutant was caught by its named test and the three
generated pages equal the committed one. Prints no absolute path.
"""

import hashlib
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import r82_redgreen as r82  # noqa: E402

base = r82.base
base.WORK = os.path.join(base.REPO, "build", "r83")
T = "test_hero_frames.TestR83Polish."
H = "test_hero_page.TestSpecTokens."
T01 = T + "test_01_robot_and_person_heights"
T02 = T + "test_02_the_drawn_scrubber_runs_from_616_to_1252"
T03 = T + "test_03_the_paired_trace_rows"
T04 = T + "test_04_the_stacked_headline_is_40_px_and_nothing_else_is"
T05 = T + "test_05_flag_labels_sleeping_stroke_and_axis_text"
T06 = T + "test_06_the_speed_graph"
T07 = T + "test_07_the_speed_plates_outline"
T08 = T + "test_08_the_marker_label_is_as_close_to_its_marker_as_the_speed_plate_allows"
T09 = T + "test_09_the_distance_value_is_centred_under_the_bracket"
T10 = T + "test_10_the_checker_box"
T11 = T + "test_11_left_edges"
T12 = T + "test_12_the_events_heading"
CONTROLS = H + "test_the_controls_are_buttons_at_the_specs_rectangles"
SIZES = H + "test_type_sizes_and_stacks"
SELECTOR = H + "test_r83_the_run_selector_is_one_group"
CLEAR = "test_hero_frames.TestNoLineWithin8pxOfText.test_on_every_sampled_frame"
ITEMS = [
    ("1 robot and person heights", [T01]),
    ("2 controls: the speed buttons and the scrubber", [T02, CONTROLS]),
    ("3 the paired trace's rows", [T03]),
    ("4 the stacked headline at 40 px; the type sizes", [T04, SIZES]),
    ("5 flag labels 22 px, weight 600; sleeping stroke; axis text", [T05]),
    ("6 the speed graph", [T06]),
    ("7 the speed plate's outline", [T07]),
    ("8 the marker label near its marker", [T08]),
    ("9 the distance value centred under the bracket", [T09]),
    ("10 the checker box", [T10]),
    ("11 left edges", [T11]),
    ("12 the Events heading", [T12]),
    ("13 the run selector as one group", [SELECTOR]),
]
# older tests whose expected numbers R83 changed: red on the old page for that reason
ALSO_RED = [
    "test_hero_frames.TestTheSceneIsTheRecordedValues.test_both_scenes_share_one_scale_and_one_cycle",   # the lanes' rows
    "test_hero_frames.TestTheTimeRule.test_the_lane_shows_nothing_after_the_displayed_cycle",            # rows, 32 px
    "test_hero_page.TestSpecTokens.test_every_permitted_text_pair_reaches_7",                            # the slider's width
]
AS_RULED = ("""    for(i=0;i<2;i++){ly=i===0?801:876;
      L.text("trace","lane_label",72,ly+22,rs[i].name,20,"primary","surface");
      lane(L,rs[i],ly,32,p0,pe,zs,f.rows[i].cut,whole,true);
      flags(L,rs[i],f.rows[i],[i===0?764:839],ly,p0,pe,zs,whole);}""",
            """    for(i=0;i<2;i++){ly=i===0?800:872;
      L.text("trace","lane_label",72,ly+22,rs[i].name,20,"primary","surface");
      lane(L,rs[i],ly,32,p0,pe,zs,f.rows[i].cut,whole,true);
      flags(L,rs[i],f.rows[i],[i===0?768:840],ly,p0,pe,zs,whole);}""")
# (name, what the mutant does, old text, new text, the test that must catch it)
MUTANTS = [
    ("qm1", "the single view's figures at their old heights", 'P=actors(L,"scene_phys",r,fr,96,1208,520,104,144,1232,other);',
     'P=actors(L,"scene_phys",r,fr,96,1208,520,80,120,1232,other);', T01),
    ("qm2", "the person's body 0.8 of the height again (body and head no longer 144 px)", "bh=ph-2*hr-2;", "bh=Math.round(ph*0.8);", T01),
    ("qm3", "the scrubber drawn from x=612", "xs=function(t){return 616+636*t/END;}", "xs=function(t){return 612+640*t/END;}", T02),
    ("qm4", "the second speed button where it was", "#sp-1{left:396px;", "#sp-1{left:384px;", CONTROLS),
    ("qm5", "the paired rows exactly as R83 rules them (768/800/840/872): a flag label then comes within 8 px of a stroke",
     AS_RULED[0], AS_RULED[1], CLEAR),
    ("qm6", "the paired axis back at the panel's border", 'L.text("trace","axis_name",72,936,"Cycle",20,"secondary","surface");}\n}',
     'L.text("trace","axis_name",72,946,"Cycle",20,"secondary","surface");}\n}', T03),
    ("qm7", "the stacked headline at 32 px", 'f.compare[0]||"Two recorded runs",40,"primary","canvas",{bold:true});',
     'f.compare[0]||"Two recorded runs",32,"primary","canvas",{bold:true});', T04),
    ("qm8", "a second 40 px text (the single view's headline)", 'L.text("caption","headline",48,154,fr.caption[0],56,',
     'L.text("caption","headline",48,154,fr.caption[0],40,', T04),
    ("qm9", "flag labels at 20 px", 'e.flag,22,e.checker||e.kind==="contact"?"coral":"primary","surface",{weight:600,',
     'e.flag,20,e.checker||e.kind==="contact"?"coral":"primary","surface",{weight:600,', T05),
    ("qm10", "flag labels without their weight", '"surface",{weight:600,own:"fp-"+e.id,', '"surface",{own:"fp-"+e.id,', T05),
    ("qm11", "the normal-log line dashed 10/6", '{open:true,dash:i===0?"":"10 8",d:{row:r.row}});', '{open:true,dash:i===0?"":"10 6",d:{row:r.row}});', T06),
    ("qm12", "the graph's event symbols without their outline", 'L[L.length-1].stroke="surface";L[L.length-1].sw=2;', "", T06),
    ("qm13", "the speed plate's 2 px cyan outline", 'px0,256,288,104,"surface","line",1,{rx:8,id:"plate-speed"});',
     'px0,256,288,104,"surface","cyan",2,{rx:8,id:"plate-speed"});', T07),
    ("qm14", "the marker label always left of the speed plate", "lx=Math.max(72,Math.min(mx-8,1232-lw));", "lx=Math.max(72,px0-16-lw);", T08),
    ("qm15", "the marker label 8 px from the speed plate", "side=[px0-16-lw,px0+288+16];", "side=[px0-8-lw,px0+288+8];", T08),
    ("qm16", "the distance value 20 px off the bracket's midpoint", "gx=Math.max(72,Math.min(mid-gw/2,1232-gw));",
     "gx=Math.max(72,Math.min(mid-gw/2-20,1232-gw));", T09),
    ("qm17", "the checker's message at its old x", 'L.text("checker","callout_msg",1304,192,', 'L.text("checker","callout_msg",1296,192,', T10),
    ("qm18", "the checker box with square corners", '{rx:8,id:"callout"});', '{id:"callout"});', T10),
    ("qm19", "the scene note 12 px in", 'L.text("scene_dist","scene_label",72,608,', 'L.text("scene_dist","scene_label",84,608,', T11),
    ("qm20", "the stacked run labels 12 px in", 'L.text(reg,"run_label",48,top+22,', 'L.text(reg,"run_label",60,top+22,', T11),
    ("qm21", "the Events heading at the list's edge, not its text column", 'L.text("events","ev_title",1292,448,', 'L.text("events","ev_title",1280,448,', T12),
    ("qm22", "the Events heading at weight 700", 'L.text("b_events","ev_title",1388,244,"Events",24,"primary","canvas",{weight:650});',
     'L.text("b_events","ev_title",1388,244,"Events",24,"primary","canvas",{bold:true});', T12),
    ("qm23", "the middle tab with rounded corners", "width:216px;height:56px;border-radius:0;border-left:1px solid var(--line);border-right:0}",
     "width:216px;height:56px;border-radius:8px;border-left:1px solid var(--line);border-right:0}", SELECTOR),
    ("qm24", "the selected tab changes the group's outline colour", "#tab-0.on,#tab-1.on,#tab-both.on{border-color:var(--line)}\n", "", SELECTOR),
    ("qm25", "a 22 px size class missing from the CSS", ".s22{font-size:22px}", "", SIZES),
]
# earlier mutants whose line R83 rewrote: the same change on the line as it now stands
CARRIED = {
    "pm3": ('L.rect("scene_dist","ghost_key",72,622,24,14,"","line",2,{dash:GDASH});', 'L.rect("scene_dist","ghost_key",72,622,24,14,"","line",2);'),
    "pm14": ('L.text("checker","callout_label",1304,152,', 'L.text("checker","callout_label",1304,136,'),
    "rm13": ("P=actors(L,reg,r,fr,96,1000,fl,88,112,1048,null);", "P=actors(L,reg,r,fr,96,i?900:1000,fl,88,112,1048,null);"),
}
say, check, sh, clone, run_tests, sha = base.say, base.check, base.sh, base.clone, base.run_tests, base.sha


def carried(mutants):
    return [(n, w, CARRIED[n][0], CARRIED[n][1], t) if n in CARRIED else (n, w, o, c, t) for n, w, o, c, t in mutants]


def main(argv):
    commit, old = argv[1], argv[2]
    if os.path.isdir(base.WORK):
        shutil.rmtree(base.WORK)
    os.makedirs(base.WORK)
    node = shutil.which("nodejs") or shutil.which("node")
    say("T-05 R83: red, green, mutants and determinism of the hero page after the final polish")
    say("commit under test: %s; the page before R83: host/hero_page.py of %s" % (commit, old))
    say("python3 %s; nodejs %s" % (sys.version.split()[0], sh([node, "--version"], base.REPO).stdout.strip() if node else "MISSING"))
    say("every clone is made here from this repository (build/r83/ removed first); tests run as:")
    for start, pattern in base.SUITES:
        say("  $ python3 -I -W ignore::ResourceWarning -m unittest discover -v -s %s -t %s -p %s" % (start, start, pattern))

    say()
    say("== RED: the tests on the page before R83 ==")
    path, head = clone("red", commit)
    p = sh(["git", "checkout", "-q", old, "--", "host/hero_page.py", base.PAGE], path)
    assert p.returncode == 0, p.stderr
    say("$ git clone . build/r83/red; git checkout %s; git checkout %s -- host/hero_page.py %s" % (head[:7], old, base.PAGE))
    say("host/hero_page.py sha256 %s (the generator before R83)" % sha(os.path.join(path, "host/hero_page.py")))
    red, tails = run_tests(path)
    for t in tails:
        say("  " + t)
    listed = {t for _, tests in ITEMS for t in tests}
    for item, tests in ITEMS:
        bad = [t for t in tests if red.get(t, ["missing"])[0] in ("FAIL", "ERROR")]
        check(len(bad) == len(tests), "RED item %s: %d of %d tests fail on the old page" % (item, len(bad), len(tests)))
        for t in tests:
            say("    %-5s %s" % (red.get(t, ["missing", ""])[0], t.split(".", 1)[1]))
            say("          %s" % red.get(t, ["", "did not run"])[1])
    others = sorted(k for k, v in red.items() if v[0] != "ok" and k not in listed)
    check(others == sorted(ALSO_RED), "RED besides these, only the %d older tests whose numbers R83 changed fail on the old page; "
          "the other %d tests of both files pass there" % (len(ALSO_RED), sum(v[0] == "ok" for v in red.values())))
    for k in others:
        say("    %-5s %s" % (red[k][0], k))
        say("          %s" % red[k][1])

    say()
    say("== GREEN: the same tests on the commit under test ==")
    path, head = clone("green", commit)
    say("$ git clone . build/r83/green; git checkout %s" % head[:7])
    say("host/hero_page.py sha256 %s" % sha(os.path.join(path, "host/hero_page.py")))
    green, tails = run_tests(path)
    for t in tails:
        say("  " + t)
    for item, tests in ITEMS:
        check(all(green.get(t, [""])[0] == "ok" for t in tests), "GREEN item %s: %d of %d tests pass" % (
            item, sum(green.get(t, [""])[0] == "ok" for t in tests), len(tests)))
    check(bool(green) and all(v[0] == "ok" for v in green.values()),
          "GREEN every test of both files passes (%d tests: %d in test_hero_frames.py, %d in test_hero_page.py)" % (
              len(green), sum(k.startswith("test_hero_frames.") for k in green), sum(k.startswith("test_hero_page.") for k in green)))

    for title, mutants in (("R83's mutants", MUTANTS), ("R82's mutants again, on the page after R83", carried(r82.MUTANTS)),
                           ("R81's mutants again, on the page after R83", carried(base.MUTANTS))):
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
            check(state[0] in ("FAIL", "ERROR"), "%s caught%s: %s" % (name, " (carried over)" if name in CARRIED else "", what))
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
        say("$ (cd build/r83/green && %s --out ../page-%s.html)" % (" ".join(base.GEN), label))
        say(p.stdout.strip())
        outs.append((label, out))
    path, head = clone("clone2", commit)
    out = os.path.join(path, "page-clone2.html")
    p = sh(base.GEN + ["--out", "page-clone2.html"], path)
    say("$ git clone . build/r83/clone2; (cd build/r83/clone2 && %s --out page-clone2.html)" % " ".join(base.GEN))
    say(p.stdout.strip())
    outs.append(("second clone", out))
    for label, out in outs:
        ok = os.path.exists(out) and os.path.getsize(out) == len(on_disk) and len(on_disk) > 100000
        if ok:
            with open(out, "rb") as f:
                ok = f.read() == on_disk
        check(ok, "identical to the committed page: %s (%d B)" % (label, os.path.getsize(out) if os.path.exists(out) else 0))
    say()
    say("r83 red/green: %s" % ("ALL PASS" if base.FAILED == 0 else "%d FAILED" % base.FAILED))
    return 0 if base.FAILED == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
