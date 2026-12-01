"""T-07 plan Q-P1 (R326 item 1, R329 Q-L1): what each lab reader prints on a run in the new section form. Throwaway,
not product code; run with `python3 -I -B` from the repository root; writes only under build/t07/rr (refused if it
exists) and prints its record on stdout.

The host-made new-form run: a copy of the committed matrix run docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z
whose serial.log gets, in each simd section, a LAUNCH line right after SCENARIO and a CYCLE line right after each
TRACE line (its times the TRACE line's wall_ns, msgs 0), as T-07's simd prints them (docs/trace-format.md, "The T-07
form"). Nothing else changes, so the run's records that hash serial.log no longer match it: a reader that checks those
hashes first may report that before the new lines. Each reader's exit code and first lines are recorded as printed. A
real new-form run (the block's) has consistent hashes; this record shows the readers' first refusal on this copy only.
Also: lab_test's and sim_test's reader (target/include/sim_trace_read.h, through tests/host/trace_read_host.c) on one
new-form section and on the same section in its committed form.
"""

import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
SRC = "docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z"
WORK = os.path.join(REPO, "build", "t07", "rr")
HOME = os.path.expanduser("~")


def new_form(text):
    out, in_simd = [], False
    for line in text.split("\n"):
        bare = line.rstrip("\r")
        cr = "\r" if line.endswith("\r") else ""
        out.append(line)
        if re.match(r"^=== CRASHLAB BEGIN simd\.", bare):
            in_simd = True
        elif re.match(r"^=== CRASHLAB END simd\.", bare):
            in_simd = False
        elif in_simd and bare.startswith("SCENARIO "):
            out.append("LAUNCH prefix=/dev/sim contract=4 plant=1d" + cr)
        elif in_simd and bare.startswith("TRACE "):
            f = bare.split()
            out.append("CYCLE %s deadline_ns=%s wall_ns=%s done_ns=%s msgs=0%s" % (f[1], f[-1], f[-1], f[-1], cr))
    return "\n".join(out)


def run(cmd, timeout=600):
    env = {"PATH": "/usr/bin:/bin", "HOME": HOME, "LC_ALL": "C"}
    p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=timeout, env=env, stdin=subprocess.DEVNULL)
    lines = (p.stdout + p.stderr).replace(HOME, "~").splitlines()
    print("$ " + " ".join(cmd).replace(HOME, "~"))
    print("  exit=%d, %d line(s); the first 6:" % (p.returncode, len(lines)))
    for l in lines[:6]:
        print("  | " + l[:200])
    rows = [l for l in lines if re.match(r"^\| M[1-5] \|", l) or l.startswith("- the run gate")]
    if rows:
        print("  the verdict rows and the run gate's first line:")
        for l in rows:
            print("  | " + l[:200])
    probs = [l for l in lines if re.search(r"(?i)unknown|malformed|LAUNCH|CYCLE|problem|FAIL|refus", l)]
    print("  lines naming a problem or the new kinds: %d; the first 3:" % len(probs))
    for l in probs[:3]:
        print("  | " + l[:200])


def main():
    if os.path.exists(WORK):
        sys.exit("reader_refusals: %s exists" % WORK)
    os.makedirs(WORK)
    dst = os.path.join(WORK, os.path.basename(SRC))
    shutil.copytree(os.path.join(REPO, SRC), dst)
    log = os.path.join(dst, "serial.log")
    with open(log, "rb") as f:
        old = f.read().decode("latin-1")
    new = new_form(old)
    with open(log, "wb") as f:
        f.write(new.encode("latin-1"))
    n_launch, n_cycle = new.count("\nLAUNCH "), new.count("\nCYCLE ")
    print("host-made new-form run: %s (a copy of %s); LAUNCH lines added %d, CYCLE lines added %d" % (
        os.path.relpath(dst, REPO), SRC, n_launch, n_cycle))
    rel = os.path.relpath(dst, REPO)
    run(["python3", "-I", "-B", "host/evidence.py", "trace-hashes", rel])
    run(["python3", "-I", "-B", "host/evidence.py", "check-run", rel])
    run(["python3", "-I", "-B", "host/a6_check.py", os.path.relpath(WORK, REPO), "--only", os.path.basename(SRC)])
    run(["python3", "-I", "-B", "checker/check.py", "matrix", rel, "--rows", "M1,M2,M3,M4,M5", "--out",
         os.path.relpath(os.path.join(WORK, "verdicts"), REPO)])
    # lab_test's and sim_test's reader, on one section in each form
    exe = os.path.join(WORK, "trace_read_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", os.path.join(REPO, "target", "include"),
                    "-o", exe, os.path.join(REPO, "tests", "host", "trace_read_host.c")], check=True, timeout=120)
    for name, text in (("committed", old), ("new", new)):
        m = re.search(r"(?ms)^=== CRASHLAB BEGIN simd\.M1\r?\n.*?^=== CRASHLAB END simd\.M1 rc=\d+\r?$", text)
        sec = m.group(0).replace("\r", "") + "\n"
        p = os.path.join(WORK, "simd.M1.%s.trace" % name)
        with open(p, "w", encoding="latin-1") as f:
            f.write(sec)
        run([os.path.relpath(exe, REPO), "trace", os.path.relpath(p, REPO), "M1"])


if __name__ == "__main__":
    main()
