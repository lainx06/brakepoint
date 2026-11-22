#!/usr/bin/env python3
"""THROWAWAY, NOT PRODUCT CODE. S-01 part 1c readout (R216, after the owner's F3 + F4).

Run from the repository root, in the sandbox, after every QEMU run has ended:
    python3 -I -B docs/evidence/S-01/scratch-copies/s01-1c-readout.py > docs/evidence/S-01/readout-1c.txt

It reads ~/s01-scratch (never writes there), and writes only:
  - docs/evidence/S-01/part1c/      the small records of every F3/F4 step (HOME written as ~), a listing.txt with the
                                    size and SHA-256 of every file in each scratch folder, the console files, and
                                    chain-1b-summary.txt (the part-1b chain summary the stopped chain never wrote);
  - build/s01/1c/readout/           an unchanged `git archive checker-v7` for the R212 driver.
Both must not exist before. It prints the readout tables on stdout. Every verdict from the driver is labelled
"checker-v7 rules, run gate not run" and is never evidence of any verdict (R212).
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys

HOME = os.path.expanduser("~")
SCR = os.path.join(HOME, "s01-scratch")
RUNS = os.path.join(SCR, "runs")
OUT = "docs/evidence/S-01/part1c"
W = "build/s01/1c/readout"
SC = "docs/evidence/S-01/scratch-copies"
LABEL = "checker-v7 rules, run gate not run"

F3 = ["Snautoq", "health-Snautoq", "Qnautoq", "compare-Snautoq-Qnautoq", "decode-Snautoq", "G-Snautoq"]
F4_REC = ["Rn0", "Rn1", "Rn2", "Rn2b", "Rn2c"]
F4 = []
for r in F4_REC:
    p = "P" + r[1:]
    F4 += [r, p, "compare-%s-%s" % (r, p), "health-" + r]
F4 += ["select-1c", "sweep"]
CONSOLES = ["qsetup", "Snautoq", "health-Snautoq", "Qnautoq", "compare-Snautoq-Qnautoq", "decode-Snautoq",
            "G-Snautoq", "sweep"]
KEEP = {"command.txt", "env.txt", "summary.txt", "time.txt", "dumps.txt", "ktrace.txt", "rng.txt", "shift.txt",
        "qemu.stderr", "overlay.sha256", "overlay-source.txt", "qemu-img-command.txt", "qemu-img.txt",
        "snapshots.txt", "cmds.gdb", "cmds.gdb.txt", "gdb.log", "decode.txt", "simd-base.txt"}
MAX_KEEP = 64 * 1024

n = 0


def sec(title):
    global n
    n += 1
    print("\n## %d. %s" % (n, title))


def die(msg):
    print("s01-1c-readout: " + msg)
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


def verdict_lines(step):
    """A step's summary lines for a one-line table: compare and health give their verdict lines, others lines 1-3."""
    lines = first(os.path.join(RUNS, step, "summary.txt"), 400)
    if step.startswith("compare-"):
        return [l for l in lines if l.startswith("compare=")]
    if step.startswith("health-"):
        return [l for l in lines if l.startswith("health_")]
    return lines[:3]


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
    src = os.path.join(RUNS, name) if name != "image-q" else os.path.join(SCR, "image-q")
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
            keep = (root == src and size > 0 and size <= MAX_KEEP and
                    (fn in KEEP or (name == "sweep" and fn.endswith(".txt")) or
                     (name == "image-q" and fn in ("setup.txt", "disk-qemu.qcow2.sha256"))))
            if keep:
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

    print("# S-01 part 1c readout, HEAD %s" % subprocess.run(["git", "log", "-1", "--format=%h"],
          capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.strip())
    print("# made by: python3 -I -B %s/s01-1c-readout.py" % SC)

    sec("the scripts the owner ran, against the committed copies")
    for a, b in (("bin/s01-rr-1c.sh", "s01-rr-1c.sh"), ("bin/s01-1b.py", "s01-1b.py")):
        x, y = sha(os.path.join(SCR, a)), sha(os.path.join(SC, b))
        print("~/s01-scratch/%s %s; %s/%s %s: %s" % (a, x, SC, b, y, "EQUAL" if x == y else "DIFFERENT"))
    print("%s/s01-verdicts.py %s" % (SC, sha(os.path.join(SC, "s01-verdicts.py"))))

    sec("the image copies after every run (expected values from ~/s01-scratch/setup.txt)")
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
    for name in ["image-q"] + F3 + F4:
        copy_folder(name, OUT)
    os.makedirs(os.path.join(OUT, "console"))
    for c in CONSOLES:
        p = os.path.join(SCR, "console-%s.txt" % c)
        with open(os.path.join(OUT, "console", "console-%s.txt" % c), "w", encoding="utf-8") as f:
            f.write(hide(read(p)))
        print("console-%s.txt bytes=%d sha256=%s (before ~)" % (c, os.path.getsize(p), sha(p)))
    # R220 (2026-11-22): the folder that holds HOME is built from HOME at run time, so this file never spells it
    # (A5 item 4 counted the spelled string as an absolute path). Same search as before; only the message changed.
    homes = os.sep + os.path.basename(os.path.dirname(HOME)) + os.sep
    bad = []
    for root, _d, files in os.walk(OUT):
        for fn in files:
            t = read(os.path.join(root, fn))
            if homes in t or re.search(r"\b%s" % re.escape(os.path.basename(HOME)), t):  # "plain" is no hit
                bad.append(os.path.join(root, fn))
    print("copied files still naming HOME's parent folder or the user name: %d %s" % (len(bad), " ".join(bad)))

    sec("one line per step (summary.txt lines 1-3)")
    steps = ["Snautoq", "Qnautoq", "G-Snautoq"] + [s for s in F4 if s[:2] in ("Rn", "Pn")]
    for s in steps:
        lines = first(os.path.join(RUNS, s, "summary.txt"), 3)
        print("%s | %s" % (s, " | ".join(lines)))
    for s in steps:
        p = os.path.join(RUNS, s, "summary.txt")
        for line in read(p).splitlines():
            if line.startswith("file replay.bin bytes="):
                print("%s recording: %s" % (s, line[5:]))

    sec("TEST lines per row (serial.log, CR stripped; the two sha256 fields left out)")
    ref_runs = ["N", "N1", "N1b", "N1c", "R1", "P1", "R2", "P2"]
    runs = ref_runs + ["Snautoq", "Qnautoq"] + [s for s in F4 if s[:2] in ("Rn", "Pn")]
    t_n1 = tests("N1")
    for r in runs:
        t = tests(r)
        if t is None or len(t) != 5:
            print("%s: TEST lines missing (%s)" % (r, "no serial.log" if t is None else "%d rows" % len(t)))
            continue
        verdicts = " ".join("%s=%s" % (row, t[row][0]) for row in sorted(t))
        same = all(t[row][0] == t_n1[row][0] for row in t)
        print("%s: %s (row verdicts equal N1's: %s)" % (r, verdicts, "yes" if same else "NO"))
    for r in runs:
        t = tests(r)
        if t and len(t) == 5:
            for row in sorted(t):
                print("  %s %s %s %s" % (r, row, t[row][0], t[row][1]))

    sec("health: H0-H3 against the frozen and the selection limits (health-*/summary.txt)")
    for r in ["N1", "N1b", "N1c", "Snautoq"] + F4_REC:
        p = os.path.join(RUNS, "health-" + r, "summary.txt")
        for line in read(p).splitlines():
            if re.match(r"^(H[0-3]\[|health_)", line):
                print("%s %s" % (r, line))

    sec("cost: wall time and RSS (summary.txt line 1); ratios against the one-CPU normal runs")
    walls = {}
    for r in ["N", "N1", "N1b", "N1c", "R1", "P1", "R2", "P2", "Snautoq", "Qnautoq", "G-Snautoq"] + \
            [s for s in F4 if s[:2] in ("Rn", "Pn")]:
        line = first(os.path.join(RUNS, r, "summary.txt"))[0]
        walls[r] = int(field(line, "wall_ms"))
    n1 = walls["N1"]
    lo, hi = min(walls[x] for x in ("N1", "N1b", "N1c")), max(walls[x] for x in ("N1", "N1b", "N1c"))
    print("one-CPU normal runs: N1 %d ms, N1b %d ms, N1c %d ms (range %d-%d)" % (
        walls["N1"], walls["N1b"], walls["N1c"], lo, hi))
    for r, w in walls.items():
        line = first(os.path.join(RUNS, r, "summary.txt"))[0]
        print("%-9s wall_ms=%7d  /N1=%.2f  /range=%.2f-%.2f  max_rss_kb=%s" % (
            r, w, w / n1, w / hi, w / lo, field(line, "max_rss_kb")))

    sec("the reverse step (G-Snautoq) and part 1's G, from their summaries")
    for g, base in (("G-Snautoq", RUNS), ("G", RUNS)):
        for line in read(os.path.join(base, g, "summary.txt")).splitlines():
            if line.startswith(("reverse_step=", "step=", "== ")) or "instruction count =" in line or \
                    "Remote" in line:
                print("%s: %s" % (g, hide(line)))
                m = re.search(r"hit1 rip=\S+ icount=(\d+); hit2 icount=(\d+)", line)
                if m:
                    print("%s: hit2 - hit1 = %d instructions" % (g, int(m.group(2)) - int(m.group(1))))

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
    judge_runs = ["N", "N1", "N1b", "N1c", "R1", "P1", "R2", "P2", "Rs1", "Snautoq", "Qnautoq"] + \
                 [s for s in F4 if s[:2] in ("Rn", "Pn")]
    cells = {}
    for r in judge_runs:
        jp = subprocess.run(drv + ["judge", arch, os.path.join(RUNS, r)], capture_output=True, text=True,
                            stdin=subprocess.DEVNULL)
        print("$ s01-verdicts.py judge <archive> ~/s01-scratch/runs/%s" % r)
        print(hide(jp.stdout + jp.stderr).rstrip())
        print("(exit %d)" % jp.returncode)
        rows = re.findall(r"^\| \S+ \| (M[1-5]) \| (.*) \|$", jp.stdout, re.M)
        if jp.returncode == 0 and len(rows) == 5:
            cells[r] = {row: rest for row, rest in rows}
    print("\n# the 25 cells of each judged run against N1's (%s)" % LABEL)
    for r in judge_runs:
        if r not in cells:
            print("%s: not judged (see its output above)" % r)
            continue
        same = sum(1 for row in cells[r] for a, b in zip(cells[r][row].split(" | "), cells["N1"][row].split(" | "))
                   if a == b)
        print("%s: %d of 25 cells equal N1's" % (r, same))
    for a, b in (("Snautoq", "R1"), ("Snautoq", "R2")):
        if a in cells and b in cells:
            same = sum(1 for row in cells[a] for x, y in zip(cells[a][row].split(" | "), cells[b][row].split(" | "))
                       if x == y)
            print("%s: %d of 25 cells equal %s's (both shift=auto recordings)" % (a, same, b))
    print("bytecode written into the archive: %d" % sum(1 for _r, d, _f in os.walk(arch) if "__pycache__" in d))

    sec("the two-CPU line (R214): not attempted")
    pb = read("docs/evidence/S-01/prerun-part1b.md")
    m = re.search(r"^\*\*`-smp 2` under record/replay:.*?(?=^The chain writes)", pb, re.M | re.S)
    print("quoted from docs/evidence/S-01/prerun-part1b.md section 1 (committed):")
    print(m.group(0).rstrip() if m else "QUOTE NOT FOUND")
    print("runs/smp2 exists: %s (the part-1b chain was stopped before it; s01-rr-1c.sh has no smp2 step: %d "
          "matching code lines)" % (os.path.exists(os.path.join(RUNS, "smp2")),
                                    sum(1 for l in read(os.path.join(SC, "s01-rr-1c.sh")).splitlines()
                                        if "smp 2" in l and not l.lstrip().startswith("#"))))

    sec("the part-1b chain summary, written by the builder (%s/chain-1b-summary.txt)" % OUT)
    out = ["# S-01 part-1b chain (s01-rr-1b.sh chain), summary written by the builder from the step summaries.",
           "# The chain was stopped by the owner in Ps1 and never wrote runs/chain/summary.txt. Rs2p and the B4 steps",
           "# ran later as separate owner lines (part1b-finish.md F1+F2). Every icount line here carried sleep=off:",
           "# every step is confounded (R216) and none is evidence about fixed shift or the snapshot."]
    for s in ["Rs0", "Ps0", "compare-Rs0-Ps0", "health-Rs0", "Rs1", "Ps1"]:
        lines = verdict_lines(s)
        out.append("%s | %s" % (s, " | ".join(lines) if lines else
                                "no summary.txt: interrupted by the owner (Ctrl-C), folder left as is"))
    out += ["Rs2, Ps2, compare-Rs2-Ps2, health-Rs2 | not run (ruling 2 / stopped chain)",
            "select | not run (stopped chain)",
            "B3 (two more recordings at the candidate) | not run (stopped chain)",
            "smp2 | not written (stopped chain); the committed text is in prerun-part1b.md section 1",
            "--- later, as separate owner lines (part1b-finish.md, rulings 2 and 3)"]
    for s in ["Rs2p", "Ssauto", "health-Ssauto", "Qsauto", "compare-Ssauto-Qsauto", "G-Ssauto"]:
        lines = verdict_lines(s)
        out.append("%s | %s" % (s, " | ".join(lines) if lines else "no summary.txt (G: 'run decode Ssauto first')"))
    out.append("decode-Ssauto | refused: 'Ssauto has no ktrace/M5.kev' (console-decode-Ssauto.txt), no folder")
    with open(os.path.join(OUT, "chain-1b-summary.txt"), "w", encoding="utf-8") as f:
        f.write(hide("\n".join(out)) + "\n")
    print(hide("\n".join(out)))
    print("\n# end of readout")
    return 0


if __name__ == "__main__":
    sys.exit(main())
