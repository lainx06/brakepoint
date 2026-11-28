#!/usr/bin/env python3
"""throwaway, not product code (S-02 E2q, R186). Makes SYNTHETIC run folders for tries of
docs/evidence/S-02/scratch/e2q_readout.py (--trial); nothing it writes is a record or a run.

Usage (repository root): python3 -I -B docs/evidence/S-02/q2/trial_gen.py --out <new folder> --commit <rev>
    --src-hang <sha256> --src-crash <sha256>
<rev> is the commit the synthetic build record names (the readout reads e2_<n>.c's blob there); the two SHA-256 are
those blobs'. Each case is <out>/<case>/records/ (build-q2.txt, the two manifests) and <out>/<case>/runs/e2-hang-T,
e2-crash-T (run.txt, serial.log). The rows imitate the two controllers' designs on the lab's forms
(docs/trace-format.md); the SCENARIO lines and simd's own F1/F5 FAULT lines are copied from the committed T-04d matrix
run docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z (read from git at HEAD). The binaries are a few bytes of
text each, dumped as the guest's autorun does (od -An -tx1 -v). Cases: pass (as designed), then one planted change
per case, named by the reading it should trip (see CASES).
"""

import argparse
import hashlib
import os
import re
import subprocess
import sys

RUN_REF = "docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z/serial.log"
ROWS = {"M1": (None, None), "M2": (None, None), "M3": ("F2", 250), "M4": ("F3", 250), "M5": (None, None)}
SPAWN = 2
PGID = 4242


def git_blob(path):
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null"}
    p = subprocess.run(["/usr/bin/git", "cat-file", "blob", "HEAD:" + path], stdin=subprocess.DEVNULL,
                       capture_output=True, env=env, timeout=60, check=True)
    return p.stdout.decode("latin-1")


def ref_rows():
    """{row: (SCENARIO line, [simd FAULT F1/F5 lines])} of the committed matrix run."""
    out, cur = {}, None
    for raw in git_blob(RUN_REF).split("\n"):
        line = raw.rstrip("\r")
        m = re.match(r"^=== CRASHLAB BEGIN simd\.(M\d)$", line)
        if m:
            cur = m.group(1)
            out[cur] = [None, []]
            continue
        if line.startswith("=== CRASHLAB END simd."):
            cur = None
        elif cur and line.startswith("SCENARIO "):
            out[cur][0] = line
        elif cur and re.match(r"^FAULT \d+ F[15] ", line):
            out[cur][1].append(line)
    return out


def sha(b):
    return hashlib.sha256(b).hexdigest()


def od(data):
    return "".join(" " + " ".join("%02x" % b for b in data[i:i + 16]) + "\n" for i in range(0, len(data), 16))


def simd_section(row, ctrl, ref, plant):
    scen, own_faults = ref
    n = int(re.search(r" ticks_total=(\d+) ", scen).group(1))
    fault, at = ROWS[row]
    events = {}

    def ev(t, line):
        events.setdefault(t, []).append(line)

    for fl in own_faults:
        ev(int(fl.split(" ")[1]), fl)
    first = SPAWN + 1
    ev(first, "WRITER %d open uid=1000 gid=1000 type=default__ctl" % first)
    ev(first, "CLIENT %d device=motor access=w pid=%d uid=1000 gid=1000 type=default__ctl" % (first, PGID))
    k = plant.get("accepts", 100 if ctrl == "e2-hang" else 3)
    acc = list(range(first, first + k))
    for i, t in enumerate(acc):
        ev(t, "ACCEPT %d %d 500" % (t, i + 1))
    last = acc[-1]
    close = None
    if ctrl == "e2-crash":
        close = last + 1
    elif fault == "F2":
        close = at
    if close is not None and not plant.get("no_close"):
        ev(close, "WRITER %d close" % close)
    if fault and not plant.get("no_fault"):
        sig = "SIGKILL" if fault == "F2" else "SIGSTOP"
        sent = "0" if ctrl == "e2-crash" else plant.get("sent", "1")
        ev(at, "FAULT %d %s signal=%s pgid=%d sent=%s" % (at, fault, sig, PGID, sent))
    for t, line in plant.get("extra", []):
        ev(t, line)
    lines = [scen]
    for t in range(n + 1):
        if t in plant.get("drop_trace", ()):
            pass
        else:
            if t < first:
                st = "IDLE"
            elif close is not None and t > close and not plant.get("no_close"):
                st = "DISCONNECTED"
            elif t >= last + 10 and not plant.get("no_expiry"):
                st = "EXPIRED"
            else:
                st = "OK"
            cmd = 500 if st == "OK" else 0
            lines.append("TRACE %d %d %d %d %s 7000 10000 0 1 0 0 %d" % (t, t * 5000, cmd * 1000, cmd, st,
                                                                        1000000000 + t * 10000000))
        lines += events.get(t, [])
    summ = "SUMMARY ticks=%d trace=%d accept=%d writer=%d stall=0 log=0 fault=%d contact=none max_lateness_ns=1000 " \
           "lost=0 complete=%s" % (n, n + 1, k, 1 + (close is not None), len(own_faults) + (1 if fault else 0),
                                   plant.get("complete", "1"))
    lines.append(summ)
    body = "=== CRASHLAB BEGIN simd.%s\n%s\n" % (row, "\n".join(lines))
    if not plant.get("no_end"):
        body += "=== CRASHLAB END simd.%s rc=0\n" % row
    return body, n


def runner_section(row, ctrl, n, scen_sha, bins, plant):
    fault, at = ROWS[row]
    hang = ctrl == "e2-hang"
    killed = 1 if hang and fault != "F2" else 0
    exit_tick = n if killed else (at + 1 if hang else SPAWN + 4)
    lines = ["RUN scenario=%s scenario_sha256=%s controller=%s controller_sha256=%s simd_sha256=%s fault=%s "
             "at_tick=%s args=0" % (row_file(row), scen_sha, ctrl, sha(bins[ctrl]), sha(bins["simd"]),
                                    fault or "none", at if at else "none"),
             "SPAWN simd_pid=4241 controller_pid=%d controller_pgid=%d controller_tick=%s cred_uid=1000 cred_gid=1000 "
             "settypeid=ctl euid=-1 euid_open_errno=2 euid_devctl_errno=0" % (PGID, PGID, plant.get("spawn", SPAWN))]
    if fault:
        lines.append("ARM fault=%s at_tick=%d pgid=%d result=OK" % (fault, at, PGID))
    lines.append("EXIT simd_rc=0 controller=signaled:9 stopped_tick=%s exit_tick=%d killed_by_runner=%d group_gone=%s "
                 "user_gone=1 escaped_pid=none escaped_pgid=none escaped_pgid_errno=0 controller_pgid_seen=%d "
                 "escaped_gone=none user_probe_rc=0 user_probe_errno=0 timeout=%s" % (
                     at if hang and fault == "F3" else "none", exit_tick, killed, plant.get("group_gone", "1"), PGID,
                     plant.get("timeout", "0")))
    return "=== CRASHLAB BEGIN runner.%s\n%s\n=== CRASHLAB END runner.%s rc=%s\n" % (
        row, "\n".join(lines), row, plant.get("rc", "0"))


def row_file(row):
    return {"M1": "f0.scn", "M2": "f1.scn", "M3": "f2.scn", "M4": "f3.scn", "M5": "f5.scn"}[row]


# case: {ctrl: {row: plant}} plus run-level plants under the key "run"
CASES = {
    "pass": {},
    "a1_trace_tick_missing": {"e2-hang": {"M1": {"drop_trace": (400,)}}},
    "a1_summary_incomplete": {"e2-hang": {"M2": {"complete": "0"}}},
    "a2_record_after_end": {"e2-crash": {"M2": {"extra": [(700, "ACCEPT 701 4 500")]}}},
    "a3_hard_timeout": {"e2-hang": {"M4": {"timeout": "1", "rc": "3"}}},
    "a4_group_not_gone": {"e2-hang": {"M5": {"group_gone": "0"}}},
    "a5_no_spawn_tick": {"e2-crash": {"M1": {"spawn": "none"}}},
    "d_hang_99_accepts": {"e2-hang": {"M2": {"accepts": 99}}},
    "d_crash_no_close": {"e2-crash": {"M5": {"no_close": True}}},
    "b1_hang_fault_not_sent": {"e2-hang": {"M3": {"sent": "0"}}},
    "b1_crash_no_fault_line": {"e2-crash": {"M4": {"no_fault": True}}},
    "b2_hang_no_expiry": {"e2-hang": {"M1": {"no_expiry": True}}},
    "inputs_crash_dump_differs": {"run": {"e2-crash": {"bad_dump": True}}},
    "complete_two_done_lines": {"run": {"e2-hang": {"two_done": True}}},
    "unreadable_section_not_ended": {"e2-crash": {"M5": {"no_end": True}}},
    "inputs_serial_not_run_txt": {"run": {"e2-hang": {"serial_changed_after": True}}},
}


def make_case(out, case, commit, srcs, refs):
    plants = CASES[case]
    rec_dir = os.path.join(out, case, "records")
    os.makedirs(rec_dir)
    build_lines = ["build-q2: SYNTHETIC (trial_gen.py, case %s)" % case, "commit=%s" % commit]
    runs = []
    for ctrl in ("e2-hang", "e2-crash"):
        n = ctrl[3:]
        rp = plants.get("run", {}).get(ctrl, {})
        bins = {b: ("synthetic binary %s for %s\n" % (b, case)).encode() * 3 for b in ("simd", "runner", "lab_test",
                                                                                        ctrl)}
        man = ["profile=matrix", "matrix_ctl_name=%s" % ctrl, "matrix_ctl_src=docs/evidence/S-02/scratch/e2_%s.c" % n,
               "matrix_ctl_src_sha256=%s" % srcs[n], "ktrace_rows=none"]
        man += ["%s  stage/bin/%s" % (sha(bins[b]), b) for b in sorted(bins)]
        mtext = ("\n".join(man) + "\n").encode()
        with open(os.path.join(rec_dir, "e2-%s-deploy-manifest.txt" % n), "wb") as f:
            f.write(mtext)
        imgs = {"ifs": b"ifs " + ctrl.encode(), "vmdk": b"vmdk " + ctrl.encode(), "disk": b"disk " + ctrl.encode()}
        build_lines.append("file e2_%s_manifest %s/clone/build/deploy-manifest.txt sha256=%s bytes=%d" % (
            n, n, sha(mtext), len(mtext)))
        for k, v in imgs.items():
            build_lines.append("file e2_%s_%s %s/clone/build/image/output/%s sha256=%s bytes=%d" % (n, k, n, k, sha(v),
                                                                                                   len(v)))
        parts = ["boot line\n", "=== CRASHLAB BEGIN env\nuname -a: synthetic\n=== CRASHLAB END env rc=0\n"]
        for b in sorted(bins):
            data = bins[b] if not (rp.get("bad_dump") and b == ctrl) else bins[b][:-1] + b"X"
            parts.append("=== CRASHLAB DUMP BEGIN %s %d\n%s=== CRASHLAB DUMP END %s\n" % (b, len(data), od(data), b))
        parts.append("=== CRASHLAB BEGIN lab_test\nLAB runner_sha256=%s simd_sha256=%s controller=%s "
                     "controller_sha256=%s\nKTRACE-ROWS none\nTESTS total=5 pass=0 fail=0 inconclusive=5\n"
                     "=== CRASHLAB END lab_test rc=1\n" % (sha(bins["runner"]), sha(bins["simd"]), ctrl,
                                                         sha(bins[ctrl])))
        simds, runners = [], []
        for row in ROWS:
            p = plants.get(ctrl, {}).get(row, {})
            s, nt = simd_section(row, ctrl, refs[row], p)
            scen_sha = re.search(r"^SCENARIO sha256=([0-9a-f]{64}) ", refs[row][0]).group(1)
            simds.append(s)
            runners.append(runner_section(row, ctrl, nt, scen_sha, bins, p))
        parts += runners + simds
        parts.append("=== CRASHLAB DONE rc=1\n")
        if rp.get("two_done"):
            parts.append("=== CRASHLAB DONE rc=1\n")
        serial = "".join(parts).encode("latin-1")
        run_dir = os.path.join(out, case, "runs", "%s-T" % ctrl)
        os.makedirs(run_dir)
        with open(os.path.join(run_dir, "serial.log"), "wb") as f:
            f.write(serial + (b"changed after run.txt\n" if rp.get("serial_changed_after") else b""))
        runs.append((run_dir, ctrl, n, serial, imgs))
    build_lines.append("build_q2=OK")
    btext = ("\n".join(build_lines) + "\n").encode()
    with open(os.path.join(rec_dir, "build-q2.txt"), "wb") as f:
        f.write(btext)
    for run_dir, ctrl, n, serial, imgs in runs:
        rt = ["e2-run: SYNTHETIC (trial_gen.py, case %s)" % case, "run=%s" % os.path.basename(run_dir),
              "ctrl=%s" % ctrl, "build_record_sha256=%s" % sha(btext)]
        for k, v in imgs.items():
            rt.append("file e2_%s_%s runs/%s/image/output/%s sha256=%s bytes=%d" % (n, k, os.path.basename(run_dir),
                                                                                    k, sha(v), len(v)))
        rt += ["qemu_rc=0", "stop_how=guest", "serial_sha256=%s" % sha(serial), "serial_bytes=%d" % len(serial),
               "done_lines=1"]
        with open(os.path.join(run_dir, "run.txt"), "w") as f:
            f.write("\n".join(rt) + "\n")


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--out", required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--src-hang", required=True)
    ap.add_argument("--src-crash", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("trial_gen: %s exists (refusing to overwrite)" % a.out)
        return 1
    refs = ref_rows()
    if sorted(refs) != sorted(ROWS) or any(v[0] is None for v in refs.values()):
        print("trial_gen: the reference run's rows are not M1-M5 with a SCENARIO line each")
        return 1
    for case in CASES:
        make_case(a.out, case, a.commit, {"hang": a.src_hang, "crash": a.src_crash}, refs)
        print("trial_gen: case %s" % case)
    print("trial_gen: %d cases under %s" % (len(CASES), a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
