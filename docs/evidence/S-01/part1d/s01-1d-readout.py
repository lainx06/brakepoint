#!/usr/bin/env python3
"""THROWAWAY, NOT PRODUCT CODE. S-01 part 1d readout (R217, after the owner-approved run-block.sh run of block-1d.sh).

Run from the repository root, in the sandbox, after every QEMU run has ended:
    python3 -I -B docs/evidence/S-01/part1d/s01-1d-readout.py > build/s01/1d/readout-1d.txt
(then copied by hand to docs/evidence/S-01/part1d/readout-1d.txt).

Written from scratch-copies/s01-1c-readout.py (part 1c's readout) with part 1d's step names. Two changes besides
the names: the console is one file (console-block-1d.txt) plus the per-step consoles and the run-block.sh log, and the
check for leftover home-folder text builds its search string from HOME instead of spelling a path (A5 item 4 counted
part 1c's spelled string as an absolute path, R219 deviation 2).

It reads ~/s01-scratch and build/run-block/ (never writes there), and writes only:
  - docs/evidence/S-01/part1d/records/   the small records of every part-1d step (HOME written as ~), a listing.txt
                                         with the size and SHA-256 of every file in each scratch folder, and the
                                         console files;
  - build/s01/1d/readout/                an unchanged `git archive checker-v7` for the R212 driver.
Both must not exist before. It prints the readout on stdout. Every verdict from the driver is labelled
"checker-v7 rules, run gate not run" and is never evidence of any verdict (R212).
"""

import hashlib
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~")
SCR = os.path.join(HOME, "s01-scratch")
RUNS = os.path.join(SCR, "runs")
P1D = "docs/evidence/S-01/part1d"
OUT = os.path.join(P1D, "records")
W = "build/s01/1d/readout"
SC = "docs/evidence/S-01/scratch-copies"
LABEL = "checker-v7 rules, run gate not run"
BLOCK_SHA = "707ec1eaf7feae8de0a3eee7844b1fa623cfe84e7f5b7865eb0003a9221b0f64"
RB_LOG = "build/run-block/%s-20261122T164023Z.log" % BLOCK_SHA

STEPS = ["Sn2q", "health-Sn2q", "Qn2q", "compare-Sn2q-Qn2q", "decode-Sn2q", "G-Sn2q"]
CONSOLES = ["block-1d", "Sn2q", "health-Sn2q", "Qn2q", "compare-Sn2q-Qn2q", "decode-Sn2q", "G-Sn2q"]
KEEP = {"command.txt", "env.txt", "summary.txt", "time.txt", "dumps.txt", "ktrace.txt", "rng.txt", "shift.txt",
        "qemu.stderr", "overlay.sha256", "overlay-source.txt", "qemu-img-command.txt", "qemu-img.txt",
        "snapshots.txt", "cmds.gdb", "cmds.gdb.txt", "gdb.log", "decode.txt", "simd-base.txt"}
MAX_KEEP = 64 * 1024
# comparison runs already on disk: the one-CPU normal runs, part 1c's shift-2 pair and its snapshot pair at auto
REF_TESTS = ["N1", "N1b", "N1c", "Rn2", "Pn2", "Snautoq", "Qnautoq"]
REF_HEALTH = ["N1", "N1b", "N1c", "Rn2", "Snautoq"]
REF_COST = ["N1", "N1b", "N1c", "Rn2", "Pn2", "Snautoq", "Qnautoq", "G-Snautoq"]
JUDGE = ["N1", "Rn2", "Pn2", "Snautoq", "Qnautoq", "Sn2q", "Qn2q"]

n = 0


def sec(title):
    global n
    n += 1
    print("\n## %d. %s" % (n, title))


def die(msg):
    print("s01-1d-readout: " + msg)
    sys.exit(1)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def hide(text):
    return text.replace(HOME, "~")


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def first(path, n_lines=1):
    try:
        return read(path).splitlines()[:n_lines]
    except OSError:
        return []


def field(line, key):
    m = re.search(r"(?:^| )%s=(\S+)" % re.escape(key), line)
    return m.group(1) if m else None


def qemu_running():
    found = []
    for pid in os.listdir("/proc"):
        if pid.isdigit():
            try:
                with open("/proc/%s/comm" % pid) as f:
                    if f.read().startswith("qemu-system"):
                        found.append(pid)
            except OSError:
                pass
    return found


def copy_folder(name, dst_root):
    src = os.path.join(RUNS, name)
    if not os.path.isdir(src):
        print("%s: MISSING" % name)
        return
    dst = os.path.join(dst_root, name)
    os.makedirs(dst)
    listing = []
    kept = []
    for root, dirs, files in os.walk(src):
        dirs.sort()
        for fn in sorted(files):
            p = os.path.join(root, fn)
            rel = os.path.relpath(p, src)
            size = os.path.getsize(p)
            listing.append("%s bytes=%d sha256=%s" % (rel, size, sha(p)))
            if root == src and 0 < size <= MAX_KEEP and fn in KEEP:
                with open(os.path.join(dst, fn), "w", encoding="utf-8") as f:
                    f.write(hide(read(p)))
                kept.append(fn)
    with open(os.path.join(dst_root, "listing.txt"), "a", encoding="utf-8") as f:
        f.write("== %s\n" % name)
        for line in listing:
            f.write(line + "\n")
    print("%s: %d files listed, %d copied: %s" % (name, len(listing), len(kept), " ".join(kept)))


def tests(run):
    p = os.path.join(RUNS, run, "serial.log")
    out = {}
    if not os.path.isfile(p):
        return None
    for line in read(p).splitlines():
        line = line.rstrip("\r")
        m = re.match(r"^TEST (M[1-5]) (PASS|FAIL|INCONCLUSIVE) (.*)$", line)
        if m and m.group(1) not in out:
            words = [w for w in m.group(3).split() if not w.startswith(("runner_section_sha256=", "trace_sha256="))]
            out[m.group(1)] = (m.group(2), " ".join(words))
    return out


def main():
    if not os.path.isfile("docs/tasks/S-01.md"):
        die("run me from the repository root")
    for p in (OUT, W):
        if os.path.exists(p):
            die("%s exists: rename it first" % p)
    q = qemu_running()
    if q:
        die("a QEMU process is running (pid %s): wait for it to end" % " ".join(q))

    print("# S-01 part 1d readout, HEAD %s" % subprocess.run(["git", "log", "-1", "--format=%h"],
          capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.strip())
    print("# made by: python3 -I -B %s/s01-1d-readout.py" % P1D)

    sec("the scripts that ran, against the committed copies")
    for a, b in (("bin/s01-rr-1d.sh", os.path.join(P1D, "s01-rr-1d.sh")), ("bin/s01-1b.py", SC + "/s01-1b.py")):
        x, y = sha(os.path.join(SCR, a)), sha(b)
        print("~/s01-scratch/%s %s; %s %s: %s" % (a, x, b, y, "EQUAL" if x == y else "DIFFERENT"))
    b = sha(os.path.join(P1D, "block-1d.sh"))
    print("%s/block-1d.sh %s: %s the run-block.sh log's name" % (P1D, b, "EQUAL to" if b == BLOCK_SHA else
                                                                   "DIFFERENT from"))
    print("%s/s01-verdicts.py %s" % (SC, sha(os.path.join(SC, "s01-verdicts.py"))))

    sec("the image copies after the run (expected values from ~/s01-scratch/setup.txt)")
    setup = read(os.path.join(SCR, "setup.txt"))
    for fn in ("ifs.bin", "disk-qemu.vmdk", "disk-qemu"):
        m = re.search(r"^([0-9a-f]{64})  %s$" % re.escape(fn), setup, re.M)
        now = sha(os.path.join(SCR, "image", fn))
        print("image/%s %s: %s" % (fn, now, "EQUAL to setup.txt" if m and m.group(1) == now else "DIFFERENT"))
    qf = os.path.join(SCR, "image-q", "disk-qemu.qcow2")
    want = read(qf + ".sha256").split()[0]
    now = sha(qf)
    print("image-q/disk-qemu.qcow2 %s: %s" % (now, "EQUAL to disk-qemu.qcow2.sha256" if now == want else "DIFFERENT"))

    sec("records copied to %s (HOME written as ~; no image, .kev, recording, overlay or serial log copied)" % OUT)
    os.makedirs(OUT)
    for name in STEPS:
        copy_folder(name, OUT)
    os.makedirs(os.path.join(OUT, "console"))
    for c in CONSOLES:
        p = os.path.join(SCR, "console-%s.txt" % c)
        with open(os.path.join(OUT, "console", "console-%s.txt" % c), "w", encoding="utf-8") as f:
            f.write(hide(read(p)))
        print("console-%s.txt bytes=%d sha256=%s (before ~)" % (c, os.path.getsize(p), sha(p)))
    with open(os.path.join(OUT, "console", "run-block.log"), "w", encoding="utf-8") as f:
        f.write(hide(read(RB_LOG)))
    print("%s bytes=%d sha256=%s (before ~), copied as console/run-block.log" % (
        RB_LOG, os.path.getsize(RB_LOG), sha(RB_LOG)))
    parent = os.path.dirname(HOME) + os.sep
    bad = []
    for root, _d, files in os.walk(OUT):
        for fn in files:
            t = read(os.path.join(root, fn))
            if parent in t or re.search(r"\b%s" % re.escape(os.path.basename(HOME)), t):
                bad.append(os.path.join(root, fn))
    print("copied files still naming HOME's parent folder or the user name: %d %s" % (len(bad), " ".join(bad)))

    sec("one line per step (summary.txt lines 1-3)")
    for s in ["Sn2q", "Qn2q", "G-Sn2q"]:
        print("%s | %s" % (s, " | ".join(first(os.path.join(RUNS, s, "summary.txt"), 3))))
    for s in ["Sn2q", "Rn2", "Snautoq"]:
        for line in read(os.path.join(RUNS, s, "summary.txt")).splitlines():
            if line.startswith("file replay.bin bytes="):
                print("%s recording: %s" % (s, line[5:]))
    for s in ["compare-Sn2q-Qn2q", "decode-Sn2q"]:
        for line in read(os.path.join(RUNS, s, "summary.txt")).splitlines():
            if line.startswith(("compare=", "sections:", "result=")) or ": IDENTICAL" in line or \
                    ": DIFFERENT" in line:
                print("%s | %s" % (s, hide(line)))

    sec("TEST lines per row (serial.log, CR stripped; the two sha256 fields left out)")
    t_n1 = tests("N1")
    runs = REF_TESTS + ["Sn2q", "Qn2q"]
    for r in runs:
        t = tests(r)
        if t is None or len(t) != 5:
            print("%s: TEST lines missing (%s)" % (r, "no serial.log" if t is None else "%d rows" % len(t)))
            continue
        verdicts = " ".join("%s=%s" % (row, t[row][0]) for row in sorted(t))
        same = all(t[row][0] == t_n1[row][0] for row in t)
        print("%s: %s (row verdicts equal N1's: %s)" % (r, verdicts, "yes" if same else "NO"))
    for r in ["N1", "Rn2", "Sn2q", "Qn2q"]:
        t = tests(r)
        if t and len(t) == 5:
            for row in sorted(t):
                print("  %s %s %s %s" % (r, row, t[row][0], t[row][1]))

    sec("health: H0-H3 against the frozen and the selection limits (health-*/summary.txt)")
    for r in REF_HEALTH + ["Sn2q"]:
        p = os.path.join(RUNS, "health-" + r, "summary.txt")
        for line in read(p).splitlines():
            if re.match(r"^(H[0-3]\[|health_)", line):
                print("%s %s" % (r, line))

    sec("cost: wall time and RSS (summary.txt line 1); ratios against the one-CPU normal runs")
    walls = {}
    for r in REF_COST + ["Sn2q", "Qn2q", "G-Sn2q"]:
        walls[r] = int(field(first(os.path.join(RUNS, r, "summary.txt"))[0], "wall_ms"))
    n1 = walls["N1"]
    lo, hi = min(walls[x] for x in ("N1", "N1b", "N1c")), max(walls[x] for x in ("N1", "N1b", "N1c"))
    print("one-CPU normal runs: N1 %d ms, N1b %d ms, N1c %d ms (range %d-%d)" % (
        walls["N1"], walls["N1b"], walls["N1c"], lo, hi))
    for r, w in walls.items():
        line = first(os.path.join(RUNS, r, "summary.txt"))[0]
        print("%-9s wall_ms=%7d  /N1=%.2f  /range=%.2f-%.2f  max_rss_kb=%s" % (
            r, w, w / n1, w / hi, w / lo, field(line, "max_rss_kb")))

    sec("the reverse step (G-Sn2q, with part 1c's G-Snautoq), and R213's G pass rule applied to the summary line")
    on_tick = None
    for line in read(os.path.join(RUNS, "decode-Sn2q", "summary.txt")).splitlines():
        if line.startswith("result="):
            on_tick = field(line, "on_tick_vaddr")
    print("decode-Sn2q on_tick_vaddr=%s" % on_tick)
    for g in ("G-Sn2q", "G-Snautoq"):
        for line in read(os.path.join(RUNS, g, "summary.txt")).splitlines():
            if line.startswith(("reverse_step=", "step=", "== ")) or "instruction count =" in line or \
                    "Remote" in line:
                print("%s: %s" % (g, hide(line)))
            m = re.match(r"^reverse_step=(\S+) hit1 rip=(\S+) icount=(\d+); hit2 icount=(\d+); "
                         r"after reverse-continue rip=(\S+) icount=(\d+); on_tick=(\S+)$", line)
            if m:
                h1_rip, h1, h2, a_rip, a_ic, ot = m.group(2), int(m.group(3)), int(m.group(4)), m.group(5), \
                    int(m.group(6)), m.group(7)
                print("%s: hit2 - hit1 = %d instructions" % (g, h2 - h1))
                if g == "G-Sn2q":
                    c1 = int(a_rip, 16) == int(ot, 16) and on_tick is not None and int(ot, 16) == int(on_tick, 16)
                    c2 = a_ic == h1
                    print("R213 rule, G-Sn2q: rip after reverse-continue = on_tick (and = decode's on_tick_vaddr): "
                          "%s; icount after = hit 1's: %s; script's own word: %s -> %s" % (
                              "yes" if c1 else "NO", "yes" if c2 else "NO", m.group(1),
                              "PASS" if c1 and c2 and m.group(1) == "PASS" else "FAIL"))

    sec("the R212 driver over an unchanged git archive of checker-v7 (%s)" % LABEL)
    arch = os.path.join(W, "checker-v7")
    os.makedirs(arch)
    ga = subprocess.Popen(["git", "archive", "checker-v7"], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
    tx = subprocess.run(["tar", "-x", "-C", arch], stdin=ga.stdout)
    ga.stdout.close()
    print("git archive checker-v7 | tar -x -C %s -> exit %d %d" % (arch, ga.wait(), tx.returncode))
    for fn in ("checker/check.py", "checker/evidence_in.py", "checker/rules.py", "checker/report.py",
               "host/evidence.py", "checker/thresholds.json"):
        print("%s  %s" % (sha(os.path.join(arch, fn)), fn))
    drv = [sys.executable, "-I", "-B", os.path.join(SC, "s01-verdicts.py")]
    rp = subprocess.run(drv + ["reproduce", arch, "docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z",
                               "docs/evidence/T-04d/verdicts/matrix-logblock-20261119T175705Z"],
                        capture_output=True, text=True, stdin=subprocess.DEVNULL)
    print("$ s01-verdicts.py reproduce <archive> docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z "
          "docs/evidence/T-04d/verdicts/matrix-logblock-20261119T175705Z")
    print(hide(rp.stdout + rp.stderr).rstrip())
    print("(exit %d)" % rp.returncode)
    if rp.returncode != 0:
        die("the driver did not reproduce the committed matrix: no scratch run is judged (R212)")
    cells = {}
    for r in JUDGE:
        jp = subprocess.run(drv + ["judge", arch, os.path.join(RUNS, r)], capture_output=True, text=True,
                            stdin=subprocess.DEVNULL)
        print("$ s01-verdicts.py judge <archive> ~/s01-scratch/runs/%s" % r)
        print(hide(jp.stdout + jp.stderr).rstrip())
        print("(exit %d)" % jp.returncode)
        rows = re.findall(r"^\| \S+ \| (M[1-5]) \| (.*) \|$", jp.stdout, re.M)
        if jp.returncode == 0 and len(rows) == 5:
            cells[r] = {row: rest for row, rest in rows}
    print("\n# the 25 cells of each judged run against N1's and against Rn2's (%s)" % LABEL)

    def same(a, b):
        return sum(1 for row in cells[a] for x, y in zip(cells[a][row].split(" | "), cells[b][row].split(" | "))
                   if x == y)
    for r in JUDGE:
        if r not in cells:
            print("%s: not judged (see its output above)" % r)
            continue
        print("%s: %d of 25 cells equal N1's%s" % (r, same(r, "N1") if "N1" in cells else -1,
                                                   "; %d of 25 equal Rn2's" % same(r, "Rn2") if "Rn2" in cells
                                                   else ""))
    print("bytecode written into the archive: %d" % sum(1 for _r, d, _f in os.walk(arch) if "__pycache__" in d))
    print("\n# end of readout")
    return 0


if __name__ == "__main__":
    sys.exit(main())
