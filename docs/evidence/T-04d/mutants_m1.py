#!/usr/bin/env python3
"""T-04d milestone 1 (plan.md sections 1.1-1.5): one mutant per condition the new checks claim (CLAUDE.md T-01 M5 lesson),
each run against its named test in a clean clone of NEW_COMMIT.

    mutants_m1.py NEW_COMMIT

A clean clone (`git clone --no-local`) at build/m1-mutants/clone. First every named test is run on the unchanged clone
and must pass and must have run (T-04c lesson: a mutant counts only if its test runs). Then, for each mutant: one text
replacement in one file (the old text must occur exactly once), the named test run with unittest -k, and the file put
back with git checkout. A mutant is CAUGHT when its test fails as an assertion (it ran, no ERROR, and the failure text holds the mutant's tag). Exit 0 only if every CHECK passes. The clone is removed at the end."""

import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
ROOT = os.path.join(REPO, "build", "m1-mutants")
H = "tests/host"
T = "docs/evidence/T-04d/tools"
# (id, tag, file, old, new, (test folder, test file, -k name), what the mutant removes)
MUTANTS = [
    ("m165-1", "R165", "host/freeze_check.py", "if n >= first and reaches(commit) and (best is None or n > best[0]):",
     "if n >= first and reaches(commit) and (best is None or n < best[0]):", (H, "test_t04d_r165.py",
     "test_red_r165_the_newest_of_four_tags"), "the newest tag: the highest N"),
    ("m165-2", "R165", "host/freeze_check.py", "if n >= first and reaches(commit) and (best is None or n > best[0]):",
     "if n >= first and (best is None or n > best[0]):", (H, "test_t04d_r165.py",
     "test_red_r165_a_newer_tag_off_the_line_is_passed_over"), "only tags that reach the commit"),
    ("m165-3", "R165", "host/freeze_check.py", '''        if m is None:
            raise ValueError("tag %s starts with checker-v''', '''        if m is None:
            continue
            raise ValueError("tag %s starts with checker-v''', (H, "test_t04d_r165.py",
     "FreezeNewestTag.test_red_r165_a_malformed_checker_tag_name_refuses"), "a malformed checker tag name refuses"),
    ("m165-4", "R165", "host/freeze_check.py", "def newest_checker_tag(names, resolve, reaches, first=FIRST_FREEZE_TAG):",
     "def newest_checker_tag(names, resolve, reaches, first=1):", (H, "test_t04d_r165.py",
     "test_tags_before_the_freeze_lines_give_none"), "tags count from checker-v4 (R135 N8)"),
    ("m165-5", "R165", "host/a6_check.py", '''    ck, cp = checker_tag_expected(man.get("git_commit", ""))
    p += cp''', '''    ck, cp = checker_tag_expected(man.get("git_commit", ""))
    p += cp
    ck = next((l.split("=")[0] for l in lines if re.match(r"checker_v[0-9]+=", l)), ck)''', (H, "test_t04d_r165.py",
     "test_an_older_tag_named_where_checker_v7_reaches"), "a6 derives the key; it never takes the manifest's"),
    ("m165-6", "R165", "host/a6_check.py", "    elif v != tc:", "    elif False:", (H, "test_t04d_r165.py",
     "test_the_tag_must_name_the_commit_it_resolves_to"), "the tag line names the commit the tag resolves to"),
    ("m165-7", "R165", "host/a6_check.py", '''    for other in sorted({m.group(1) for m in''', '''    for other in [] or sorted(set() and {m.group(1) for m in''',
     (H, "test_t04d_r165.py", "test_a_missing_tag_is_refused"), "no checker_vM line of another tag"),
    ("m165-8", "R165", "host/a6_check.py", '''    if run_id in MATRIX_V4_RUNS and ck != "checker_v4":''', "    if False:",
     (H, "test_t04d_r165.py", "test_a_committed_checker_v4_run_must_derive_checker_v4"),
     "a committed checker-v4 run derives checker-v4"),
    ("m165-9", "R165", "host/a6_check.py", '''        return freeze_check.NO_TAG_KEY, ["matrix (R165): %s" % e]''',
     "        return freeze_check.NO_TAG_KEY, []", (H, "test_t04d_r165.py",
     "A6NewestTag.test_red_r165_a_malformed_checker_tag_name_refuses"), "a6 refuses a malformed checker tag name"),
    ("m166-1", "R166", "host/ktrace.py", '''        elif e.get("who") != simd:''', "        elif False:",
     (H, "test_t04d_r166_decoder.py", "test_m1_a_mark_on_another_thread"), "M1: a marker on simd's thread only"),
    ("m166-2", "R166", "host/ktrace.py", "    if got != list(range(n + 1)):                                     ",
     "    if False:                                                       ", (H, "test_t04d_r166_decoder.py",
     "test_m2_a_missing_cycle_mark"), "M2: one cycle mark per cycle, 0 .. N"),
    ("m166-3", "R166", "host/ktrace.py", '''          for e in cycles if e["f"]["d1"] != n]''', "          for e in cycles if False]",
     (H, "test_t04d_r166_decoder.py", "test_m2_a_wrong_data1"), "M2: data1 is ticks_total"),
    ("m166-4", "R166", "host/ktrace.py", '''            if (lo is not None and e["t"] < lo) or (hi is not None and e["t"] >= hi):''',
     "            if False:", (H, "test_t04d_r166_decoder.py", "test_m3_a_cycle_mark_after_its_ticks_timer_settime"),
     "M3: a cycle mark in its own cycle"),
    ("m166-5", "R166", "host/ktrace.py", "        if have != want:  ", "        if False:  ",
     (H, "test_t04d_r166_decoder.py", "test_m4_a_missing_fault_mark"), "M4: the fault marks are the FAULT lines"),
    ("m166-6", "R166", "host/ktrace.py", '''                if after is None or e["t"] <= after or (before is not None and e["t"] >= before):''',
     "                if False:", (H, "test_t04d_r166_decoder.py", "test_m4_a_fault_mark_before_its_cycle_mark"),
     "M4: a fault mark in its line's cycle"),
    ("m166-7", "R166", "host/ktrace.py", '''        if c is None or cur is None or line.startswith("t:0x"):''',
     "        if c is None or cur is None:", (H, "test_t04d_r166_decoder.py", "test_a_t0x_line_in_no_known_form_refuses"),
     "parsing: a t:0x line is an event or nothing"),
    ("m166-8", "R166", "host/ktrace.py", '''            if u is None and us is None:
                raise Refused''', '''            if u is None and us is None:
                continue
                raise Refused''', (H, "test_t04d_r166_decoder.py", "test_a_usrevent_line_in_no_known_form_refuses"),
     "parsing: a USREVENT line in a known form only"),
    ("m166-9", "R166", "host/ktrace.py", '''if e["cls"] in ("CONTROL", "PROCESS", "USREVENT") or''', '''if e["cls"] in ("CONTROL", "PROCESS") or''',
     (H, "test_t04d_r166_decoder.py", "test_the_filter_keeps_a_user_event_of_any_process"),
     "the filter keeps every USREVENT"),
    ("m166-10", "R166", "host/ktrace.py", '''    res["markers"] = None if res["run"] in PRE_R166_TRACED_RUNS else {''',
     '''    res["markers"] = None if True else {''', (H, "test_t04d_r166_decoder.py",
     "test_no_marks_in_a_run_after_r166"), "a run after R166 gets the marker check"),
    ("m166-11", "R166", "host/ktrace.py", '''        and (res["markers"] is None or res["markers"]["result"] == "AGREE")''', "",
     (H, "test_t04d_r166_decoder.py", "test_m2_a_missing_cycle_mark"), "check passes only with markers AGREE"),
    ("m166-12", "R166", "target/include/sim_marks.h", "    emit(SIM_MARK_CYCLE, (uint32_t)s->tick, s->sc.ticks_total);",
     "    emit(SIM_MARK_CYCLE, (uint32_t)s->tick + 1u, s->sc.ticks_total);", (H, "test_t04d_r166_marks.py",
     "test_the_marks_agree_with_the_trace"), "simd's cycle mark carries its tick"),
    ("m166-13", "R166", "host/run_report.py", '''        if fails and m["result"] != "AGREE":''', "        if False:",
     (H, "test_t04d_r167.py", "test_markers_disagree_the_kernel_facts_are_inconclusive"),
     "a FAIL row's kernel facts are INCONCLUSIVE when the markers disagree"),
    ("m166-14", "R166", "host/run_report.py", '''    if timeline is None:
        raise Refused("row %s has a kernel trace made after R166''', '''    if False:
        raise Refused("row %s has a kernel trace made after R166''', (H, "test_t04d_r167.py",
     "test_every_traced_row_needs_its_timeline_after_r166"), "every traced row after R166 needs its timeline"),
    ("m167-1", "R167", "host/run_report.py", '''            o = {"cycle": int(f[1]), "access": c.get("access")}''',
     '''            o = {"cycle": int(f[1]), "access": "r"}''', (H, "test_t04d_r167.py",
     "test_a3_each_rows_device_use_equals_awks_count"), "each open's access, from its CLIENT line"),
    ("m167-2", "R167", "host/run_report.py", '''            if d["controller_pid"] is not None and c.get("pid") == str(d["controller_pid"]):''',
     "            if True:", (H, "test_t04d_r167.py", "test_a_child_of_the_controller_is_another_process"),
     "only the SPAWN line's pid is the controller"),
    ("m167-3", "R167", "host/run_report.py", '''            d["log_writes"][f[3]] = d["log_writes"].get(f[3], 0) + 1''',
     '''            d["log_writes"][f[3]] = d["log_writes"].get(f[3], 0) + (f[3] != "end")''', (H, "test_t04d_r167.py",
     "test_every_log_outcome"), "every LOG outcome is counted"),
    ("m167-4", "R167", "host/run_report.py", '''", 0 writes" if dev == "log" and''', '''"" if dev == "log" and''',
     (H, "test_t04d_r167.py", "test_the_log_never_opened"), "R167's words: log device: never opened, 0 writes"),
    ("mB-1", "R198", T + "/plant_identity.py", "                same = rc == 0 and got == want",
     "                same = rc == 0", (T, "test_plant_identity.py", "test_a_seeded_core_change_is_different"),
     "B1 compares the replayed lines"),
    ("mB-2", "R198", T + "/plant_identity.py", "            usable(name, secs[name])\n", "",
     (T, "test_plant_identity.py", "test_an_unusable_section_is_refused"), "B1 checks each section is usable first"),
    ("mB-3", "R198", T + "/plant_identity.py", "    same = pa == pb and la == lb", "    same = la == lb",
     (T, "test_plant_identity.py", "test_one_changed_plant_byte_is_different"), "B2 compares the plant lines"),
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
    print("mutants, milestone 1: clone of %s" % new_c)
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
    print("mutants, milestone 1: %s" % ("every CHECK passed" if not bad else "%d CHECK(s) failed" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
