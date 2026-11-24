#!/usr/bin/env python3
"""T-01d plan, section 0: facts measured on the start commit's Makefile and host scripts, in scratch repositories with
the fake SDP (tests/host/scratch_repo.py). No QEMU, no real QNX tool, no network; nothing in this repository is
written. Usage, from the repository root:  python3 -I -B docs/evidence/T-01d/facts.py
Each fact prints one line: its tag, what was run, make's exit status and what was observed. The scratch folder is
printed as <scratch>. A variable that comes from the environment is set here, from Python (never a bash GROUPS=)."""

import hashlib
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
from scratch_repo import FAKE_MKQNXIMAGE, FAKE_QCC, ScratchRepo  # noqa: E402

FAKE_RUNNER = '#!/bin/sh\necho "runner $* make_cmd=$CRASHLAB_MAKE_CMD" >> "@LOG@"\n'
LOGGING = '#!/bin/sh\necho "%s $*" >> "@LOG@"\n'


class Fact:
    def __init__(self, root):
        self.root = root
        self.r = ScratchRepo(os.path.join(root, "s"))
        self.logs = os.path.join(root, "logs")
        os.makedirs(self.logs)

    def log(self, name):
        return os.path.join(self.logs, name + ".log")

    def lines(self, name):
        p = self.log(name)
        if not os.path.exists(p):
            return []
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.read().splitlines()

    def script(self, rel, text, name):
        """An executable file at rel (relative to the scratch root) that logs to name's log."""
        p = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text.replace("@LOG@", self.log(name)))
        os.chmod(p, 0o755)
        return p

    def runner(self):
        """A fake host/qemu-run.sh, committed in the scratch repository, that only logs its arguments."""
        self.r.write("host/qemu-run.sh", FAKE_RUNNER.replace("@LOG@", self.log("runner")))
        os.chmod(self.r.path("host/qemu-run.sh"), 0o755)
        self.r.write("target/tests/fixtures/a.scn", "scenario a\n")
        self.r.git("add", "-A")
        self.r.commit("fake runner and one fixture")

    def show(self, text):
        return text.replace(self.root, "<scratch>")


def fact(tag, what, f, rc, observed):
    print("%s %s: make exit %s; %s" % (tag, what, rc, f.show(observed)))


def l1(f):
    f.r.tool("qcc", FAKE_QCC.replace("out='' src=''", 'echo "qcc $*" >> "%s"\nout=\'\' src=\'\'' % f.log("qcc")))
    rc, out = f.r.make("target", "QCCFLAGS=-Vgcc_ntox86_64 -DINJECTED_BY_CALLER")
    rc2, out2 = f.r.make("image", "PROFILE=hello")
    flags = [l for l in f.r.manifest().split("\n") if l.startswith("qcc_flags=")]
    used = sum("-DINJECTED_BY_CALLER" in l for l in f.lines("qcc"))
    fact("L1", "make target QCCFLAGS='-Vgcc_ntox86_64 -DINJECTED_BY_CALLER', then make image PROFILE=hello", f,
         "%d, %d" % (rc, rc2), "qcc calls with the caller's flag: %d of %d; the manifest's %s"
         % (used, len(f.lines("qcc")), flags))


def l3(f):
    f.runner()
    evil = f.script("tools/evil-runner", LOGGING % "evil", "evil")
    rc, out = f.r.make("lab", "RUN=" + evil)
    fact("L3", "make lab RUN=<scratch>/tools/evil-runner (a fake host/qemu-run.sh in the scratch repository)", f, rc,
         "evil-runner ran %d time(s) %s; the fake runner ran %d time(s)"
         % (len(f.lines("evil")), f.lines("evil"), len(f.lines("runner"))))


def p1(f):
    env = {"GIT_DIR": os.path.join(f.root, "elsewhere")}
    rc0, out0 = f.r.make("target", extra_env=env)
    refused = "GIT_DIR is set" in out0
    rc, out = f.r.make("target", "-o", "git-guard", "-o", "require-qnx", extra_env=env)
    fact("P1", "GIT_DIR=<scratch>/elsewhere in the environment: make target, then make target -o git-guard "
         "-o require-qnx", f, "%d, %d" % (rc0, rc),
         "the first refused naming GIT_DIR: %s; the second wrote a stamp: %s"
         % (refused, os.path.exists(f.r.path("build/target/build-stamp.txt"))))


def p2(f):
    rc, out = f.r.make("target", "--eval=$(info EVAL_PARSE_TIME_RAN)", "--eval=evilpre: ; @echo EVAL_RECIPE_RAN",
                       "--eval=target: evilpre")
    fact("P2", "make target --eval='$(info ...)' --eval='evilpre: ; @echo ...' --eval='target: evilpre'", f, rc,
         "parse-time text ran: %s; the added prerequisite's recipe ran: %s; stamp written: %s"
         % ("EVAL_PARSE_TIME_RAN" in out, "EVAL_RECIPE_RAN" in out,
            os.path.exists(f.r.path("build/target/build-stamp.txt"))))


def p3(f):
    f.runner()
    rc, out = f.r.make("-n", "boot-test")
    built = os.path.exists(f.r.path("build/target/build-stamp.txt"))
    fact("P3a", "make -n boot-test (fake runner)", f, rc, "the runner ran: %s; a build stamp exists: %s"
         % (f.lines("runner"), built))
    rc, out = f.r.make("target")
    f.r.append("target/hello/hello.c", "/* changed, not committed */\n")
    open(f.log("runner"), "w").close()
    rc2, out2 = f.r.make("-i", "boot-test")
    fact("P3b", "make target; then a change to target/hello/hello.c; then make -i boot-test", f, "%d, %d" % (rc, rc2),
         "the build refused: %s; the runner then ran: %s"
         % ("differ from HEAD's blobs" in out2, f.lines("runner")))


def p4(f):
    rc, out = f.r.make("target")
    m1 = os.path.join(f.root, "marker-profile")
    rc1, out1 = f.r.make("image", "PROFILE=$(shell touch %s)" % m1)
    m2 = os.path.join(f.root, "marker-mutant")
    rc2, out2 = f.r.make("target", "MUTANT=$$(touch %s)" % m2)
    m3 = os.path.join(f.root, "marker-run")
    rc3, out3 = f.r.make("ktrace-decode", "RUN=$$(touch %s)" % m3)
    fact("P4a", "make image 'PROFILE=$(shell touch <marker>)' (make text in an input)", f, rc1,
         "marker made: %s" % os.path.exists(m1))
    fact("P4b", "make target 'MUTANT=$$(touch <marker>)' (shell text pasted into the recipe)", f, rc2,
         "marker made: %s" % os.path.exists(m2))
    fact("P4c", "make ktrace-decode 'RUN=$$(touch <marker>)' (shell text pasted into the recipe)", f, rc3,
         "marker made: %s" % os.path.exists(m3))


def p5(f):
    fake = f.script("tools/fake-make", LOGGING % "make", "make")
    rc, out = f.r.make("deploy", extra_env={"MAKE": fake})
    fact("P5", "MAKE=<scratch>/tools/fake-make in the environment: make deploy", f, rc,
         "the fake make ran %d time(s) %s; a build stamp exists: %s; origin of MAKE: environment"
         % (len(f.lines("make")), f.lines("make"),
            os.path.exists(f.r.path("build/target/build-stamp.txt"))))


def p6(f):
    f.r.tool("mkqnximage", FAKE_MKQNXIMAGE.replace("#!/bin/sh", "#!/bin/bash"))   # the real one is a bash script
    env = {"BASH_FUNC_mkifs%%": '() { printf "IFS_FROM_A_FUNCTION\\n" > "$1"; }',
           "BASH_FUNC_grep%%": '() { echo "grep $*" >> "%s"; /usr/bin/grep "$@"; }' % f.log("grepfn")}
    rc, out = f.r.make("target", extra_env=env)
    rc2, out2 = f.r.make("image", "PROFILE=hello", extra_env=env)
    ifs = open(f.r.path("build/image/output/ifs.bin"), encoding="utf-8", errors="replace").read() \
        if os.path.exists(f.r.path("build/image/output/ifs.bin")) else None
    fact("P6a", "exported bash functions grep and mkifs (BASH_FUNC_*%%, set from Python); mkqnximage a bash script "
         "as the SDP's: make target, then make image PROFILE=hello", f, "%d, %d" % (rc, rc2),
         "grep calls in the recipes that went to the function: %d; ifs.bin holds %r"
         % (len(f.lines("grepfn")), ifs))
    rc3, out3 = f.r.make("target", extra_env={"SHELLOPTS": "xtrace", "PS4": "$(echo PS4 >> %s)+ " % f.log("ps4")})
    fact("P6b", "SHELLOPTS=xtrace and PS4='$(echo ... >> <log>)' in the environment: make target", f, rc3,
         "the PS4 command ran %d time(s)" % len(f.lines("ps4")))


def main():
    head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    with open(os.path.join(REPO, "Makefile"), "rb") as fh:
        mk = hashlib.sha256(fh.read()).hexdigest()
    make = subprocess.run(["make", "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    print("# T-01d facts (plan section 0): HEAD %s, Makefile sha256 %s, make on PATH: %s, bash %s" % (
        head, mk, make, subprocess.run(["bash", "-c", "echo $BASH_VERSION"], capture_output=True,
                                       text=True).stdout.strip()))
    for fn in (l1, l3, p1, p2, p3, p4, p5, p6):
        with tempfile.TemporaryDirectory() as t:
            try:
                fn(Fact(t))
            except Exception as e:   # a fact that could not be measured is printed as such
                print("%s: NOT MEASURED (%s: %s)" % (fn.__name__.upper(), type(e).__name__, str(e).replace(t, "<scratch>")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
