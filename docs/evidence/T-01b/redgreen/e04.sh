#!/bin/bash
# T-01b red/green driver for E-04 (the image changes after its hash check and the run is still COMPLETE). Host only.
# Usage: docs/evidence/T-01b/redgreen/e04.sh CLONE_DIR   (a clean clone: 3007b6d for red, the new code for green)
# Uses the clone's own tests/host Scratch harness (fake QEMU on PATH; no real QEMU).
#   a  Codex's exact E-04 step: a fake qcc, run by qemu-run.sh while it records env.txt, appends one byte to
#      build/image/output/ifs.bin after the image check and before launch.
#   b  the same gap during the run: a wrapper around the clone's fake QEMU appends one byte to whatever file it was
#      given as -kernel, then hands over to the fake (os.execv, same process).
# For each: the run's status and reason, and whether the file QEMU was given still had the manifest's hash.
set -uo pipefail
clone=$(cd "$1" && pwd -P) || { echo "usage: e04.sh CLONE_DIR"; exit 2; }
cd "$clone" || exit 2
[ -z "$(git status --porcelain)" ] || { echo "e04: $clone is not clean"; exit 2; }
mkdir -p build
echo "commit: $(git rev-parse HEAD)"
echo "sha256 $(sha256sum host/qemu-run.sh | cut -d' ' -f1)  host/qemu-run.sh"
python3 -I - <<'EOF' 2>&1 | sed -e "s#${HOME}#~#g"
import hashlib, os, sys, tempfile
sys.path.insert(0, "tests/host")
import test_qemu_run as t

def h(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()

def report(s, rc, out, ev, kernel_seen=None):
    print(out.strip().splitlines()[-1])
    r = s.read_kv(os.path.join(ev, "result.txt"))
    print("runner_exit=%d status=%s" % (rc, r["status"]))
    print("reason=%s" % r["reason"])
    for k in ("image_check_before", "image_check_after"):
        if k in r:
            print("%s=%s" % (k, r[k]))
    if kernel_seen:
        print(kernel_seen)

# a: Codex's command (adapted only in how the result is printed)
d = tempfile.TemporaryDirectory(dir="build")
s = t.Scratch(d.name)
img = os.path.join(s.repo, "build/image/output/ifs.bin")
expected = h(img)
s.install_tool("qcc", "#!/bin/sh\nprintf x >> \"$CRASHLAB_MUTATE\"\necho fake-qcc-mutated-image\n")
rc, out, ev = s.run("clean", extra_env={"CRASHLAB_MUTATE": img})
print("=== a: fake qcc -V appends to build/image/output/ifs.bin before launch")
report(s, rc, out, ev)
print("manifest_ifs_sha256=%s" % expected)
print("build/image/output/ifs.bin now=%s (changed: %s)" % (h(img), h(img) != expected))
log = getattr(s, "exec_log", None)
if log:
    boots = [l for l in s.executions() if l != "--version"]
    print("fake qemu boots: %d" % len(boots))
d.cleanup()

# b: the -kernel file changes while QEMU runs
d = tempfile.TemporaryDirectory(dir="build")
s = t.Scratch(d.name)
expected = h(os.path.join(s.repo, "build/image/output/ifs.bin"))
fake = os.path.join(os.path.abspath("tests/host"), "fakeqemu.py")
wrapper = ("#!/usr/bin/env python3\nimport hashlib, os, sys\n"
           "a = sys.argv[1:]\n"
           "if '-kernel' in a:\n"
           "    k = a[a.index('-kernel') + 1]\n"
           "    open(os.environ['KSEEN'], 'w').write('kernel given to QEMU: %%s, sha256 at start %%s' %% "
           "(k, hashlib.sha256(open(k, 'rb').read()).hexdigest()))\n"
           "    open(k, 'ab').write(b'x')\n"
           "os.execv(sys.executable, [sys.executable, %r] + a)\n" % fake)
s.install_tool("qemu-system-x86_64", wrapper)
kseen = os.path.join(d.name, "kseen")
rc, out, ev = s.run("clean", extra_env={"KSEEN": kseen})
print("=== b: the -kernel file is changed while QEMU runs")
report(s, rc, out, ev, open(kseen).read().replace(s.repo + "/", "") if os.path.exists(kseen) else "kernel: not started")
print("manifest_ifs_sha256=%s" % expected)
d.cleanup()
EOF
echo "clean after: $([ -z "$(git status --porcelain)" ] && echo yes || echo no)"
