"""Test helper (not a test module): a throwaway git repository with this repo's Makefile and host scripts, a tiny
target/ tree, and fake qcc / mkqnximage, so `make target`, `make image` and host/a5-check.sh run without QNX.

Used by test_git_guard.py and test_a5_check.py (T-01b scopes 1 and 7). Nothing here touches the real repository.
"""

import difflib
import os
import shutil
import stat
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))

HELLO = '#include "x.h"\n/* hello\n * line two\n */\nint main(void) { return X; }\n'
SIMD = '#include "x.h"\nint simd(void) { return X + 1; }\nint main(void) { return simd(); }\n'
FILES = {
    ".gitignore": "/build/\n__pycache__/\n*.pyc\n*.ignored.c\n",
    "target/include/x.h": "#define X 0\n",
    "target/hello/hello.c": HELLO,
    "target/sim/simd.c": SIMD,
    "target/image/autorun.sh": "#!/bin/sh\necho autorun\n",
    "target/image/post_start.custom": "/data/crashlab/autorun.sh\n",
    "target/secpol/policy.txt": "type x_t;\n",
    "target/secpol/lab-policy.txt": "class sim_motor { write };\ntype ctl_t;\ntype unapproved_t;\n",   # T-03b: the lab profile's policy
    "README": "scratch repository for host tests\n",
    "locks/card": "T-02\n",
    "locks/ktrace": "none\n",   # T-05: the lab profile needs the file; the kernel-trace tests name rows in it
    "docs/evidence/T-02/plan.md": "scratch card folder\n",
}
COPIED = ("Makefile", "LICENSE", "host/src_stamp.py", "host/vmdk_extents.py", "host/a5-check.sh")

FAKE_QCC = r'''#!/bin/sh
# fake qcc: copy the source (last argument) to the -o output. FAKE_QCC_TOUCH=<file>: append to that file while
# compiling (a source that changes during the build).
out='' src=''
while [ $# -gt 0 ]; do
  case "$1" in -o) out=$2; shift 2; continue ;; esac
  src=$1; shift
done
[ -n "${FAKE_QCC_TOUCH:-}" ] && echo '/* changed */' >> "$FAKE_QCC_TOUCH"
cp "$src" "$out"
'''
FAKE_MKQNXIMAGE = r'''#!/bin/sh
# fake mkqnximage: write output/ifs.bin, a flat VMDK descriptor and its data file in the current folder.
mkdir -p output
printf 'fake ifs\n' > output/ifs.bin
printf '# Disk DescriptorFile\nversion=1\ncreateType="monolithicFlat"\n\n# Extent description\nRW 2 FLAT "disk-qemu" 0\n' > output/disk-qemu.vmdk
head -c 1024 /dev/zero > output/disk-qemu
'''


def mutant_patch(old, new, path, title):
    diff = difflib.unified_diff(old.splitlines(keepends=True), new.splitlines(keepends=True),
                                "a/" + path, "b/" + path)
    return "%s\nApplied by make target MUTANT=... (test data).\n\n%s" % (title, "".join(diff))


class ScratchRepo:
    def __init__(self, root):
        self.root = root
        self.repo = os.path.join(root, "repo")
        self.tools = os.path.join(root, "tools")
        self.sdp = os.path.join(root, "sdp")
        for rel in COPIED:
            self.copy_in(rel)
        for rel, text in FILES.items():
            self.write(rel, text)
        self.write("docs/evidence/T-02/mutants/m1.patch",
                   mutant_patch(HELLO, HELLO.replace("return X;", "return X + 9;"), "target/hello/hello.c",
                                "m1: test mutant"))
        os.makedirs(os.path.join(self.sdp, "host", "linux", "x86_64"))
        os.makedirs(os.path.join(self.sdp, "target", "qnx8"))
        os.makedirs(self.tools)
        self.tool("qcc", FAKE_QCC)
        self.tool("mkqnximage", FAKE_MKQNXIMAGE)
        self.git("init", "-q")
        self.git("add", "-A")
        self.commit("init")

    # --- files ---
    def path(self, rel):
        return os.path.join(self.repo, rel)

    def copy_in(self, rel):
        os.makedirs(os.path.dirname(self.path(rel)) or ".", exist_ok=True)
        shutil.copy2(os.path.join(REPO, rel), self.path(rel))

    def write(self, rel, text):
        os.makedirs(os.path.dirname(self.path(rel)), exist_ok=True)
        with open(self.path(rel), "w", encoding="utf-8") as f:
            f.write(text)

    def append(self, rel, text):
        with open(self.path(rel), "a", encoding="utf-8") as f:
            f.write(text)

    def read(self, rel):
        with open(self.path(rel), encoding="utf-8") as f:
            return f.read()

    def tool(self, name, text):
        p = os.path.join(self.tools, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)

    # --- processes ---
    def env(self, extra=None):
        env = dict(os.environ, PATH=self.tools + os.pathsep + os.environ["PATH"],
                   QNX_HOST=os.path.join(self.sdp, "host", "linux", "x86_64"),
                   QNX_TARGET=os.path.join(self.sdp, "target", "qnx8"))
        env.pop("MAKEFLAGS", None)
        env.pop("MAKELEVEL", None)
        for k, v in (extra or {}).items():   # a value of None removes an inherited variable
            if v is None:
                env.pop(k, None)
            else:
                env[k] = v
        return env

    def git(self, *args):
        p = subprocess.run(["git", "-C", self.repo] + list(args), capture_output=True, text=True, timeout=60)
        if p.returncode != 0:
            raise RuntimeError("git %s: %s" % (" ".join(args), p.stderr))
        return p.stdout

    def commit(self, msg):
        subprocess.run(["git", "-C", self.repo, "-c", "user.name=test", "-c", "user.email=test@example.invalid",
                        "commit", "-q", "--allow-empty", "-m", msg], check=True, capture_output=True, timeout=60)

    def run(self, cmd, extra_env=None, cwd=None):
        p = subprocess.run(cmd, cwd=cwd or self.repo, env=self.env(extra_env), capture_output=True, text=True,
                           timeout=300)
        return p.returncode, p.stdout + p.stderr

    def make(self, *targets, extra_env=None):
        return self.run(["make", "--no-print-directory"] + list(targets), extra_env)

    def stamp(self):
        return self.read("build/target/build-stamp.txt")

    def manifest(self):
        return self.read("build/deploy-manifest.txt")


def kv(text):
    out = {}
    for line in text.splitlines():
        if "=" in line and not line.startswith(("#", " ")):
            k, v = line.split("=", 1)
            out.setdefault(k, v)
    return out
