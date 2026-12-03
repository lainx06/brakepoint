"""reader_try.py (T-07b M2, NEXT 79 step 2: "Every reader is tried on its committed inputs"): M2's new readers, each
run on the committed files it will read (or the closest committed ones) and compared with a plain Python reading.
  - rf_read_f8 (target/include/run_faults.h), through tests/host/run_faults_host.c's `f8 FILE`: every committed
    scenario (git ls-files '*.scn'); Python: a line that starts "f8_at_tick=" declares F8 at its value.
  - ham_conf_parse (target/include/ham_conf.h), through tests/host/ham_conf_host.c: target/image/ham.conf (accepted)
    and E3's docs/evidence/T-07b/e3/e3-ham.conf (another file's form: refused, its reason printed).
  - ham_pid (target/runner/ham_setup.c, cut by its definition and compiled on the host with HAM_INFO pointed at a
    file): each committed "Ham Pid" line of E3's records (the excerpts' "<n> | " prefix taken off); Python:
    re.fullmatch(r"Ham Pid +: ([0-9]+)", line), E3's readout.py's reading.
  - launch_pid_of (target/runner/runner.c, cut the same way): no committed HAMLAUNCH record exists before M3's
    launcher, so the closest committed lines, E3's E3LAUNCH lines, are given as they are (refused: the prefix is not
    HAMLAUNCH) and with their first word renamed HAMLAUNCH (a made input; Python: the value of the whole key " pid=").
Seeds: each cut C reader is changed once (ham_pid skips one byte too many; launch_pid_of starts one byte late;
rf_read_f8's key misspelled), and a made scenario that declares F8 (fixture f2.scn with two lines added) is
tried with the real inputs; the try must then report a difference
for each seed. Run from the repository root: python3 -I docs/evidence/T-07b/m2/reader_try.py
Builds under a new temporary folder; writes nothing in the repository; prints one line per input and a summary."""
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.getcwd()
if not os.path.isfile(os.path.join(ROOT, "docs", "tasks", "T-07b.md")):
    sys.exit("reader_try: run me from the repository root")
INC = os.path.join(ROOT, "target", "include")
GCC = ["gcc", "-std=gnu11", "-O2", "-Wall", "-Wextra", "-Werror"]
EXCERPTS = ("docs/evidence/T-07b/e3/run/excerpt.txt", "docs/evidence/T-07b/e3a/run2/excerpt.txt",
            "docs/evidence/T-07b/e3a/run2/rowdata.txt")


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8", errors="surrogateescape") as f:
        return f.read()


def build(tmp, name, c_text, inc):
    c = os.path.join(tmp, name + ".c")
    exe = os.path.join(tmp, name)
    with open(c, "w", encoding="utf-8") as f:
        f.write(c_text)
    r = subprocess.run(GCC + ["-I", inc, "-o", exe, c], capture_output=True, timeout=120)
    if r.returncode != 0:
        sys.exit("reader_try: %s did not build: %s" % (name, r.stderr.decode(errors="replace")[-500:]))
    return exe


def cut(src, head):
    a = src.index(head)
    return src[a:src.index("\n}\n", a) + 3]


def py_f8(text):
    vals = [l[len("f8_at_tick="):] for l in text.split("\n") if l.startswith("f8_at_tick=")]
    return "declared=1 at=%s" % vals[0] if len(vals) == 1 else "declared=0 at=0"


def c_f8(exe, path):
    out = subprocess.run([exe, "f8", path], capture_output=True, timeout=30).stdout.decode().strip()
    m = re.fullmatch(r"F8 declared=([01]) contract=[0-9]+ at=([0-9]+)", out)
    return "declared=%s at=%s" % m.groups() if m else out


def ham_lines():
    lines = []
    for rel in EXCERPTS:
        for l in read(rel).split("\n"):
            m = re.fullmatch(r" *[0-9]+ \| (Ham Pid.*?)\r?", l)
            if m:
                lines.append((rel, m.group(1)))
    return lines


def launch_lines():
    lines = []
    for rel in EXCERPTS:
        for l in read(rel).split("\n"):
            m = re.fullmatch(r" *[0-9]+ \| (E3LAUNCH .*?)\r?", l)
            if m:
                lines.append((rel, m.group(1)))
    return lines


def py_hp(line):
    m = re.fullmatch(r"Ham Pid +: ([0-9]+)", line)
    return m.group(1) if m else "-1"


def py_lp(line):
    if not line.startswith("HAMLAUNCH "):
        return "-1"
    m = re.search(r" pid=([0-9]{1,9})(?: |$)", line)
    return m.group(1) if m else "-1"


HARNESS = r"""#define _GNU_SOURCE
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include "run_faults.h"
static const char *g_info;
#define HAM_INFO g_info
%s
%s
int main(int argc, char **argv)
{
    if (argc == 3 && strcmp(argv[1], "hp") == 0) {
        g_info = argv[2];
        printf("%%d\n", (int)ham_pid());
        return 0;
    }
    if (argc == 4 && strcmp(argv[1], "lp") == 0) {
        printf("%%d\n", (int)launch_pid_of(argv[2], (pid_t)atoi(argv[3])));
        return 0;
    }
    return 2;
}
"""


def try_all(tmp, ham_setup_src, runner_src, rf_header, extra_scn):
    """Every comparison; returns (lines, number that differ)."""
    inc = os.path.join(tmp, "inc")
    os.makedirs(inc, exist_ok=True)
    for h in os.listdir(INC):
        if h.endswith(".h"):
            with open(os.path.join(INC, h), encoding="utf-8") as f:
                t = f.read()
            with open(os.path.join(inc, h), "w", encoding="utf-8") as f:
                f.write(rf_header if h == "run_faults.h" else t)
    out, bad = [], 0
    rfh = build(tmp, "run_faults_host", read("tests/host/run_faults_host.c"), inc)
    scns = subprocess.run(["git", "ls-files", "*.scn"], capture_output=True, check=True, timeout=60,
                          cwd=ROOT).stdout.decode().split()
    files = [(s, os.path.join(ROOT, s)) for s in scns] + extra_scn
    for name, path in files:
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            want = py_f8(f.read())
        got = c_f8(rfh, path)
        bad += got != want
        out.append("scenario %s: %s (%s)" % (name, got, "same" if got == want else "DIFFERS from " + want))
    hch = build(tmp, "ham_conf_host", read("tests/host/ham_conf_host.c"), inc)
    for rel in ("target/image/ham.conf", "docs/evidence/T-07b/e3/e3-ham.conf"):
        r = subprocess.run([hch, os.path.join(ROOT, rel)], capture_output=True, timeout=30)
        out.append("ham_conf %s: exit=%d %s" % (rel, r.returncode, r.stdout.decode().strip()))
    exe = build(tmp, "cut_readers", HARNESS % (cut(ham_setup_src, "static pid_t ham_pid(void)"),
                                                cut(runner_src, "static pid_t launch_pid_of(")), inc)
    info = os.path.join(tmp, "info.txt")
    for rel, line in ham_lines():
        with open(info, "w", encoding="utf-8") as f:
            f.write(line + "\n")
        got = subprocess.run([exe, "hp", info], capture_output=True, timeout=30).stdout.decode().strip()
        want = py_hp(line)
        bad += got != want
        out.append("ham_pid %s %r: %s (%s)" % (rel, line, got, "same" if got == want else "DIFFERS from " + want))
    d = os.path.join(tmp, "launch")
    os.makedirs(d, exist_ok=True)
    for rel, line in launch_lines():
        for form, text in (("as-is", line), ("renamed", "HAMLAUNCH " + line[len("E3LAUNCH "):])):
            with open(os.path.join(d, "ham_launch.4242.txt"), "w", encoding="utf-8") as f:
                f.write(text + "\n")
            got = subprocess.run([exe, "lp", d, "4242"], capture_output=True, timeout=30).stdout.decode().strip()
            want = py_lp(text)
            bad += got != want
            out.append("launch_pid_of %s %s %s...: %s (%s)" % (rel, form, text[:40], got,
                                                              "same" if got == want else "DIFFERS from " + want))
    return out, bad


def main():
    hs = read("target/runner/ham_setup.c")
    rn = read("target/runner/runner.c")
    rf = read("target/include/run_faults.h")
    with tempfile.TemporaryDirectory() as tmp:
        made = os.path.join(tmp, "made-f8.scn")
        with open(os.path.join(ROOT, "target/tests/fixtures/f2.scn"), encoding="utf-8") as f:
            base = f.read()
        with open(made, "w", encoding="utf-8") as f:
            f.write(base + "contract_version=5\nf8_at_tick=40\n")
        made_name = "made-f8.scn (f2.scn + contract_version=5, f8_at_tick=40)"
        lines, bad = try_all(os.path.join(tmp, "real"), hs, rn, rf, [(made_name, made)])
        for l in lines:
            print("reader-try: " + l)
        compared = sum(1 for l in lines if "(same)" in l or "DIFFERS" in l)
        print("reader-try: real inputs: %d lines, %d differ" % (compared, bad))
        seeds = (("ham_pid", hs.replace("line[i + 1] != ' '", "line[i + 2] != ' '", 1), rn, rf),
                 ("launch_pid_of", hs, rn.replace("strcspn(k + 5, ", "strcspn(k + 6, ", 1).replace(
                     "rf_number(k + 5, n, &v)", "rf_number(k + 6, n, &v)", 1), rf),
                 ("rf_read_f8", hs, rn, rf.replace('"contract_version", "f8_at_tick" }',
                                                   '"contract_version", "f8_at_tic" }', 1)))
        seen = 0
        for name, s_hs, s_rn, s_rf in seeds:
            assert (s_hs, s_rn, s_rf) != (hs, rn, rf), name
            _, sbad = try_all(os.path.join(tmp, "seed-" + name), s_hs, s_rn, s_rf,
                              [("made-f8.scn", made)])
            seen += sbad > 0
            print("reader-try: seed %s: %d differ (%s)" % (name, sbad, "seen" if sbad > 0 else "NOT SEEN"))
    ok = bad == 0 and seen == len(seeds)
    print("reader-try: overall=%s" % ("all-same-and-seeds-seen" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
