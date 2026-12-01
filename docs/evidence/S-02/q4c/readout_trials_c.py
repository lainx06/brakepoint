#!/usr/bin/env python3
"""throwaway, not product code (S-02 E5, stop Q4c): tries of docs/evidence/S-02/scratch/e5c_gate.py on synthetic run
folders; every line it prints is a try, never a record.

Each synthetic run is made from T-04d's committed matrix-reference log at HEAD as q4b/readout_trials_b.py makes its
(q4a/readout_trials.py's helpers od, fake, section_range, plant_late and git_blob, imported by path, unchanged): each
`dump` line becomes an od dump of a small synthetic file, KTRACE-ROWS becomes `none` and the ktrace lines go. No hog.
run.txt carries the configuration's QEMU line (e5o: `-smp 1`, no -icount; e5r: `-smp 1` and
`-icount shift=2\\,rr=record\\,rrfile=...`, written with printf %q's backslashes as e5-run-q4c.sh writes them). One
change per case. The readout decides no verdict, so no mutants are made (R317 item 4); each case names the lines the
change must give.
Usage (repository root): python3 -I -B <this file> <new folder> [--gate <a copy of e5c_gate.py>] [--only <case>]
Prints one line per case and trials=PASS (N cases) or trials=FAIL last; exit 0 only for PASS.
"""

import importlib.util
import os
import re
import subprocess
import sys

GATE = ["docs/evidence/S-02/scratch/e5c_gate.py"]
T4 = "docs/evidence/S-02/q4a/readout_trials.py"
BASE = "docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z"
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
BINS = ["lab_test", "reference", "runner", "simd"]
QLINE = {"e5o": "qemu: timeout --kill-after=10 1200 /usr/bin/qemu-system-x86_64 -smp 1 -m 1G -accel tcg -cpu max "
                "-drive file=~/r/%s/image/output/disk-qemu.vmdk\\,format=vmdk\\,if=ide\\,id=drv0\\,snapshot=on "
                "-kernel ~/r/%s/image/output/ifs.bin -nic none",
         "e5r": "qemu: /usr/bin/qemu-system-x86_64 -smp 1 -m 1G -accel tcg -cpu max -icount "
                "shift=2\\,rr=record\\,rrfile=~/r/%s/replay.bin -drive file=~/r/%s/image/output/disk-qemu.vmdk"
                "\\,format=vmdk\\,if=none\\,snapshot=on\\,id=img-direct -nic none"}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


t4 = load(T4, "readout_trials_q4a")
sha = t4.sha


class Run:
    def __init__(self, img, i):
        self.img, self.i, self.name = img, i, "%s-20261202T10%02d00Z" % (img, i)
        self.late = []          # (row, cycle, lateness ns)
        self.edits = []         # functions lines -> lines
        self.qline = QLINE[img] % (self.name, self.name)
        self.extra_dump = None


def bin_bytes(n):
    return t4.fake("e5c/%s" % n, 48 + 16 * (BINS + ["e5_hog"]).index(n))


def make_serial(r):
    lines = t4.git_blob(BASE + "/serial.log").decode("latin-1").split("\n")
    out = []
    for l in lines:
        s = l.rstrip("\r")
        cr = "\r" if l.endswith("\r") else ""
        m = re.match(r"^dump /data/crashlab/bin/(\S+): \d+ B, sha256 [0-9a-f]{64}, matches manifest: yes$", s)
        if m:
            for name in [m.group(1)] + ([r.extra_dump] if r.extra_dump and m.group(1) == "simd" else []):
                data = bin_bytes(name)
                out.append("=== CRASHLAB DUMP BEGIN %s %d%s" % (name, len(data), cr))
                out += [x + cr for x in t4.od(data)]
                out.append("=== CRASHLAB DUMP END %s%s" % (name, cr))
            continue
        if s.startswith("ktrace M5: ") or s.startswith("KTRACE row="):
            continue
        if s.startswith("KTRACE-ROWS "):
            out.append("KTRACE-ROWS none" + cr)
            continue
        out.append(l)
    for row, k, want in r.late:
        t4.plant_late(out, row, k, want)
    for e in r.edits:
        out = e(out)
    return "\n".join(out).encode("latin-1")


def build_record(edit=None):
    man = t4.git_blob(BASE + "/deploy-manifest.txt")
    lines = ["build-q4c: S-02 stop Q4c owner build (no QEMU); started 2026-12-02T10:00:00Z (TRIAL)",
             "commit=" + "0" * 40,
             "file clone_manifest clone/build/deploy-manifest.txt sha256=%s bytes=%d" % (sha(man), len(man)),
             "trial=SAME"]
    for role in ("ifs", "vmdk", "disk"):
        b = ("e5c %s" % role).encode()
        lines.append("file e5c_%s image-e5c/output/%s sha256=%s bytes=%d" % (role, role, sha(b), len(b)))
    for n in BINS:
        b = bin_bytes(n)
        lines.append("file e5c_staged_bin_%s image-e5c/stage/bin/%s sha256=%s bytes=%d" % (n, n, sha(b), len(b)))
    lines += ["e5c_ktrace_rows=none", "build_q4c=OK"]
    text = "\n".join(lines) + "\n"
    if edit:
        text = edit(text)
    return text.encode(), man


def run_txt(r, serial, record):
    lines = ["e5-run-q4c: S-02 E5 run record", "run=" + r.name, "image=" + r.img,
             "build_record_sha256=" + sha(record),
             "qemu=/usr/bin/qemu-system-x86_64 sha256=%s version=QEMU emulator version 8.2.2 (TRIAL)" % ("8" * 64),
             "accel=tcg", "host_os=Linux (TRIAL) x86_64"]
    for role in ("ifs", "vmdk", "disk"):
        b = ("e5c %s" % role).encode()
        lines.append("file e5c_%s runs/%s/image/output/%s sha256=%s bytes=%d" % (role, r.name, role, sha(b), len(b)))
    lines.append("qemu_line=" + r.qline)
    lines += ["qemu_rc=0", "stop_how=guest", "serial_sha256=" + sha(serial), "serial_bytes=%d" % len(serial),
              "done_lines=1"]
    if r.img == "e5r":
        lines += ["replay_bin_sha256=" + "7" * 64, "replay_bin_bytes=242044503"]
    return ("\n".join(lines) + "\n").encode()


def standard():
    return [Run("e5o", 1), Run("e5r", 2), Run("e5o", 3), Run("e5r", 4)]


def setup(root, case, runs, record_edit=None):
    d = os.path.join(root, case)
    os.makedirs(os.path.join(d, "records"))
    record, man = build_record(record_edit)
    with open(os.path.join(d, "records", "build-q4c.txt"), "xb") as f:
        f.write(record)
    with open(os.path.join(d, "records", "clone-deploy-manifest.txt"), "xb") as f:
        f.write(man)
    folders = []
    for r in runs:
        rd = os.path.join(d, "runs", r.name)
        os.makedirs(rd)
        serial = make_serial(r)
        with open(os.path.join(rd, "serial.log"), "xb") as f:
            f.write(serial)
        with open(os.path.join(rd, "run.txt"), "xb") as f:
            f.write(run_txt(r, serial, record))
        folders.append(rd)
    return d, folders


def gate(d, folders):
    argv = [sys.executable, "-I", "-B", GATE[0], "--rev", "HEAD", "--work", os.path.join(d, "work"), "--build",
            os.path.join(d, "records", "build-q4c.txt"), "--trial"]
    for f in folders:
        argv += ["--run", f]
    p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, env=ENV, timeout=900)
    text = p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace")
    with open(os.path.join(d, "gate.txt"), "x") as f:
        f.write(text)
    return p.returncode, text.split("\n")


def has(lines, pat):
    return [l for l in lines if re.search(pat, l)]


def cases():
    def runs_with(*changes):
        rs = standard()
        for ch in changes:
            rs = ch(rs)
        return rs

    def setattr_(i, attr, value):
        def f(rs):
            setattr(rs[i], attr, value)
            return rs
        return f

    def edit(i, fn):
        def f(rs):
            rs[i].edits.append(fn)
            return rs
        return f

    def stall_in(row):
        def fn(lines):
            a, b = t4.section_range(lines, "simd." + row)
            return lines[:a + 5] + ["STALL 4 12.345\r"] + lines[a + 5:]
        return fn

    def drop_end(row):
        return lambda lines: [l for l in lines if not l.rstrip("\r").startswith("=== CRASHLAB END simd.%s " % row)]

    def add_krow(lines):
        i = [j for j, l in enumerate(lines) if l.rstrip("\r") == "KTRACE-ROWS none"][0]
        return lines[:i + 1] + ["KTRACE row=M1 state=ok kev_bytes=1 kev_sha256=%s\r" % ("0" * 64)] + lines[i + 1:]

    clean = [r"^e5c\.e5o: one-CPU normal, tracing off: runs 2 .*complete 2, readable rows 10; .*rows withheld 0; "
             r"simd STALL lines 0", r"^e5c\.e5r: one-CPU shift-2 recording, tracing off: runs 2 .*complete 2, "
             r"readable rows 10; .*rows withheld 0; simd STALL lines 0", r"^E5: not given here"]
    return [
        ("C1", runs_with(), None, clean + [r"e5r-\S+: data: replay\.bin replay_bin_bytes=242044503 replay_bin_sha256=",
                                           r"e5o-20261202T100100Z\.inputs=PASS .*\(4 dumps: lab_test reference runner "
                                           r"simd\)"]),
        ("C2", runs_with(setattr_(0, "late", [("M2", 100, 8_000_000)])), None,
         [r"e5o-20261202T100100Z\.M2: .*cycles over 5 ms 1 \(100\).*WITHHELD",
          r"^e5c\.e5o: .*rows with a cycle over 5 ms 1; rows withheld 1 \(e5o-20261202T100100Z M2\)"]),
        ("C3", runs_with(setattr_(1, "qline", QLINE["e5o"] % ("x", "x"))), None,
         [r"e5r-20261202T100200Z\.inputs=INCONCLUSIVE .*not e5r's configuration: -icount values \[\]",
          r"^e5c\.e5r: .*complete 1, readable rows 5"]),
        ("C4", runs_with(setattr_(2, "qline", (QLINE["e5o"] % ("x", "x")).replace("-smp 1", "-smp 2"))), None,
         [r"e5o-20261202T100300Z\.inputs=INCONCLUSIVE .*not e5o's configuration: -smp values \['2'\]"]),
        ("C5", runs_with(setattr_(0, "qline", (QLINE["e5o"] % ("x", "x")) + " -icount shift=auto")), None,
         [r"e5o-20261202T100100Z\.inputs=INCONCLUSIVE .*an -icount in a one-CPU normal run"]),
        ("C6", runs_with(), lambda t: t.replace("e5c_ktrace_rows=none", "e5c_ktrace_rows=M5"),
         [r"e5o-\S+\.inputs=INCONCLUSIVE .*e5c_ktrace_rows is not one line saying none",
          r"^e5c\.e5o: .*complete 0, readable rows 0"]),
        ("C7", runs_with(setattr_(3, "extra_dump", "e5_hog")), None,
         [r"e5r-20261202T100400Z\.inputs=INCONCLUSIVE .*not the record's four staged files"]),
        ("C8", runs_with(edit(1, drop_end("M3"))), None,
         [r"e5r-20261202T100200Z\.complete=INCONCLUSIVE .*simd\.M3 did not end"]),
        ("C9", runs_with(edit(3, stall_in("M4"))), None,
         [r"e5r-20261202T100400Z\.complete=PASS .*simd STALL lines 1",
          r"^e5c\.e5r: .*simd STALL lines 1 "]),
        ("C10", runs_with(edit(0, add_krow)), None,
         [r"e5o-20261202T100100Z\.complete=INCONCLUSIVE .*1 KTRACE row line\(s\)"]),
        ("C11", runs_with(), lambda t: t.replace("build_q4c=OK", "build_q4b=OK"),
         [r"e5o-\S+\.inputs=INCONCLUSIVE .*does not end with build_q4c=OK"]),
    ]


def main(argv):
    root = argv[0]
    only = None
    if "--gate" in argv:
        GATE[0] = argv[argv.index("--gate") + 1]
    if "--only" in argv:
        only = argv[argv.index("--only") + 1]
    print("trials: gate %s sha256=%s; %s sha256=%s (TRIAL: not a record)" % (
        GATE[0], sha(open(GATE[0], "rb").read()), T4, sha(open(T4, "rb").read())))
    os.makedirs(root)
    ok = []
    for name, runs, redit, pats in cases():
        if only and name != only:
            continue
        d, folders = setup(root, name, runs, redit)
        rc, lines = gate(d, folders)
        miss = [p for p in pats if not has(lines, p)]
        good = rc == 0 and not miss
        ok.append(good)
        print("trial %s=%s rc=%d%s" % (name, "PASS" if good else "FAIL", rc, "" if good else "; missing: %s" % miss))
        for l in has(lines, r"^e5c\.e5[or]: |\.inputs=INCONCLUSIVE|\.complete=INCONCLUSIVE"):
            print("  %s" % l[:220])
    v = "PASS" if ok and all(ok) else "FAIL"
    print("trials=%s (%d cases) (TRIAL: not a record)" % (v, len(ok)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
