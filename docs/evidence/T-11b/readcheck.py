#!/usr/bin/env python3
"""throwaway, not product code (T-11b step 6; plan.md section 10 step 6, "The readout"; T-11's readcheck.py's role).
Checks the block's original records, which are not committed whole, against the build record and the commit, so that
the committed copies (copy_runs.py, tied to the originals by copy_runs.py --check) and the readout stand on them:
  serial      serial.log's sha256 and size are those run.txt and run-block.sh's log print (pinned in copy_runs.py)
  run_txt     run.txt: repo_head 9e61a3c (step 5's commit), t11b_run_sh_sha256 that commit's t11b-run.sh,
              build_record_sha256 the build record's, qemu_rc=0, stop_how=guest, done_lines=1
  record      the build record: last line build_t11b=OK, one trial= line and it trial=SAME, commit= 9e61a3c, the
              staged autorun's sha256 that commit's t11b_autorun.sh
  bin_dumps   every "DUMP BEGIN bin/<name> <n>" section of serial.log: n bytes, its END line, and its bytes' sha256 and
              size the build record's "file t11b_staged_bin_<name>" line; the set of dumped programs the set the
              record stages
  scn_dumps   the four scenario dumps (fixtures-t11b/b-1d.scn, b-2d.scn, b-flood.scn, fixtures/s1.scn): n bytes, its
              END line, the bytes those of the file at 9e61a3c and of the record's staged file line
  probe_dumps the two output dumps (out/controller.p-5.txt, out/controller.flood.txt): n bytes and its END line
  owner       build/t11b/qnx-target.txt ends exit=0 with elf_check_failures=0; build-t11b-console.txt ends exit=0
  run_block   run-block.sh's log holds "run-block: block exit=0" and its guard file "execguard: PASS"
stdlib only; reads only; no network. Usage (repository root):
  python3 -I -B docs/evidence/T-11b/readcheck.py > docs/evidence/T-11b/readout/readcheck.txt
  (--root DIR reads planted originals from DIR: serial.log, run.txt, build-t11b.txt, qnx-target.txt,
  build-t11b-console.txt, run-block.log, guard.txt; the tries only.)
One line per check, "check <name>: ok" or "check <name>: FAIL <what>"; last line readcheck=PASS or readcheck=FAIL.
"""

import hashlib
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
STEP5 = "9e61a3c92cbf2cd74656e04a694332341571aeb8"
SERIAL_SHA, SERIAL_BYTES = "c42fcabfce0822ef4f8fc9b0b98b0bf28e25876c4801d609051eec40168a3c65", 9346962
RUN = "t11b-20261207T205333Z"
BLK = "24d2dcb3b5467547b7210dd6336b31439c66a2889223195b191a59f88b87cd75-20261207T205333Z"
SCN = ("fixtures-t11b/b-1d.scn", "fixtures-t11b/b-2d.scn", "fixtures-t11b/b-flood.scn", "fixtures/s1.scn")
PROBES = ("out/controller.p-5.txt", "out/controller.flood.txt")
DUMP = re.compile(r"(?ms)^=== CRASHLAB DUMP BEGIN (\S+) (\d+)\n(.*?)^=== CRASHLAB DUMP END (\S+)\n")


def paths(root):
    if root:
        return {k: os.path.join(root, v) for k, v in (
            ("serial", "serial.log"), ("run", "run.txt"), ("record", "build-t11b.txt"), ("target", "qnx-target.txt"),
            ("console", "build-t11b-console.txt"), ("log", "run-block.log"), ("guard", "guard.txt"))}
    return {"serial": os.path.join(HOME, "t11b-scratch", "runs", RUN, "serial.log"),
            "run": os.path.join(HOME, "t11b-scratch", "runs", RUN, "run.txt"),
            "record": os.path.join(HOME, "t11b-scratch", "step5", "records", "build-t11b.txt"),
            "target": os.path.join(REPO, "build", "t11b", "qnx-target.txt"),
            "console": os.path.join(REPO, "build", "t11b", "build-t11b-console.txt"),
            "log": os.path.join(REPO, "build", "run-block", BLK + ".log"),
            "guard": os.path.join(REPO, "build", "run-block", BLK + "-guard.txt")}


def blob(path):
    r = subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (STEP5, path)], capture_output=True, timeout=60,
                       env={"PATH": "/usr/bin:/bin"})
    return r.stdout if r.returncode == 0 else None


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main(argv):
    root = None
    if argv[:1] == ["--root"] and len(argv) == 2:
        root = argv[1]
    elif argv:
        print("usage: readcheck.py [--root DIR]")
        return 2
    P = paths(root)
    for k, p in P.items():
        if not os.path.isfile(p):
            print("check inputs: FAIL %s is missing" % k)
            print("readcheck=FAIL")
            return 0
    raw = open(P["serial"], "rb").read()
    text = raw.decode("latin-1").replace("\r", "")
    run = open(P["run"], encoding="latin-1").read().split("\n")
    rec_b = open(P["record"], "rb").read()
    rec = rec_b.decode("latin-1").rstrip("\n").split("\n")
    results = []

    def check(name, problems):
        results.append(not problems)
        print("check %s: %s" % (name, "ok" if not problems else "FAIL " + "; ".join(problems)))

    check("serial", [] if (sha(raw), len(raw)) == (SERIAL_SHA, SERIAL_BYTES) else
          ["sha256 %s, %d bytes; pinned %s, %d" % (sha(raw), len(raw), SERIAL_SHA, SERIAL_BYTES)])
    want = {"repo_head": STEP5, "t11b_run_sh_sha256": sha(blob("docs/evidence/T-11b/t11b-run.sh") or b""),
            "build_record_sha256": sha(rec_b), "qemu_rc": "0", "stop_how": "guest", "done_lines": "1",
            "serial_sha256": sha(raw), "serial_bytes": str(len(raw))}
    got = {}
    for l in run:
        if "=" in l and not l.startswith("file "):
            k, v = l.split("=", 1)
            got.setdefault(k, []).append(v)
    check("run_txt", ["%s=%s (wanted %s)" % (k, got.get(k), v) for k, v in want.items() if got.get(k) != [v]])
    p = []
    if rec[-1:] != ["build_t11b=OK"]:
        p.append("last line %r" % rec[-1:])
    if [l for l in rec if l.startswith("trial=")] != ["trial=SAME"]:
        p.append("trial= lines %r" % [l for l in rec if l.startswith("trial=")])
    if rec.count("commit=" + STEP5) != 1:
        p.append("no single commit=%s line" % STEP5)
    a = sha(blob("docs/evidence/T-11b/t11b_autorun.sh") or b"")
    if rec.count("t11b_staged_autorun_sha256=" + a) != 1:
        p.append("the staged autorun is not t11b_autorun.sh at %s" % STEP5[:7])
    check("record", p)
    staged = {}
    for l in rec:
        m = re.match(r"^file t11b_staged_(bin_\S+|fixtures-t11b_\S+|fixtures_s1) \S+ "
                     r"sha256=([0-9a-f]{64}) bytes=(\d+)$", l)
        if m:
            staged[m.group(1)] = (m.group(2), int(m.group(3)))
    dumps = {}
    for m in DUMP.finditer(text):
        dumps.setdefault(m.group(1), []).append((int(m.group(2)), bytes.fromhex("".join(m.group(3).split())),
                                                 m.group(4)))
    p = []
    bins = sorted(k for k in dumps if k.startswith("bin/"))
    if sorted("bin/" + k[4:] for k in staged if k.startswith("bin_")) != bins:
        p.append("the dumped programs %r are not the staged ones" % bins)
    for k in bins:
        if len(dumps[k]) != 1:
            p.append("%s dumped %d times" % (k, len(dumps[k])))
            continue
        n, data, end = dumps[k][0]
        if end != k or len(data) != n or staged.get("bin_" + k[4:]) != (sha(data), n):
            p.append("%s: %d bytes of %d, END %s, sha256 %s" % (k, len(data), n, end, sha(data)))
    check("bin_dumps", p)
    p = []
    for k in SCN:
        role = "fixtures_s1" if k == "fixtures/s1.scn" else "fixtures-t11b_" + k.split("/")[1][:-4]
        if len(dumps.get(k, [])) != 1:
            p.append("%s dumped %d times" % (k, len(dumps.get(k, []))))
            continue
        n, data, end = dumps[k][0]
        if end != k or len(data) != n or data != blob("target/tests/" + k) or staged.get(role) != (sha(data), n):
            p.append("%s: not the file at %s or the staged one" % (k, STEP5[:7]))
    check("scn_dumps", p)
    p = []
    for k in PROBES:
        if len(dumps.get(k, [])) != 1:
            p.append("%s dumped %d times" % (k, len(dumps.get(k, []))))
        elif dumps[k][0][2] != k or len(dumps[k][0][1]) != dumps[k][0][0]:
            p.append("%s: its END line or size" % k)
    check("probe_dumps", p)
    t = open(P["target"], encoding="latin-1").read().rstrip("\n").split("\n")
    c = open(P["console"], encoding="latin-1").read().rstrip("\n").split("\n")
    p = []
    if t[-1:] != ["exit=0"] or "elf_check_failures=0" not in t:
        p.append("qnx-target.txt does not end exit=0 with elf_check_failures=0")
    if c[-1:] != ["exit=0"]:
        p.append("build-t11b-console.txt does not end exit=0")
    check("owner", p)
    lg = open(P["log"], encoding="latin-1").read().split("\n")
    gd = open(P["guard"], encoding="latin-1").read()
    p = []
    if "run-block: block exit=0" not in lg:
        p.append("run-block's log has no line 'run-block: block exit=0'")
    if not gd.startswith("execguard: PASS"):
        p.append("the guard file does not start 'execguard: PASS'")
    check("run_block", p)
    print("readcheck=%s" % ("PASS" if all(results) else "FAIL"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
