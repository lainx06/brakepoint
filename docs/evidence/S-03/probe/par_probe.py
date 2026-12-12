#!/usr/bin/env python3
"""par_probe.py: throwaway (S-03 probe, R412 item 2): every host test module in its own process, JOBS at a time.

Usage (repository root): python3 -I build/s03/probe/par_probe.py OUT_DIR [JOBS [DRIVER]]
Environment of the children: this process's, without the names in DROP and without PATH parts that hold "qnx"
(R311: the serial record was made in a shell that had not loaded the SDP). Prints names only, never values.
Writes OUT_DIR/<n>-<folder>--<module>.txt (each module's output), OUT_DIR/times.txt, OUT_DIR/all.txt (the outputs
in the serial order, each folder's ended by a `host-test...: PASS|FAIL` line as run.py prints it).
"""
import concurrent.futures
import glob
import os
import signal
import subprocess
import sys
import time

DROP_PREFIX = ("QNX_",)
DROP = ("PYTHONDONTWRITEBYTECODE", "MAKEFLAGS", "MAKELEVEL", "MFLAGS")
MODULE_TIMEOUT = 1200
DRIVER = sys.argv[3] if len(sys.argv) > 3 else "build/s03/probe/one.py"


def child_env():
    env = dict(os.environ)
    dropped = sorted(k for k in env if k.startswith(DROP_PREFIX) or k in DROP)
    for k in dropped:
        del env[k]
    parts = env.get("PATH", "").split(":")
    kept = [p for p in parts if "qnx" not in p.lower()]
    env["PATH"] = ":".join(kept)
    return env, dropped, len(parts) - len(kept)


def run_one(job):
    idx, start, name, out_path, env = job
    t0 = time.monotonic()
    with open(out_path, "wb") as out:
        p = subprocess.Popen([sys.executable, "-I", DRIVER, start, name], stdin=subprocess.DEVNULL,
                             stdout=out, stderr=subprocess.STDOUT, env=env, start_new_session=True)
        try:
            rc = p.wait(timeout=MODULE_TIMEOUT)
            note = ""
        except subprocess.TimeoutExpired:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait()
            rc, note = 124, " TIMEOUT"
    return idx, start, name, rc, time.monotonic() - t0, note


def main(argv):
    out_dir = argv[1]
    jobs_n = int(argv[2]) if len(argv) > 2 else max(1, (os.cpu_count() or 2) - 2)
    os.makedirs(out_dir, exist_ok=False)
    env, dropped, path_cut = child_env()
    print("par_probe: jobs=%d dropped names=%s PATH parts left out=%d" % (jobs_n, ",".join(dropped), path_cut))
    t_all = time.monotonic()
    # the recipe's first step (Makefile, host-test): the contract layout program
    pre = []
    os.makedirs("build/host", exist_ok=True)
    if os.path.exists("tests/host/contract_layout.c"):
        for cmd in (["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-Itarget/include", "-o",
                     "build/host/contract_layout", "tests/host/contract_layout.c"], ["build/host/contract_layout"]):
            r = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
            pre.append(r.stdout.decode("utf-8", "replace"))
            if r.returncode != 0:
                print("par_probe: FAIL, %s exit=%d" % (cmd[0], r.returncode))
                return 1
    starts = ["tests/host"] + sorted(d for d in glob.glob("docs/evidence/*/tools") if os.path.isdir(d))
    work = []
    for start in starts:
        for path in sorted(glob.glob(os.path.join(start, "test_*.py"))):
            idx = len(work)
            name = os.path.basename(path)
            out_path = os.path.join(out_dir, "%03d-%s--%s.txt" % (idx, start.replace("/", "_"), name[:-3]))
            work.append((idx, start, name, out_path, env))
    results = [None] * len(work)
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs_n) as pool:
        for res in pool.map(run_one, work):
            results[res[0]] = res
    wall = time.monotonic() - t_all
    with open(os.path.join(out_dir, "times.txt"), "w") as tf:
        for (idx, start, name, rc, secs, note) in results:
            tf.write("%8.2f rc=%d %s %s%s\n" % (secs, rc, start, name, note))
        tf.write("wall_seconds=%.2f jobs=%d modules=%d sum_module_seconds=%.2f\n" % (
            wall, jobs_n, len(results), sum(r[4] for r in results)))
    bad = 0
    with open(os.path.join(out_dir, "all.txt"), "w") as af:
        af.write("".join(pre))
        for start in starts:
            mods = [r for r in results if r[1] == start]
            if not mods:
                continue
            for r in mods:
                with open(work[r[0]][3], encoding="utf-8", errors="replace") as f:
                    af.write("## module %s %s rc=%d%s\n" % (r[1], r[2], r[3], r[5]))
                    af.write(f.read())
            label = "host-test" if start == "tests/host" else "host-test (%s)" % start
            failed = [r for r in mods if r[3] != 0]
            bad += len(failed)
            af.write("%s: %s\n" % (label, "PASS" if not failed else "FAIL (modules: %s)" % " ".join(r[2] for r in failed)))
    print("par_probe: modules=%d not-zero=%d wall_seconds=%.2f" % (len(results), bad, wall))
    for r in results:
        if r[3] != 0:
            print("par_probe: rc=%d %s %s%s" % (r[3], r[1], r[2], r[5]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
