#!/usr/bin/env python3
"""throwaway, not product code (S-03): each condition of tools/loop/suite-par.py removed once, in a scratch copy, and
the test named for it shown failing there (CLAUDE.md, T-01 M5: every condition a check claims is shown failing once).

Usage (repository root): python3 -I -B docs/evidence/S-03/mutants.py [JOBS]      (prints the record; exit 0 or 1)
For each mutant: a temporary folder (under TMPDIR) gets this tree's tests/host/run.py, Makefile,
tools/loop/serial-modules.txt and docs/evidence/S-03/tools, and tools/loop/suite-par.py with one text replaced (the
text must be in the file exactly once, checked for every mutant before any runs); the test module runs there with
`python3 -I tests/host/run.py docs/evidence/S-03/tools` in a built environment (PATH, HOME, TMPDIR, LANG). A mutant is
CAUGHT only if every test named for it ran and did not end `ok`. First the same folder without a change: all tests
must pass there, or nothing is judged. Last line: MUTANTS=<caught>/<n> caught by their named tests, BASELINE=<ok|bad>.
Try 1 (2026-12-12) named test_a2_class_set_up_that_fails for m08 as well and gave 32/33: with the class set-up
failing no test runs, so the child's `testsRun > 0` fails it without unittest's verdict; that name was this list's
fault and is gone from m08. Not shown failing on their own, because `ran != own` covers them once a module has a
test: the child's `testsRun > 0` and judge()'s `ran < 1` (test_a2_module_whose_set_up_skips_every_test and
test_a2_class_set_up_that_fails pass through all three).
"""
import concurrent.futures
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
TOOL = "tools/loop/suite-par.py"
COPIES = ("tests/host/run.py", "Makefile", "tools/loop/serial-modules.txt", "docs/evidence/S-03/tools/s03kit.py",
          "docs/evidence/S-03/tools/test_s03_suite_par.py")
LINE = re.compile(r"^(\w+) \(test_s03_suite_par\.(\w+)\.\w+\) \.\.\. (.*)$")

# (name, what is removed, the text, its replacement, the tests named for it)
MUTANTS = [
    ("m01", "a module's exit status is not read",
     "    elif job.rc != 0:\n", "    elif False:\n", ["test_a2_exit_status_that_is_not_0_after_a_good_record"]),
    ("m02", "a module's record need not say ok",
     '    elif rec.get("ok") is not True:\n', "    elif False:\n", ["test_a2_exit_status_0_after_a_failed_test"]),
    ("m03", "a module without a result record passes",
     '        job.why = "its process ended with exit %s and left no result record" % job.rc\n', '        job.why = ""\n',
     ["test_a2_process_that_ends_early_with_exit_0"]),
    ("m04", "a module need not run every test it was given",
     '    elif not isinstance(rec.get("ran"), int) or rec["ran"] < 1 or rec["ran"] != rec.get("own"):\n',
     "    elif False:\n", ["test_a2_run_that_stops_before_its_last_test"]),
    ("m05", "tests that belong to no module file are not counted",
     '    elif rec.get("orphans") != 0:\n', "    elif False:\n", ["test_a2_tests_in_a_package_below_the_folder"]),
    ("m06", "the modules' tests need not add up to the folder's",
     '            elif full and not f_why and sum(j.rec["own"] for j in mine) != mine[0].rec["folder_total"]:\n',
     "            elif False:\n", ["test_a2_modules_whose_tests_do_not_add_up_to_the_folders"]),
    ("m07", "a module killed at its timeout is not failed",
     '                j.why = "TIMEOUT: still running after %d s, killed" % opts.timeout\n', '                j.why = ""\n',
     ["test_a2_module_that_hangs_past_its_timeout"]),
    ("m08", "unittest's own verdict is not read",
     "    ok = result.testsRun > 0 and result.wasSuccessful()\n", "    ok = result.testsRun > 0\n",
     ["test_a2_failing_test", "test_a2_erroring_test", "test_a2_unexpected_success"]),
    ("m09", "a module file without tests is not refused",
     "    if not own:\n", "    if False:\n", ["test_a2_empty_test_set_in_a_module"]),
    ("m10", "a folder without a test module is not refused",
     "            if not names:\n", "            if False:\n", ["test_a2_empty_folder", "test_a2_no_tests_at_all"]),
    ("m11", "a folder's processes need not agree on its number of tests",
     "            elif len(totals) > 1:\n", "            elif False:\n",
     ["test_a2_folder_whose_processes_count_differently"]),
    ("m12", "only the module's own file is loaded (probe run 1's form)",
     '        whole = loader.discover(start, pattern="test_*.py", top_level_dir=start)\n',
     "        whole = loader.discover(start, pattern=name, top_level_dir=start)\n",
     ["test_module_that_needs_a_siblings_import"]),
    ("m13", "a test belongs to the module that defines its class",
     "            self.owner[id(t)] = module.__name__\n", "            self.owner[id(t)] = type(t).__module__\n",
     ["test_class_imported_into_two_modules_counts_as_run_py_counts_it"]),
    ("m14", "a failed contract_layout step is not read",
     "            if rc != 0:\n                troubles.append(\"contract_layout", "            if False:\n"
     "                troubles.append(\"contract_layout", ["test_contract_layout_step"]),
    ("m15", "what a module leaves running is not killed",
     "                kill_group(j)       # what the module left behind in its process group\n", "",
     ["test_what_a_module_leaves_running_is_killed"]),
    ("m16", "a signal does not stop the run",
     '            state["stop"] = "signal %d" % num\n', "            pass\n", ["test_sigterm_kills_the_modules_and_fails"]),
    ("m17", "--jobs does not limit the modules running at once",
     "        while pending and len(running) < limit:\n", "        while pending:\n",
     ["test_two_jobs_run_two_modules_at_once_and_one_job_does_not"]),
    ("m18", "the serial list's modules run with the others",
     'jobs.append(Job(s, n, "serial" if s + "/" + n in serial else "parallel"))', 'jobs.append(Job(s, n, "parallel"))',
     ["test_listed_modules_run_one_at_a_time_after_the_others"]),
    ("m19", "the serial phase runs --jobs modules at a time",
     '            run_phase([j for j in jobs if j.phase == "serial"], 1, opts, state, work)\n',
     '            run_phase([j for j in jobs if j.phase == "serial"], opts.jobs, opts, state, work)\n',
     ["test_listed_modules_run_one_at_a_time_after_the_others"]),
    ("m20", "a list line that names no module is not refused",
     "        if parts[0] not in known:\n", "        if False:\n", ["test_a_bad_list_is_refused"]),
    ("m21", "pgrep's exit 0 is not read",
     "        if p.returncode == 0:\n", "        if False:\n",
     ["test_a5_stand_in_process_with_qemus_name_is_refused", "test_a5_pgrep_answers"]),
    ("m22", "pgrep's other exits are not read",
     "        elif p.returncode != 1:\n", "        elif False:\n", ["test_a5_pgrep_answers"]),
    ("m23", "a pgrep that cannot be run is not read",
     '        why.append("pgrep could not be run (%s): whether a QEMU runs is not known" % type(e).__name__)\n',
     "        pass\n", ["test_a5_pgrep_answers"]),
    ("m24", "pgrep is asked for the full 18-character name",
     'QEMU_NAME = "qemu-system-x86" ', 'QEMU_NAME = "qemu-system-x86_64" ',
     ["test_a5_stand_in_process_with_qemus_name_is_refused", "test_a5_pgrep_is_asked_for_the_15_character_name"]),
    ("m25", "active.pid is not read",
     "        if os.path.getsize(ACTIVE_PID) > 0:\n", "        if False:\n", ["test_a5_active_pid_file"]),
    ("m26", "a block log without its exit line is not read",
     "        if now < began.timestamp() + limit + BLOCK_GRACE:\n", "        if False:\n",
     ["test_a5_block_log_without_its_exit_line"]),
    ("m27", "a block log's exit line is not looked for",
     "        if ended:\n            continue\n", "", ["test_a5_block_log_without_its_exit_line"]),
    ("m28", "a block without a readable time limit has none",
     "        limit = 86400\n", "        limit = 0\n", ["test_a5_block_log_without_its_exit_line"]),
    ("m29", "--only prints the full suite's result lines",
     '        label = "host-test" if full else "only"\n', '        label = "host-test"\n',
     ["test_only_runs_the_given_modules_and_never_prints_a_host_test_line", "test_only_fails_as_the_full_run_does"]),
    ("m30", "--failfast does not stop the run",
     '                state["stop"] = "--failfast: %s failed" % j.path\n', "                pass\n",
     ["test_failfast_starts_nothing_after_the_first_failure"]),
    ("m31", "the pins are not compared",
     "            if now_pins[k] != PINS[k]:\n", "            if False:\n",
     ["test_changed_run_py_is_refused", "test_changed_recipe_is_refused_and_a_change_elsewhere_is_not"]),
    ("m32", "a pin is not this tree's text",
     '    "run.py": "3', '    "run.py": "4', ["test_the_pins_are_this_trees_run_py_and_recipe"]),
    ("m33", "a name in two folders is taken for --only",
     "                if len(hits) != 1:\n", "                if len(hits) < 1:\n", ["test_only_names"]),
]


def run_copy(name, old, new, source):
    top = tempfile.mkdtemp(prefix="s03-mut-%s-" % name)
    try:
        for rel in COPIES:
            os.makedirs(os.path.dirname(os.path.join(top, rel)), exist_ok=True)
            shutil.copyfile(os.path.join(ROOT, rel), os.path.join(top, rel))
        for d in ("home", "tmp"):
            os.makedirs(os.path.join(top, d))
        with open(os.path.join(top, TOOL), "w", encoding="utf-8") as f:
            f.write(source.replace(old, new) if old else source)
        env = {"PATH": "/usr/bin:/bin", "HOME": os.path.join(top, "home"), "TMPDIR": os.path.join(top, "tmp"),
               "LANG": "C.UTF-8"}
        try:
            p = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "tests/host/run.py",
                                "docs/evidence/S-03/tools"], cwd=top, env=env, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=900)
            out, rc = p.stdout, p.returncode
        except subprocess.TimeoutExpired as e:
            out, rc = (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), 124
        results = {}
        for line in out.split("\n"):
            m = LINE.match(line)
            if m:
                results[m.group(1)] = m.group(3)
        return rc, results
    finally:
        shutil.rmtree(top, ignore_errors=True)


def main(argv):
    jobs = int(argv[1]) if len(argv) > 1 else 6
    with open(os.path.join(ROOT, TOOL), encoding="utf-8") as f:
        source = f.read()
    print("# S-03 mutants of %s, sha256 %s" % (TOOL, hashlib.sha256(source.encode("utf-8")).hexdigest()))
    for rel in COPIES[3:]:
        with open(os.path.join(ROOT, rel), "rb") as f:
            print("# %s sha256 %s" % (rel, hashlib.sha256(f.read()).hexdigest()))
    bad = [m[0] for m in MUTANTS if source.count(m[2]) != 1]
    if bad:
        print("MUTANTS: the text of %s is not in the file exactly once; nothing was run" % ", ".join(bad))
        return 1
    rc, base = run_copy("base", "", "", source)
    not_ok = sorted(k for k, v in base.items() if v != "ok")
    print("BASELINE exit=%d tests=%d not ok=%d %s" % (rc, len(base), len(not_ok), " ".join(not_ok)))
    if rc != 0 or not base or not_ok:
        print("MUTANTS=0/%d caught by their named tests, BASELINE=bad" % len(MUTANTS))
        return 1
    caught = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        futures = [pool.submit(run_copy, m[0], m[2], m[3], source) for m in MUTANTS]
        for m, fut in zip(MUTANTS, futures):
            rc, res = fut.result()
            named = dict((t, res.get(t, "NOT RUN")) for t in m[4])
            hit = all(v not in ("ok", "NOT RUN") for v in named.values()) and all(t in base for t in m[4])
            caught += 1 if hit else 0
            others = sorted(k for k, v in res.items() if v != "ok" and k not in named)
            print("%s %s: %s; exit=%d tests=%d; named: %s; others not ok: %s" % (
                m[0], "CAUGHT" if hit else "NOT CAUGHT", m[1], rc, len(res),
                ", ".join("%s=%s" % (k, named[k].split()[0]) for k in m[4]), " ".join(others) if others else "none"))
    print("MUTANTS=%d/%d caught by their named tests, BASELINE=ok" % (caught, len(MUTANTS)))
    return 0 if caught == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
