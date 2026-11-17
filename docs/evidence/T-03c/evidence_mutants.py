#!/usr/bin/env python3
"""T-03c evidence mutants (card scope 2; plan section 4): each mutant is one edit to a scratch copy of a committed lab
run, made the way the reviews' reproducers made theirs (a TEST line's trace_sha256 recomputed where the edit is inside a
simd section, so the guard under test is what refuses it, not the hash check). Each must be caught:

  - a6 (host/a6_check.py, a separate program, GIT_* removed) refuses the copy with the named reason, and
  - for the C9 mutants, K5 through the row gate only (checker/evidence_in.py and checker/rules.py; the run gate is
    a6, already shown refusing) is INCONCLUSIVE with the named reason.

    python3 -I docs/evidence/T-03c/evidence_mutants.py m1 RUN_FOLDER   (milestone 1: the T-03b-form mutants)
    python3 -I docs/evidence/T-03c/evidence_mutants.py run2 RUN_FOLDER (R129/R131: M114a, M115a-b, M117a on a run made by
                                                                     milestone 2's code; also caught by the row judge)

The run folder is read, never written; every copy is made in a temporary folder and deleted. A CHECK line per claim;
exit 0 only if every CHECK passes. M114, M115 and M117a need a run printed by milestone 2's code (CLIENT lines, the
runner's groups, DENIED with device=): they run on the new lab run at the close.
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
import evidence  # noqa: E402
import evidence_in as ei  # noqa: E402
import rules  # noqa: E402

bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        bad = 1


def span(text, name):
    i = text.index("=== CRASHLAB BEGIN %s\r\n" % name)
    return i, text.index("=== CRASHLAB END %s " % name, i)


def rehash(text, label):
    log = evidence.parse(text.replace("\r", ""), test_owner=evidence.LAB_TEST)
    sha = evidence.sha_text(evidence.section_text("simd." + label, log.sections["simd." + label]))
    return re.sub(r"(?m)^(TEST %s .* trace_sha256=)[0-9a-f]{64}" % re.escape(label), lambda m: m.group(1) + sha, text,
                  count=1)


def in_section(text, name, edit, label=None):
    i, j = span(text, name)
    out = text[:i] + edit(text[i:j]) + text[j:]
    return rehash(out, label) if label else out


def drop_probe(text):
    i = text.index("=== CRASHLAB BEGIN boundary_probe.I1\r\n")
    end = "=== CRASHLAB END boundary_probe.I1 rc=0\r\n"
    j = text.index(end, i) + len(end)
    return text[:i] + text[j:]


def c9_two_at_999(sec):
    kept, out = {"0": False, "1": False}, []
    for l in sec.split("\r\n"):
        if l.startswith("DENIED "):
            w = l[-1]
            if kept[w]:
                continue
            kept[w] = True
            l = re.sub(r"^DENIED \d+ ", "DENIED 999 ", l)
        out.append(l)
    return "\r\n".join(out)


def c9_one_tick_later(sec):
    lines = sec.split("\r\n")
    i = next(k for k, l in enumerate(lines) if l.startswith("DENIED "))
    d = lines.pop(i)
    tick = int(d.split()[1])
    t = next(k for k, l in enumerate(lines) if l.startswith("TRACE %d " % (tick + 1)))
    lines.insert(t + 1, d)
    return "\r\n".join(lines)


def c9_keep_two(sec):
    lines, n = [], 0
    for l in sec.split("\r\n"):
        if l.startswith("DENIED "):
            n += 1
            if 2 <= n <= 31:
                continue
        lines.append(l)
    return "\r\n".join(lines)


def strip_witness(sec):
    return re.sub(r"(WRITER \d+ open) uid=\d+ gid=\d+ type=\S+", r"\1", sec, count=1)


def drop_ctl_refusal(sec):
    return re.sub(r"DENIED \d+ pid=\d+ type=default__ctl result=EPERM writer_held=0\r\n", "", sec, count=1)


# name -> (what it does, the edit, a6's reason, K5's reason or None)
M1 = [
    ("M113a", "the boundary_probe.I1 section removed", drop_probe,
     "I1: no boundary_probe.I1 section", None),
    ("M113b", "open_ctl rc=-1 errno=1 -> rc=3 errno=0 in the probe section",
     lambda t: in_section(t, "boundary_probe.I1", lambda s: s.replace("open_ctl rc=-1 errno=1", "open_ctl rc=3 errno=0")),
     "I1: open_ctl rc=3 errno=0 was not refused (expected errno 1)", None),
    ("M113c", "the signal_simd line removed from the probe section",
     lambda t: in_section(t, "boundary_probe.I1", lambda s: s.replace("signal_simd rc=-1 errno=1\r\n", "")),
     "I1: action signal_simd missing in the probe section", None),
    ("M116a", "simd.C9's WRITER witness cut to a plain WRITER open",
     lambda t: in_section(t, "simd.C9", strip_witness, "C9"),
     "WRITER open line(s) without simd's witness", "carries no uid/gid/type witness"),
    ("M118a", "simd.C9 cut to two DENIED lines, one per window, both at tick 999 (Codex C4)",
     lambda t: in_section(t, "simd.C9", c9_two_at_999, "C9"),
     "simd.C9: DENIED at tick 999, outside 0 .. ticks_total=400 (R118)", "a DENIED line is at tick 999"),
    ("M118b", "simd.C9's first DENIED line moved one tick block later",
     lambda t: in_section(t, "simd.C9", c9_one_tick_later, "C9"),
     "is not in its tick's block", "is placed in tick"),
    ("M118c", "30 of simd.C9's 32 DENIED lines deleted, ticks kept",
     lambda t: in_section(t, "simd.C9", c9_keep_two, "C9"),
     "simd.C9: the motor refusal counts {'denied': 2,", "are not the ones lab_test counted"),
    ("M126", "simd.I1's DENIED line of the probe's open_ctl removed",
     lambda t: in_section(t, "simd.I1", drop_ctl_refusal, "I1"),
     "I1: simd.I1 has no DENIED line of the probe's open_ctl", None),
]


# R129 / R131 #3: the mutants that need a run printed by milestone 2's code (CLIENT lines, the runner's group reads,
# DENIED with device=). The fourth and fifth fields: a check by lab_test's row judge (lab_judge_host, built here from
# target/include) on the edited section -- (command, its reason) -- or None.
def ctl_pid(text, label):
    i, j = span(text, "runner." + label)
    return re.search(r"SPAWN simd_pid=\d+ controller_pid=(\d+) ", text[i:j]).group(1)


def rehash_runner(text, label):
    log = evidence.parse(text.replace("\r", ""), test_owner=evidence.LAB_TEST)
    sha = evidence.sha_text(evidence.section_text("runner." + label, log.sections["runner." + label]))
    return re.sub(r"(?m)^(TEST %s .* runner_section_sha256=)[0-9a-f]{64}" % re.escape(label),
                  lambda m: m.group(1) + sha, text, count=1)


def stayed_in_group(text):
    i, j = span(text, "runner.I2")
    sec = re.sub(r"escaped_pgid=(\d+) escaped_pgid_errno=0 controller_pgid_seen=(\d+)",
                 lambda m: "escaped_pgid=%s escaped_pgid_errno=0 controller_pgid_seen=%s" % (m.group(2), m.group(2)),
                 text[i:j], count=1)
    return rehash_runner(text[:i] + sec + text[j:], "I2")


def drop_controller_clients(text):
    pid = ctl_pid(text, "C1")
    return in_section(text, "simd.C1", lambda s: re.sub(r"CLIENT \d+ device=\w+ access=\w+ pid=%s [^\r\n]*\r\n" % pid, "",
                                                        s), "C1")


def controller_client_as_root(text):
    pid = ctl_pid(text, "C1")
    return in_section(text, "simd.C1", lambda s: re.sub(r"(CLIENT \d+ device=\w+ access=\w+ pid=%s) uid=1000 " % pid,
                                                        r"\1 uid=0 ", s, count=1), "C1")


def window0_as_ctl(text):
    return in_section(text, "simd.C9", lambda s: re.sub(r"DENIED (\d+) device=motor ([^\r\n]* writer_held=0)\r\n",
                                                        r"DENIED \1 device=ctl \2\r\n", s), "C9")


RUN2 = [
    ("M114a", "I2's EXIT escaped_pgid set to controller_pgid_seen (the child stayed in the group)", stayed_in_group,
     "the escape is not shown (R114)", None, ("I2ESCAPE", "INCONCLUSIVE child_not_escaped")),
    ("M115a", "C1's CLIENT lines of the controller removed", drop_controller_clients,
     "no CLIENT line of the controller's pid", None, ("CLIENTS-C1", "INCONCLUSIVE no_simd_witness_for_controller")),
    ("M115b", "the first CLIENT line of C1's controller says uid 0", controller_client_as_root,
     "not the controller's user (R115)", None, ("CLIENTS-C1", "INCONCLUSIVE simd_witness_not_ctl_user")),
    ("M117a", "C9's window-0 refusals named device=ctl", window0_as_ctl,
     "simd.C9: the motor refusal counts {'denied': 16,", "are not the ones lab_test counted",
     ("C9", "INCONCLUSIVE")),
]
SETS = {"m1": M1, "run2": RUN2}


def judge_host():
    exe = os.path.join(tempfile.mkdtemp(), "lab_judge_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", os.path.join(REPO, "target", "include"),
                    "-o", exe, os.path.join(REPO, "tests", "host", "lab_judge_host.c")], check=True, capture_output=True)
    return exe


def section_text_of(text, name):
    i, j = span(text, name)
    end = text.index("\n", j) + 1
    return text[i:end].replace("\r", "")


def judge_check(exe, text, cmd, run_dir):
    """lab_test's row judge on the edited section (its own reader: lab_judge_host), as lab_test would judge it."""
    if cmd == "I2ESCAPE":
        i, j = span(text, "runner.I2")
        m = re.search(r"escaped_pid=(\d+) escaped_pgid=(\w+) escaped_pgid_errno=\d+ controller_pgid_seen=(\w+)",
                      text[i:j])
        vals = [m.group(1), m.group(2) if m.group(2).isdigit() else "-1", m.group(3) if m.group(3).isdigit() else "-1"]
        return subprocess.run([exe, "I2ESCAPE"] + vals, capture_output=True, text=True).stdout.strip()
    fd, path = tempfile.mkstemp()
    with os.fdopen(fd, "w", encoding="latin-1") as f:
        if cmd.startswith("CLIENTS-"):
            label = cmd.split("-", 1)[1]
            f.write(section_text_of(text, "simd." + label))
            args = [exe, "CLIENTS", path, label, ctl_pid(text, label), "-1", "1"]
        else:
            f.write(section_text_of(text, "simd." + cmd))
            sc = dict(t.split("=", 1) for t in re.search(r"(?m)^SCENARIO [^\r\n]*", section_text_of(text, "simd." + cmd))
                      .group(0).split()[1:] if "=" in t)
            appear = sc["person_appear_tick"] if sc["person_appear_tick"] != "none" else "-1"
            args = [exe, cmd, path, cmd, sc["ticks_total"], sc["person_x_mm"], appear, sc["brake_mm_s2"],
                    sc["log_latency_ticks"]]
    out = subprocess.run(args, capture_output=True, text=True).stdout.strip()
    os.remove(path)
    return out


def a6(run_dir, text):
    d = tempfile.mkdtemp()
    try:
        name = os.path.basename(os.path.normpath(run_dir))
        dst = os.path.join(d, "runs", name)
        shutil.copytree(run_dir, dst)
        if text is not None:
            with open(os.path.join(dst, "serial.log"), "wb") as f:
                f.write(text.encode("latin-1"))
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        r = subprocess.run([sys.executable, "-I", os.path.join(REPO, "host", "a6_check.py"), os.path.join(d, "runs"),
                            "--only", name], capture_output=True, text=True, env=env, timeout=900)
        k5 = None
        if text is not None and "simd.C9" in text and "BEGIN simd.C9" in text:
            log, man, _, _ = ei.read_run(dst)
            try:
                k5 = rules.k5(ei.read_row(log, man, "C9", ei.load_thresholds()), ei.load_thresholds()["values"])
            except ei.Refused as e:
                k5 = {"verdict": "INCONCLUSIVE", "reason": "row gate: %s" % e}
        return r.returncode, r.stdout, k5
    finally:
        shutil.rmtree(d)


def main(argv):
    if len(argv) != 3 or argv[1] not in SETS or not os.path.isdir(argv[2]):
        print(__doc__)
        return 2
    run_dir = os.path.abspath(argv[2])
    with open(os.path.join(run_dir, "serial.log"), "rb") as f:
        text = f.read().decode("latin-1")
    print("run %s, serial.log %d bytes, sha256 %s" % (os.path.relpath(run_dir, REPO), len(text),
                                                      evidence.sha_text(text)))
    rc, out, _ = a6(run_dir, None)
    check(rc == 0, "control: a6 accepts the unedited copy (exit %d)" % rc)
    log, man, _, _ = ei.read_run(run_dir)
    k5 = rules.k5(ei.read_row(log, man, "C9", ei.load_thresholds()), ei.load_thresholds()["values"])
    check(k5["verdict"] == "PASS", "control: K5 on the unedited C9 is %s" % k5["verdict"])
    exe = judge_host() if argv[1] == "run2" else None
    if exe is not None:   # the row judge's control: PASS on each unedited section a mutant below is judged on
        for cmd in sorted({e[5][0] for e in SETS[argv[1]] if len(e) > 5}):
            got = judge_check(exe, text, cmd, run_dir)
            check(got.startswith("PASS"), "control: the row judge on the unedited %s: %s" % (cmd, got[:120]))
    for entry in SETS[argv[1]]:
        name, what, edit, a6_reason, k5_reason = entry[:5]
        jd = entry[5] if len(entry) > 5 else None
        mutated = edit(text)
        check(mutated != text, "%s (%s): the edit changes the log (%+d bytes)" % (name, what, len(mutated) - len(text)))
        rc, out, k5 = a6(run_dir, mutated)
        reasons = [l.strip()[2:] for l in out.splitlines() if l.startswith("  - ")]
        hit = next((r for r in reasons if a6_reason in r), None)
        check(rc == 1 and hit is not None, "%s caught by a6: exit %d, %s" % (name, rc, hit or reasons[:3]))
        if k5_reason is not None:
            check(k5 is not None and k5["verdict"] == "INCONCLUSIVE" and k5_reason in k5["reason"],
                  "%s caught by K5 (row gate only): %s, %s" % (name, k5 and k5["verdict"], k5 and k5["reason"]))
        if jd is not None:
            got = judge_check(exe, mutated, jd[0], run_dir)
            check(got.startswith(jd[1]), "%s caught by the row judge: %s" % (name, got[:170]))
    print("T-03c evidence mutants %s: %s" % (argv[1], "every mutant caught" if not bad else "a CHECK failed"))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv))
