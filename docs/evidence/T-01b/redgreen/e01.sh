#!/bin/bash
# T-01b red/green driver for E-01 (a fake QEMU on PATH gives COMPLETE). Host only, no real QEMU.
# Usage: docs/evidence/T-01b/redgreen/e01.sh CLONE_DIR   (a clean clone: 3007b6d for red, the new code for green)
# Step 1 is Codex's exact command (BREAKER-T01.md, E-01), using the clone's own tests/host Scratch harness, which puts
# tests/host/fakeqemu.py on PATH as qemu-system-x86_64. If the clone has docs/evidence/T-01/host-tools.lock, the
# scratch copy gets that real lock (the real QEMU's hash and version) instead of the harness's own pin of the fake.
# Step 2 (new code only): a run whose scratch lock pins the fake (so it completes) is checked with the clone's
# host/evidence.py against the clone's real lock.
set -uo pipefail
clone=$(cd "$1" && pwd -P) || { echo "usage: e01.sh CLONE_DIR"; exit 2; }
cd "$clone" || exit 2
[ -z "$(git status --porcelain)" ] || { echo "e01: $clone is not clean"; exit 2; }
mkdir -p build
echo "commit: $(git rev-parse HEAD)"
for f in host/qemu-run.sh docs/evidence/T-01/host-tools.lock; do
  [ -e "$f" ] && echo "sha256 $(sha256sum "$f" | cut -d' ' -f1)  $f"
done
echo "=== step 1: Codex's E-01 command"
python3 -I - <<'EOF' 2>&1 | sed -e "s#${HOME}#~#g"
import os, sys, tempfile
sys.path.insert(0, "tests/host")
import test_qemu_run as t
d = tempfile.TemporaryDirectory(dir="build")
s = t.Scratch(d.name)
real = "docs/evidence/T-01/host-tools.lock"
if os.path.exists(real):
    with open(real) as f, open(os.path.join(s.repo, real), "w") as g:
        g.write(f.read())
    print("scratch lock: the real host-tools.lock")
rc, out, ev = s.run("clean")
print(out.strip())
print("runner_exit=%d" % rc)
if ev:
    print(open(os.path.join(ev, "result.txt")).read().strip())
    print(next(x.strip() for x in open(os.path.join(ev, "env.txt")) if x.startswith("qemu_version=")))
else:
    print("no evidence folder: %s" % (not os.path.exists(os.path.join(s.repo, "docs", "evidence", "T-01b", "runs"))))
log = getattr(s, "exec_log", None)
if log is not None:
    calls = open(log).read().splitlines() if os.path.exists(log) else []
    print("fake qemu executions: %d" % len(calls))
d.cleanup()
EOF
if [ -e host/evidence.py ] && [ -e docs/evidence/T-01/host-tools.lock ]; then
  echo "=== step 2: a run made with a pinned fake, checked against the real lock"
  python3 -I - <<'EOF' 2>&1 | sed -e "s#${HOME}#~#g"
import os, subprocess, sys, tempfile
sys.path.insert(0, "tests/host")
import test_qemu_run as t
d = tempfile.TemporaryDirectory(dir="build")
s = t.Scratch(d.name)
rc, out, ev = s.run("clean")
print("scratch run (lock pins the fake): exit=%d %s" % (rc, open(os.path.join(ev, "result.txt")).read().split()[0]))
print(next(x.strip() for x in open(os.path.join(ev, "env.txt")) if x.startswith("qemu_identity=")))
p = subprocess.run([sys.executable, "-I", "host/evidence.py", "check-run", ev], capture_output=True, text=True)
print("evidence.py check-run against the real lock: exit=%d" % p.returncode)
print("\n".join(l for l in p.stdout.splitlines() if "qemu_identity" in l or l.startswith(("PASS", "FAIL"))))
d.cleanup()
EOF
fi
echo "clean after: $([ -z "$(git status --porcelain)" ] && echo yes || echo no)"
