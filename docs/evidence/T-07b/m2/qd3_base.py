"""qd3_base.py (T-07b M2, R346 Q-D3): writes tests/host/t07b_report_base.txt, the runner section of each non-F8 case
of tests/host/test_t07b_runner_report.py as the runner at REV prints it (its harness, cut from REV's runner.c and
compiled with gcc). Run from the repository root:
    python3 -I docs/evidence/T-07b/m2/qd3_base.py REV OUT
It prints REV's runner.c sha256 and the output's sha256. It refuses a REV whose runner.c has F8 code (the record is
the runner before F8) and an OUT that exists."""
import hashlib
import os
import subprocess
import sys
import tempfile

ROOT = os.getcwd()
if not os.path.isfile(os.path.join(ROOT, "docs", "tasks", "T-07b.md")):
    sys.exit("qd3_base: run me from the repository root")
sys.path.insert(0, os.path.join(ROOT, "tests", "host"))
import test_t07b_runner_report as t  # noqa: E402

if len(sys.argv) != 3:
    sys.exit("usage: qd3_base.py REV OUT")
rev, out = sys.argv[1], sys.argv[2]
if os.path.exists(out):
    sys.exit("qd3_base: %s exists" % out)
src_b = subprocess.run(["git", "show", "%s:target/runner/runner.c" % rev], capture_output=True, check=True,
                       timeout=60).stdout
src = src_b.decode("utf-8")
if "rf_read_f8" in src or "SIM_FAULT_F8" in src:
    sys.exit("qd3_base: %s's runner.c names F8" % rev)
print("qd3_base: rev=%s runner.c sha256=%s" % (rev, hashlib.sha256(src_b).hexdigest()))
with tempfile.TemporaryDirectory() as tmp:
    outs, err = t.run_cases(src, t.BASE_CASES, False, tmp)
if outs is None:
    sys.exit("qd3_base: the harness did not build: %s" % err)
text = "".join("### case %s\n%s" % (c, outs[c]) for c in t.BASE_CASES)
with open(out, "x", encoding="utf-8") as f:
    f.write(text)
print("qd3_base: wrote %s cases=%d sha256=%s" % (out, len(t.BASE_CASES), hashlib.sha256(text.encode()).hexdigest()))
