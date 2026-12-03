"""Test helper (not a test module): a throwaway git repository with this repo's Makefile and host scripts, a tiny
target/ tree, and fake qcc / mkqnximage, so `make target`, `make image` and host/a5-check.sh run without QNX.

Used by test_git_guard.py and test_a5_check.py (T-01b scopes 1 and 7). Nothing here touches the real repository.

T-01c (plan 2.2): the fakes sit in an SDP layout, as qnxsdp-env.sh makes it: qcc and mkifs in
sdp/host/linux/x86_64/usr/bin ($QNX_HOST/usr/bin), mkqnximage in sdp/host/common/bin, and a package descriptor
(sdp/.packages/metadata/<package>/<version>/AssetDescriptor.json) listing each fake's SHA-512, as the SDP's own do.
PATH is <planted>:<QNX_HOST>/usr/bin:<sdp>/host/common/bin:<the caller's PATH>. tool() writes the SDP's copy (what an
honest build uses) and rewrites the descriptor; plant() writes the folder in front of PATH. The fake qcc writes a
QNX-form ELF header (qnx_elf_header()) followed by the source; the fake mkqnximage calls mkifs by name, as the real
one does. The scratch lock is the committed lock's QEMU line and a git line computed from /usr/bin/git.

T-01e (plan 1.5.4, R282 Q11): the target tree is sdp/target/qnx ($QNX_BASE/target/qnx, as qnxsdp-env.sh makes it;
`qnx_target`), holding a fake traceprinter (the QNX-form ELF header) at x86_64/usr/bin/traceprinter, which the
descriptor lists as the SDP's own descriptor lists the real one. T-01e (R282 condition 3): `ScratchRepo(root,
minimal_env=True)` runs make, git and every tool with an environment built for the test (PATH, HOME = a scratch home
folder, LC_ALL=C, TMPDIR when set, QNX_HOST, QNX_TARGET, and the test's own variables), never the caller's, and starts
make as /usr/bin/make (argv[0] `make`), never by a PATH lookup.
"""

import base64
import difflib
import hashlib
import json
import os
import shutil
import stat
import struct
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
    # T-01d (scope 3, R276 Q3): `make target` refuses a source group that is not a folder under target/, so the scratch
    # tree holds every group the Makefile names (a placeholder file each; no .c, so nothing more is compiled)
    "target/features/README": "placeholder: a source group folder (T-01d)\n",
    "target/tests/README": "placeholder: a source group folder (T-01d)\n",
    "target/runner/README": "placeholder: a source group folder (T-01d)\n",
    "target/controllers/README": "placeholder: a source group folder (T-01d)\n",
    "target/image/autorun.sh": "#!/bin/sh\necho autorun\n",
    "target/image/post_start.custom": "/data/crashlab/autorun.sh\n",
    "target/image/ham.conf": "# scratch HAM configuration (T-07b: the lab and matrix images stage it)\n",
    "target/secpol/policy.txt": "type x_t;\n",
    "target/secpol/lab-policy.txt": "class sim_motor { write };\ntype ctl_t;\ntype unapproved_t;\n",   # T-03b: the lab profile's policy
    "README": "scratch repository for host tests\n",
    "locks/card": "T-02\n",
    "locks/ktrace": "none\n",   # T-05: the lab profile needs the file; the kernel-trace tests name rows in it
    "docs/evidence/T-02/plan.md": "scratch card folder\n",
}
COPIED = ("Makefile", "LICENSE", "host/src_stamp.py", "host/vmdk_extents.py", "host/a5-check.sh")
COPIED_IF_PRESENT = ("host/build_tools.py",)   # T-01c: absent on the base commit, so the helper works there too
SYSTEM_GIT = "/usr/bin/git"
FAKE_PACKAGE = os.path.join(".packages", "metadata", "com.example.scratch.sdp", "1.0.0")
QNX_INTERP = b"/usr/lib/ldqnx-64.so.2"


def qnx_lib_header():
    """T-07b: the header of a QNX x86_64 shared library: ELF64, little-endian, version 1, ET_DYN, x86-64, one program
    header (PT_LOAD with read and execute) and no interpreter. Every byte is below 0x80."""
    ident = b"\x7fELF" + bytes([2, 1, 1, 0]) + b"\0" * 8
    eh = ident + struct.pack("<HHIQQQIHHHHHH", 3, 62, 1, 0, 64, 0, 0, 64, 56, 1, 64, 0, 0)
    ph_load = struct.pack("<IIQQQQQQ", 1, 5, 0, 0, 0, 120, 120, 0x1000)
    return eh + ph_load


def qnx_elf_header(interp=QNX_INTERP, machine=62, etype=3, elf_class=2):
    """T-01c: the header of a QNX x86_64 program (plan F8): ELF64, little-endian, version 1, ET_DYN, x86-64, the
    interpreter string at offset 64, then two program headers (PT_INTERP, and PT_LOAD with read and execute). Every
    byte is below 0x80, so a test that reads an output as text still can."""
    path = interp + b"\0"
    phoff = 64 + len(path)
    ident = b"\x7fELF" + bytes([elf_class, 1, 1, 0]) + b"\0" * 8
    eh = ident + struct.pack("<HHIQQQIHHHHHH", etype, machine, 1, 0, phoff, 0, 0, 64, 56, 2, 64, 0, 0)
    ph_interp = struct.pack("<IIQQQQQQ", 3, 4, 64, 64, 64, len(path), len(path), 1)
    ph_load = struct.pack("<IIQQQQQQ", 1, 5, 0, 0, 0, 64, 64, 0x1000)
    return eh + path + ph_interp + ph_load


FAKE_QCC = r'''#!/bin/sh
# fake qcc: write a QNX-form ELF header (@ELF@), then the source (last argument), to the -o output.
# FAKE_QCC_TOUCH=<file>: append to that file while compiling (a source that changes during the build).
out='' src=''
while [ $# -gt 0 ]; do
  case "$1" in -o) out=$2; shift 2; continue ;; esac
  src=$1; shift
done
[ -n "${FAKE_QCC_TOUCH:-}" ] && echo '/* changed */' >> "$FAKE_QCC_TOUCH"
cat "@ELF@" "$src" > "$out"
'''
FAKE_MKQNXIMAGE = r'''#!/bin/sh
# fake mkqnximage: write output/ifs.bin (through mkifs, found on PATH as the real mkqnximage finds it), a flat VMDK
# descriptor and its data file in the current folder.
mkdir -p output
mkifs output/ifs.bin
printf '# Disk DescriptorFile\nversion=1\ncreateType="monolithicFlat"\n\n# Extent description\nRW 2 FLAT "disk-qemu" 0\n' > output/disk-qemu.vmdk
head -c 1024 /dev/zero > output/disk-qemu
'''
FAKE_MKIFS = r'''#!/bin/sh
# fake mkifs: write "fake ifs" to the last argument
for a in "$@"; do out=$a; done
printf 'fake ifs\n' > "$out"
'''


def planted(name, log):
    """T-01c: a tool planted first on PATH: it appends its name and arguments to log, then runs the system's copy
    (/usr/bin/<name>), so a build that runs it still works and the log shows it ran."""
    return '#!/bin/sh\necho "%s $*" >> "%s"\nexec /usr/bin/%s "$@"\n' % (name, log, name)


def git_lock_line(git=SYSTEM_GIT):
    """T-01c: the lock's git line for this machine's git (path, SHA-256, first line of --version)."""
    with open(git, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    version = subprocess.run([git, "--version"], capture_output=True, text=True, timeout=60).stdout.split("\n")[0]
    return "git path=%s sha256=%s version=%s" % (git, digest, version)


def scratch_lock(git_line=None):
    """T-01c: the scratch repository's locks/host-tools.lock: the committed lock's QEMU line, and a git line."""
    with open(os.path.join(REPO, "locks", "host-tools.lock"), encoding="utf-8") as f:
        qemu = [l for l in f.read().split("\n") if l.startswith("qemu-system-x86_64 ")]
    return "# scratch lock (tests/host/scratch_repo.py)\n%s\n%s\n" % ("\n".join(qemu), git_line or git_lock_line())


def mutant_patch(old, new, path, title):
    diff = difflib.unified_diff(old.splitlines(keepends=True), new.splitlines(keepends=True),
                                "a/" + path, "b/" + path)
    return "%s\nApplied by make target MUTANT=... (test data).\n\n%s" % (title, "".join(diff))


class ScratchRepo:
    def __init__(self, root, minimal_env=False):
        self.root = root
        self.minimal_env = minimal_env   # T-01e (R282 condition 3)
        self.home = os.path.join(root, "home")
        self.repo = os.path.join(root, "repo")
        self.tools = os.path.join(root, "tools")    # T-01c: the planted folder, first on PATH (plant())
        self.sdp = os.path.join(root, "sdp")
        self.qnx_host = os.path.join(self.sdp, "host", "linux", "x86_64")
        self.sdp_bin = os.path.join(self.qnx_host, "usr", "bin")
        self.sdp_common_bin = os.path.join(self.sdp, "host", "common", "bin")
        self.elf = os.path.join(self.sdp, "fake-qnx-elf.bin")
        self.qnx_target = os.path.join(self.sdp, "target", "qnx")   # T-01e (plan 1.5.4)
        self.traceprinter = os.path.join(self.qnx_target, "x86_64", "usr", "bin", "traceprinter")
        # T-07b (design section (c)): HAM's three SDP files, which the lab and matrix images stage
        self.ham_files = {"ham": os.path.join(self.qnx_target, "x86_64", "usr", "sbin", "ham"),
                          "hamctrl": os.path.join(self.qnx_target, "x86_64", "usr", "sbin", "hamctrl"),
                          "libham.so.2": os.path.join(self.qnx_target, "x86_64", "usr", "lib", "libham.so.2")}
        for rel in COPIED:
            self.copy_in(rel)
        for rel in COPIED_IF_PRESENT:
            if os.path.exists(os.path.join(REPO, rel)):
                self.copy_in(rel)
        for rel, text in FILES.items():
            self.write(rel, text)
        self.write("locks/host-tools.lock", scratch_lock())
        self.write("docs/evidence/T-02/mutants/m1.patch",
                   mutant_patch(HELLO, HELLO.replace("return X;", "return X + 9;"), "target/hello/hello.c",
                                "m1: test mutant"))
        for d in (self.sdp_bin, self.sdp_common_bin, os.path.dirname(self.traceprinter), self.tools, self.home):
            os.makedirs(d)
        with open(self.elf, "wb") as f:
            f.write(qnx_elf_header())
        with open(self.traceprinter, "wb") as f:   # T-01e: the SDP's traceprinter, a QNX-form program
            f.write(qnx_elf_header() + b"fake traceprinter\n")
        os.chmod(self.traceprinter, 0o755)
        for n, hp in self.ham_files.items():   # T-07b: QNX-form programs and a QNX-form shared library
            os.makedirs(os.path.dirname(hp), exist_ok=True)
            with open(hp, "wb") as f:
                f.write((qnx_lib_header() if n.startswith("lib") else qnx_elf_header()) + b"fake " + n.encode() + b"\n")
            os.chmod(hp, 0o755)
        self.tool("qcc", FAKE_QCC)
        self.tool("mkqnximage", FAKE_MKQNXIMAGE)
        self.tool("mkifs", FAKE_MKIFS)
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

    def sdp_path(self, name):
        """T-01c: where the SDP keeps a tool: mkqnximage in host/common/bin, the others in $QNX_HOST/usr/bin."""
        return os.path.join(self.sdp_common_bin if name == "mkqnximage" else self.sdp_bin, name)

    def tool(self, name, text, listed=True):
        """The SDP's copy of a tool (what an honest build uses), then the descriptor rewritten; listed=False leaves
        it out of the descriptor (a tool the SDP did not install). @ELF@ in text names the QNX-form ELF header."""
        p = self.sdp_path(name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text.replace("@ELF@", self.elf))
        os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
        self.write_descriptor(skip=() if listed else (name,))

    def plant(self, name, text):
        """T-01c: a tool in the folder first on PATH (the planting place of plan F1); no descriptor lists it."""
        p = os.path.join(self.tools, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
        return p

    def write_descriptor(self, skip=()):
        """T-01c: the fake SDP's package descriptor, as the SDP's own (plan F7): each file of $QNX_HOST/usr/bin and
        host/common/bin with its SHA-512 (base64), named relative to the SDP's top folder."""
        assets = []
        for d in (self.sdp_bin, self.sdp_common_bin):
            for n in sorted(os.listdir(d)):
                p = os.path.join(d, n)
                if n in skip or not os.path.isfile(p):
                    continue
                with open(p, "rb") as f:
                    digest = base64.b64encode(hashlib.sha512(f.read()).digest()).decode()
                assets.append({"name": os.path.relpath(p, self.sdp).replace(os.sep, "/"), "digestSHA512": digest})
        # T-01e (plan 1.5.4): the target tree's traceprinter, listed as the real SDP's descriptor lists it (F3); a test
        # that replaces the file calls write_descriptor() again, or not, to list it or leave the old digest
        tp = self.traceprinter
        if "traceprinter" not in skip and os.path.isfile(tp) and not os.path.islink(tp):
            with open(tp, "rb") as f:
                digest = base64.b64encode(hashlib.sha512(f.read()).digest()).decode()
            assets.append({"name": os.path.relpath(tp, self.sdp).replace(os.sep, "/"), "digestSHA512": digest})
        for n, hp in sorted(getattr(self, "ham_files", {}).items()):   # T-07b: HAM's files, listed as the SDP lists them
            if n not in skip and os.path.isfile(hp) and not os.path.islink(hp):
                with open(hp, "rb") as f:
                    digest = base64.b64encode(hashlib.sha512(f.read()).digest()).decode()
                assets.append({"name": os.path.relpath(hp, self.sdp).replace(os.sep, "/"), "digestSHA512": digest})
        folder = os.path.join(self.sdp, FAKE_PACKAGE)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "AssetDescriptor.json"), "w", encoding="utf-8") as f:
            json.dump({"assets": assets}, f)

    # --- processes ---
    def base_env(self):
        """T-01e (R282 condition 3): the environment a minimal_env repository's processes start from: named
        variables only, nothing of the caller's environment but TMPDIR (where the sandbox lets a test write)."""
        env = {"PATH": "/usr/bin:/bin", "HOME": self.home, "LC_ALL": "C"}
        if os.environ.get("TMPDIR"):
            env["TMPDIR"] = os.environ["TMPDIR"]
        return env

    def env(self, extra=None):
        if self.minimal_env:
            path = os.pathsep.join((self.tools, self.sdp_bin, self.sdp_common_bin, "/usr/bin:/bin"))
            env = dict(self.base_env(), PATH=path, QNX_HOST=self.qnx_host, QNX_TARGET=self.qnx_target)
        else:
            path = os.pathsep.join((self.tools, self.sdp_bin, self.sdp_common_bin, os.environ["PATH"]))
            env = dict(os.environ, PATH=path, QNX_HOST=self.qnx_host, QNX_TARGET=self.qnx_target)
        env.pop("MAKEFLAGS", None)
        env.pop("MAKELEVEL", None)
        for k, v in (extra or {}).items():   # a value of None removes an inherited variable
            if v is None:
                env.pop(k, None)
            else:
                env[k] = v
        return env

    def git_env(self):
        """None (the caller's environment) unless minimal_env: then the base environment and no git config."""
        if not self.minimal_env:
            return None
        return dict(self.base_env(), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null")

    def git(self, *args):
        p = subprocess.run([SYSTEM_GIT if self.minimal_env else "git", "-C", self.repo] + list(args),
                           capture_output=True, text=True, timeout=60, env=self.git_env())
        if p.returncode != 0:
            raise RuntimeError("git %s: %s" % (" ".join(args), p.stderr))
        return p.stdout

    def commit(self, msg):
        subprocess.run([SYSTEM_GIT if self.minimal_env else "git", "-C", self.repo, "-c", "user.name=test", "-c",
                        "user.email=test@example.invalid", "commit", "-q", "--allow-empty", "-m", msg], check=True,
                       capture_output=True, timeout=60, env=self.git_env())

    def run(self, cmd, extra_env=None, cwd=None, executable=None):
        p = subprocess.run(cmd, cwd=cwd or self.repo, env=self.env(extra_env), capture_output=True, text=True,
                           timeout=300, executable=executable)
        return p.returncode, p.stdout + p.stderr

    def make(self, *targets, extra_env=None, cwd=None):
        # T-01e (plan section 2): with minimal_env, the parent make is /usr/bin/make started with argv[0] `make`
        # (never a PATH lookup, which would find a make planted first on PATH)
        return self.run(["make", "--no-print-directory"] + list(targets), extra_env, cwd=cwd,
                        executable="/usr/bin/make" if self.minimal_env else None)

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
