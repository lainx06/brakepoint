#!/usr/bin/env python3
"""T-03c milestone 2's mutants (card scope 2; ruling R128: "with red/green and mutants"). Two kinds, each must be caught:

  A. Evidence mutants, on the complete made-up lab run the host tests build (tests/host/checker_lab.py: a run folder a6
     accepts in full, named as a run made after T-03b, so every milestone-2 rule applies): one edit each, the hashes a
     TEST line binds recomputed (as the reviews' reproducers did), so the guard under test is what refuses it. Caught
     by a6 (a separate program, GIT_* removed) with the named reason, and, where the row judge reads the edited lines,
     by it too (lab_judge_host, built here from target/include). K5 is not used here: the made-up C9 holds the motor
     from tick 0, so its no-writer refusal already contradicts the holder (K5 3h); K5's own catches are on a real run
     (mutants-m1.txt, and the new lab run at the close).
  B. Code mutants, for what only QNX runs (the runner, simd, forking_controller) and for the gate: a one-place change in
     a throwaway copy of the tree (git archive of HEAD), then the named host test, which must fail.

    python3 -I docs/evidence/T-03c/mutants_m2.py

R131 adds M131a, M131b (an undocumented CLIENT access value, which a6 and lab_test's reader must refuse) and M131c (the
printer's no-access value undone).

Nothing in the repository is written; every copy is made in a temporary folder and deleted. A CHECK line per claim;
exit 0 only if every CHECK passes. The same mutants run on the new lab run at the card's close (evidence_mutants.py).
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
sys.path.insert(0, os.path.join(REPO, "checker"))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
import evidence  # noqa: E402
import evidence_in as ei  # noqa: E402
import rules  # noqa: E402
import checker_lab as cl  # noqa: E402

ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        bad = 1


def rehash(text, label, kind="simd"):
    """The TEST line of `label` given the hash of the edited printed simd.<label> (trace_sha256) or runner.<label>
    (runner_section_sha256) section."""
    log = evidence.parse(text, test_owner=evidence.LAB_TEST)
    name, key = ("simd." + label, "trace_sha256") if kind == "simd" else ("runner." + label, "runner_section_sha256")
    sha = evidence.sha_text(evidence.section_text(name, log.sections[name]))
    return re.sub(r"(?m)^(TEST %s .* %s=)[0-9a-f]{64}" % (re.escape(label), key), lambda m: m.group(1) + sha, text,
                  count=1)


def in_section(text, name, old, new):
    i = text.index("=== CRASHLAB BEGIN %s\n" % name)
    j = text.index("=== CRASHLAB END %s " % name, i)
    sec = text[i:j]
    assert old in sec, (name, old)
    return text[:i] + sec.replace(old, new, 1) + text[j:]


def drop_fault_line(text):
    """simd.C4 without its FAULT F2 line, SUMMARY's fault count one lower (so the reader still reads the section)."""
    t = in_section(text, "simd.C4", "FAULT 250 F2 signal=SIGKILL pgid=1004 sent=1\n", "")
    i = t.index("=== CRASHLAB BEGIN simd.C4\n")
    j = t.index("=== CRASHLAB END simd.C4 ", i)
    sec = re.sub(r" fault=(\d+) ", lambda m: " fault=%d " % (int(m.group(1)) - 1), t[i:j], count=1)
    return t[:i] + sec + t[j:]


def section_of(text, name):
    i = text.index("=== CRASHLAB BEGIN %s\n" % name)
    j = text.index("\n", text.index("=== CRASHLAB END %s " % name, i)) + 1
    return text[i:j]


def a6(files, serial):
    d = tempfile.mkdtemp()
    try:
        folder = cl.write_run(os.path.join(d, "runs"), dict(files, **{"serial.log": serial}))
        p = subprocess.run([sys.executable, "-I", os.path.join(REPO, "host", "a6_check.py"), os.path.join(d, "runs"),
                            "--only", os.path.basename(folder)], capture_output=True, text=True, env=ENV, timeout=900)
        k5 = None
        log, man, _, _ = ei.read_run(folder)
        try:
            k5 = rules.k5(ei.read_row(log, man, "C9", ei.load_thresholds()), ei.load_thresholds()["values"])
        except ei.Refused as e:
            k5 = {"verdict": "INCONCLUSIVE", "reason": "row gate: %s" % e}
        return p.returncode, p.stdout, k5
    finally:
        shutil.rmtree(d)


def judge_host():
    exe = os.path.join(cl.tmp(), "lab_judge_host_m2")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", os.path.join(REPO, "target", "include"),
                    "-o", exe, os.path.join(REPO, "tests", "host", "lab_judge_host.c")], check=True, capture_output=True)
    return exe


def judge(exe, args, text=None, label=None):
    path = None
    if text is not None:
        fd, path = tempfile.mkstemp(dir=cl.tmp())
        with os.fdopen(fd, "w", encoding="latin-1") as f:
            f.write(text)
    r = subprocess.run([exe, args[0]] + ([path, label] if path else []) + list(args[1:]), capture_output=True,
                       text=True, timeout=120)
    return r.stdout.strip()


# A. name -> (what, edit of the serial text, a6's reason, K5's reason or None, (judge command, its reason) or None)
def evidence_mutants(mod):
    pg = mod.ctl_pid
    return [
        ("M114a", "I2's EXIT escaped_pgid set to controller_pgid_seen (the child stayed in the group)",
         lambda t: rehash(in_section(t, "runner.I2", "escaped_pgid=7001 ", "escaped_pgid=1016 "), "I2", "runner"),
         "runner.I2: EXIT escaped_pgid=1016 controller_pgid_seen=1016: the escape is not shown (R114)", None,
         (["I2ESCAPE", "7001", "1016", "1016"], "INCONCLUSIVE child_not_escaped")),
        ("M114b", "the forking_controller.I2 section removed",
         lambda t: t.replace(section_of(t, "forking_controller.I2"), ""), "I2: no forking_controller.I2 section (R114)",
         None, None),
        ("M115a", "C1's CLIENT line of the controller removed",
         lambda t: rehash(in_section(t, "simd.C1", "CLIENT 0 device=lidar access=r pid=%d uid=1000 gid=1000 "
                                     "type=default__ctl\n" % pg("C1"), ""), "C1"),
         "simd.C1: no CLIENT line of the controller's pid 1001", None,
         ("CLIENTS-C1", "INCONCLUSIVE no_simd_witness_for_controller pid=1001")),
        ("M115b", "that CLIENT line's uid 1000 -> 0",
         lambda t: rehash(in_section(t, "simd.C1", "pid=%d uid=1000" % pg("C1"), "pid=%d uid=0" % pg("C1")), "C1"),
         "simd.C1: CLIENT of pid 1001 is uid=0 gid=1000", None,
         ("CLIENTS-C1", "INCONCLUSIVE simd_witness_not_ctl_user pid=1001")),
        ("M115c", "an unknown client added to C3 (R125 Q3a)",
         lambda t: rehash(in_section(t, "simd.C3", "type=default__ctl\nACCEPT 0 ", "type=default__ctl\nCLIENT 0 "
                                     "device=log access=w pid=4444 uid=1000 gid=1000 type=default__ctl\nACCEPT 0 "), "C3"),
         "simd.C3: an unknown client: pid=4444", None, ("CLIENTS-C3", "INCONCLUSIVE unknown_client pid=4444")),
        ("M115d", "I2's CLIENT line of the escaped child removed (R125 Q3b)",
         lambda t: rehash(in_section(t, "simd.I2", "CLIENT 0 device=lidar access=r pid=7001 uid=1000 gid=1000 "
                                     "type=default__ctl\n", ""), "I2"),
         "simd.I2: no CLIENT line of the escaped child's pid 7001 (R125 Q3b)", None,
         ("CLIENTS-I2", "INCONCLUSIVE no_simd_witness_for_escaped_child pid=7001")),
        ("M117a", "C9's window-0 refusal device=motor -> device=ctl",
         lambda t: rehash(in_section(t, "simd.C9", "device=motor pid=1777", "device=ctl pid=1777"), "C9"),
         "simd.C9: the motor refusal counts {'denied': 1,", None, None),
        ("M117b", "device= removed from C9's DENIED lines (the T-03b form in a new run)",
         lambda t: rehash(in_section(in_section(t, "simd.C9", " device=motor pid=1777", " pid=1777"), "simd.C9",
                                     " device=motor pid=1778", " pid=1778"), "C9"),
         "simd.C9: a DENIED line without device= (the T-03b form) in a run made after T-03b (R117)", None, None),
        ("M128-2a", "the boundary_probe.I1 section edited (euid 1000 -> 999)",
         lambda t: in_section(t, "boundary_probe.I1", "euid rc=1000", "euid rc=999"),
         "TEST I1 probe_section_sha256=", None, None),
        ("M128-2b", "the forking_controller.I2 section edited (a line added)",
         lambda t: in_section(t, "forking_controller.I2", "unparsed_lines=0", "running who=child pid=7001 "
                              "pgid=7001\nunparsed_lines=0"), "TEST I2 fork_section_sha256=", None, None),
        ("M128-5", "C4's FAULT F2 line removed (SUMMARY's count kept in step)",
         lambda t: rehash(drop_fault_line(t), "C4"),
         "rule 11: C4: FAULT lines [], not one F2 at 250", None, ("C4", "INCONCLUSIVE fault_lines=0_not_1")),
        ("M131a", "an undocumented CLIENT access value in simd.I1: access=? (the first T-03c lab run's line)",
         lambda t: rehash(in_section(t, "simd.I1", "writer_held=0\n", "writer_held=0\nCLIENT 4 device=log access=? "
                                     "pid=1001 uid=1000 gid=1000 type=default__ctl\n"), "I1"),
         "simd.I1: CLIENT line 'CLIENT 4 device=log access=? pid=1001", None, ("CLIENTS-I1", "ERR ")),
        ("M131b", "an undocumented CLIENT access value in simd.I1: access=rwx",
         lambda t: rehash(in_section(t, "simd.I1", "writer_held=0\n", "writer_held=0\nCLIENT 4 device=log access=rwx "
                                     "pid=1001 uid=1000 gid=1000 type=default__ctl\n"), "I1"),
         "simd.I1: CLIENT line 'CLIENT 4 device=log access=rwx", None, ("CLIENTS-I1", "ERR ")),
        ("M128-6", "the user probe's keys removed from C1's EXIT",
         lambda t: rehash(in_section(t, "runner.C1", " user_probe_rc=-1 user_probe_errno=3", ""), "C1", "runner"),
         "runner.C1: EXIT user_probe_rc=None is not documented", None, None),
    ]


# B. (name, what, file, old, new, test module, test name the mutant must make fail)
CODE_MUTANTS = [
    ("M128-1", "the gate's REQUIRED list without target/include/lab_judge.h", "host/baseline_gate.py",
     '''            "target/include/lab_judge.h")   # T-03c R128 #1''', ''')   # m: lab_judge.h not required''',
     "test_checker_baseline_gate", "test_baseline_must_guard_each_required_file"),
    ("M128-4", "the runner's deadline armed after window 0", "target/runner/runner.c",
     '''    deadline = mono_ns() + (uint64_t)ticks * 10000000ULL * 4ULL + 30000000000ULL;
    if (is_f4 && run_unapproved(simd, deadline) != 0) {''',
     '''    if (is_f4 && run_unapproved(simd, (uint64_t)-1) != 0) {''',
     "test_t03c_m2_source", "test_r128_4_the_deadline_before_the_f4_windows"),
    ("M128-6c", "the user probe not called", "target/runner/runner.c",
     '''        probe_user(ctl_uid, &user_probe_rc, &user_probe_errno);''', '''        (void)0;''',
     "test_t03c_m2_source", "test_r128_6_the_user_probe_after_the_cleanup"),
    ("M114c", "the runner's read of the child's group removed", "target/runner/runner.c",
     '''            escaped_pgid = getpgid(escaped_pid);''', '''            escaped_pgid = -1;''',
     "test_t03c_m2_source", "test_r114_the_childs_group_before_any_cleanup_signal"),
    ("M114d", "forking_controller's child does not leave the group (setpgid skipped)",
     "target/controllers/forking_controller.c", '''        int rc = setpgid(0, 0);''', '''        int rc = 0;''',
     "test_t03c_m2_source", "test_the_child_checks_and_prints_setpgid_then_opens_the_lidar"),
    ("M115e", "simd's lidar handler records no witness", "target/sim/simd.c",
     '''            witness_open(ctp, SIM_DEV_LIDAR, msg->connect.ioflag);   /* R115 */''', '''            (void)0;''',
     "test_t03c_m2_source", "test_each_handler_witnesses_its_granted_opens"),
    ("M131c", "the core prints a no-access open as access=? again (R131 #1 undone)", "target/include/sim_core.h",
     '''e->access == 0u ? "none" : "?"''', '''e->access == 0u ? "?" : "?"''',
     "test_fixtures", "test_a_stat_is_recorded_as_access_none_and_read"),
    ("M128-3", "unapproved_client's own attempt count (no longer the shared constant)",
     "target/controllers/unapproved_client.c",
     '''#define ATTEMPTS LAB_F4_ATTEMPTS''', '''#define ATTEMPTS 15''',
     "test_lab_judge", "test_one_shared_constant"),
]


def code_mutant(name, what, path, old, new, module, test):
    d = tempfile.mkdtemp()
    try:
        tree = os.path.join(d, "tree")
        os.makedirs(tree)
        a = subprocess.run(["git", "-C", REPO, "archive", "HEAD"], capture_output=True, env=ENV, check=True)
        subprocess.run(["tar", "-x", "-C", tree], input=a.stdout, check=True)
        full = os.path.join(tree, path)
        with open(full, encoding="utf-8") as f:
            src = f.read()
        if src.count(old) != 1:
            check(False, "%s (%s): the edit's text occurs %d times in %s" % (name, what, src.count(old), path))
            return
        with open(full, "w", encoding="utf-8") as f:
            f.write(src.replace(old, new))
        # the control: the same test on the unmutated copy passes
        p = subprocess.run([sys.executable, "-I", "-W", "ignore", "-m", "unittest", "discover", "-s", "tests/host", "-t",
                            "tests/host", "-p", module + ".py", "-k", test], cwd=tree, capture_output=True, text=True,
                           env=ENV, timeout=1800)
        out = p.stdout + p.stderr
        caught = p.returncode != 0 and re.search(r"(?m)^(FAIL|ERROR): %s " % re.escape(test), out) is not None
        check(caught, "%s (%s, %s) caught by %s.%s (exit %d)" % (name, what, path, module, test, p.returncode))
    finally:
        shutil.rmtree(d)


def main():
    head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True, env=ENV).stdout
    print("HEAD %s" % head.strip())
    mod = cl.lab()
    files = cl.lab_run_files()
    serial = files["serial.log"]
    exe = judge_host()
    rc, out, k5 = a6(files, serial)
    check(rc == 0, "control: a6 accepts the made-up run (exit %d)" % rc)
    for name, what, edit, a6_reason, k5_reason, jd in evidence_mutants(mod):
        mutated = edit(serial)
        check(mutated != serial, "%s (%s): the edit changes the log (%+d bytes)" % (name, what, len(mutated) - len(serial)))
        rc, out, k5 = a6(files, mutated)
        reasons = [l.strip()[2:] for l in out.splitlines() if l.startswith("  - ")]
        hit = next((r for r in reasons if a6_reason in r), None)
        check(rc == 1 and hit is not None, "%s caught by a6: exit %d, %s" % (name, rc, hit or reasons[:3]))
        if k5_reason is not None:
            check(k5["verdict"] == "INCONCLUSIVE" and k5_reason in k5["reason"],
                  "%s caught by K5 (row gate only): %s, %s" % (name, k5["verdict"], k5["reason"]))
        if jd is not None:
            cmd, why = jd
            if isinstance(cmd, list):
                got = judge(exe, cmd)
            elif cmd.startswith("CLIENTS-"):
                label = cmd.split("-", 1)[1]
                sec = section_of(mutated, "simd." + label)
                got = judge(exe, ["CLIENTS", str(mod.ctl_pid(label)), str(7001 if label == "I2" else -1), "1"], sec, label)
            else:
                sec = section_of(mutated, "simd." + cmd)
                got = judge(exe, [cmd] + mod_values(cmd) + ["250", "1004", "-1"], sec, cmd)
            check(got.startswith(why), "%s caught by the row judge: %s" % (name, got[:160]))
    for m in CODE_MUTANTS:
        code_mutant(*m)
    print("T-03c milestone 2 mutants: %s" % ("every mutant caught" if not bad else "a CHECK failed"))
    return bad


def mod_values(label):
    """The fixture values lab_judge_host takes for a row (as tests/host/test_lab_judge.py's values())."""
    import sim_model
    fx = {"C4": "f2.scn"}[label]
    with open(os.path.join(REPO, "target", "tests", "fixtures", fx), encoding="ascii") as f:
        sc = sim_model.parse_scenario(f.read())
    return [str(sc["ticks_total"]), str(sc["person_x_mm"]),
            str(-1 if sc["person_appear_tick"] is None else sc["person_appear_tick"]), str(sc["brake_mm_s2"]),
            str(sim_model.log_latency(sc))]


if __name__ == "__main__":
    sys.exit(main())
