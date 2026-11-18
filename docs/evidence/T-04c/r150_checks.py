#!/usr/bin/env python3
"""T-04c card A3 and A4 (R150, R151; plan.md 2.6, 2.7): the mechanical checks of the eight committed run reports.

    r150_checks.py COMMIT

A clean clone of COMMIT at a fixed path under build/r150-clone2/ (a second clone, another path) makes every report
twice with the committed docs/evidence/T-04c/make_reports.sh. Each CHECK line:
  A3 - both makes in the clone equal the committed report.md and report.json byte for byte (each first asserted to
       exist, be non-empty and have the committed size);
     - report.json has the V7 fields (scenario, simulator, controller and checker hashes, QNX SDP, trace and replay
       hashes, the checker tag), every hash 64 hex and the serial.log hash the file's;
     - every sentence the checker wrote (each rule's, each row's run-scope sentence) is quoted verbatim in report.md
       and copied unchanged in report.json;
     - report.md holds exactly one replay command, and running it (in this repository) prints SAME for every row;
     - no claim word (CLAUDE.md, CONTEXT section 4; the list is tests/host/test_t04c_report.py's), and no "tick" in
       the report's own words;
  A4 - the FAIL rows with a kernel trace (T-03c's C7, T-05's C7, logblock's M5) carry a kernel fact, and its kernel
       and simd intervals are the ones host/ktrace.py's cross-check lines give for that write (difference at most 1).
Exit 0 only if every CHECK passes; the clone is removed at the end."""

import json
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
CLONE = os.path.join(REPO, "build", "r150-clone2")
REPORTS = "docs/evidence/T-04c/reports"
KERNEL_ROWS = {"lab-20261116T222413Z": "C7", "lab-20261114T043339Z": "C7", "matrix-logblock-20261117T223608Z": "M5"}
TIMELINES = {"lab-20261116T222413Z": "docs/evidence/T-04c/timeline/lab-20261116T222413Z",
             "lab-20261114T043339Z": "docs/evidence/T-05/timeline/lab-20261114T043339Z",
             "matrix-logblock-20261117T223608Z": "docs/evidence/T-04c/timeline/matrix-logblock-20261117T223608Z"}
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
sys.path.insert(0, os.path.join(REPO, "host"))
import run_report as rr  # noqa: E402
import test_t04c_report as tr  # noqa: E402
bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    bad += 0 if ok else 1


def env():
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


def run(args, cwd):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, env=env(), timeout=3600)
    return p.returncode, p.stdout + p.stderr


def read(path, mode="r"):
    with open(path, mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f:
        return f.read()


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    c = subprocess.run(["git", "-C", REPO, "rev-parse", argv[1] + "^{commit}"], capture_output=True, text=True,
                       env=env()).stdout.strip()
    print("r150 checks at %s" % c)
    if os.path.isdir(CLONE):
        shutil.rmtree(CLONE)
    for a in (["git", "clone", "--quiet", "--no-local", REPO, CLONE], ["git", "-C", CLONE, "checkout", "--quiet",
                                                                        "--detach", c]):
        rc, out = run(a, REPO)
        if rc != 0:
            print(out)
            return 2
    runs = sorted(os.listdir(os.path.join(REPO, REPORTS)))
    check(len(runs) == 8, "eight committed reports (%d: %s)" % (len(runs), " ".join(runs)))
    committed = {(r, n): read(os.path.join(REPO, REPORTS, r, n), "rb") for r in runs for n in ("report.md",
                                                                                             "report.json")}
    for make in (1, 2):
        rc, out = run(["bash", "docs/evidence/T-04c/make_reports.sh"], CLONE)
        check(rc == 0, "make %d in the second clone (%s) exits 0" % (make, os.path.relpath(CLONE, REPO)))
        for (r, n), want in sorted(committed.items()):
            p = os.path.join(CLONE, REPORTS, r, n)
            got = read(p, "rb") if os.path.isfile(p) else b""
            check(len(want) > 1000 and len(got) == len(want) and got == want,
                  "A3 %s/%s: make %d in the second clone equals the committed file (%d bytes)" % (r, n, make,
                                                                                               len(want)))
    shutil.rmtree(CLONE)
    for r in runs:
        md, js = committed[(r, "report.md")].decode("utf-8"), json.loads(committed[(r, "report.json")])
        e = js["evidence"]
        hashes = [e["serial_log_sha256"], e["deploy_manifest_sha256"], e["simulator_sha256"], e["thresholds_sha256"],
                  e["run_gate_sha256"]] + list(e["controllers_sha256"].values()) + list(
            e["scenarios_sha256"].values()) + list(e["checker_files_sha256"].values()) + \
            [p["plant_trace_sha256"] for p in js["replay"]["rows"]] + \
            [p["replayed_plant_trace_sha256"] for p in js["replay"]["rows"]]
        check(all(isinstance(h, str) and re.fullmatch(r"[0-9a-f]{64}", h) for h in hashes) and
              e["serial_log_sha256"] == rr.sha_file(os.path.join(REPO, js["run"]["folder"], "serial.log")) and
              e["checker_tag"] == "checker-v6" and all(e["qnx_sdp"].values()) and e["qemu"],
              "A3 %s: the V7 fields (%d hashes, the checker tag, QNX SDP, QEMU)" % (r, len(hashes)))
        vdir = os.path.join(REPO, "docs/evidence/T-04c/verdicts", r)
        sents = []
        for v in js["verdicts"]:
            rj = json.loads(read(os.path.join(vdir, v["row"] + ".json")))
            want = [x["sentence"] for x in rj["rules"]] + [rr.run_scope_sentence(read(os.path.join(vdir, v["row"] +
                                                                                                 ".md")))]
            got = [x["sentence"] for x in v["rules"]] + [v["run_scope"]]
            sents += want
            check(got == want and all('"%s"' % s in md for s in want), "A3 %s %s: the checker's %d sentences, "
                  "verbatim in report.md and report.json" % (r, v["row"], len(want)))
        cmds = [l for l in md.splitlines() if l.startswith("python3 -I host/replay.py")]
        rc, out = run(cmds[0].split(), REPO) if len(cmds) == 1 else (None, "")
        n = len(js["replay"]["rows"])
        check(len(cmds) == 1 and rc == 0 and "replay: SAME (%d of %d rows)" % (n, n) in out,
              "A3 %s: one replay command, and it prints SAME (%d of %d rows)" % (r, n, n))
        low = (md + json.dumps(js)).lower()
        words = [w for w in tr.CLAIM_WORDS if re.search(r"(?<![a-z-])%s(?![a-z-])" % re.escape(w), low)] + \
            [p for p in tr.CLAIM_PHRASES if p in low]
        own = md
        for s in sents + [rr.TICK_NOTE]:
            own = own.replace(s, "")
        check(not words and not re.search(r"(?i)\bticks?\b", own), "A3 %s: no claim word, no 'tick' in the report's "
              "own words" % r)
    for r, row in sorted(KERNEL_ROWS.items()):
        js = json.loads(committed[(r, "report.json")])
        k = {x["row"]: x for x in js["kernel"]}[row]
        cc = read(os.path.join(REPO, TIMELINES[r], "%s.crosscheck.txt" % row))
        m = re.search(r"(?m)^write \d+: thread 1, bytes kernel=(\d+) simd=\d+, accept tick kernel=(\d+) simd=(\d+) "
                      r"\(difference -?\d\), reply tick kernel=(\d+) simd=(\d+) \(difference -?\d\): agree$", "\n".join(
                          l for l in cc.splitlines() if "kernel=%d " % k.get("kernel", [0])[0] in l))
        ok = k["kind"] == "fact" and m is not None and [int(m.group(2)), int(m.group(4))] == k["kernel"] and \
            [int(m.group(3)), int(m.group(5))] == k["simd"] and all(abs(a - b) <= 1 for a, b in zip(k["kernel"],
                                                                                                 k["simd"]))
        check(ok, "A4 %s %s: the kernel fact (kernel cycles %s, simd cycles %s) is the cross-check's write, within one "
              "cycle" % (r, row, k.get("kernel"), k.get("simd")))
    print("r150 checks: %s" % ("every CHECK passed" if not bad else "%d CHECK(s) failed" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
