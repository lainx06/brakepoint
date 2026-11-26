#!/usr/bin/env python3
"""T-01f A5's sandbox trial (plan.md section 4 step 4; CLAUDE.md: try an owner script once, on each branch the owner's
run takes, before it is committed for the owner). T-01e's a5_trial.py with T-01f's paths, and a listed fake host
traceprinter (a5.sh step 8). The builder's sandbox can't
run the SDP's qcc (its licence check), so this runs docs/evidence/T-01f/a5.sh in a clean clone of COMMIT with a fake SDP
in the SDP's layout (tests/host/scratch_repo.py's fake qcc, mkqnximage and mkifs, the fake target tree's listed
traceprinter, a package descriptor), plus:
  - a copy of the SDP's own make (GNU Make 4.4.1, from ~/qnx800, the make the owner's PATH finds first) as
    <QNX_HOST>/usr/bin/make, listed in the descriptor, so the builds take the SDP-make branch of make-id (R270);
  - MAKEFLAGS=-I<QNX_BASE>/target/qnx/usr/include, as qnxsdp-env.sh exports it (R276 condition 1);
  - a fake ntox86_64-objcopy that copies the whole file as the "section" (the fake programs have no sections; equal
    inputs give EQUAL), and a fake x86_64-pc-nto-qnx8.0.0-gcc that prints a version line.
It checks the refusals (a GIT_* variable, no argument, an unknown commit, a tree that is not clean, an existing output
folder, QNX_HOST unset) and one full run. The fake traceprinter is not the real one, so the full run must end a5=FAIL
with exit 1 and A5.4 the only FAIL; a5_check.py is then run again with --traceprinter set to the fake's package and
SHA-256, which must print a5=PASS. Every process runs with an environment built here (R282 condition 3): PATH, HOME (a
trial folder, shown <trial-home>), LC_ALL, TMPDIR, QNX_HOST, QNX_TARGET, MAKEFLAGS. Usage, from the repository root:
  python3 -I -B docs/evidence/T-01f/a5_trial.py COMMIT FIX_COMMIT [--overlay]
COMMIT is the commit whose a5.sh is tried (the evidence commit); FIX_COMMIT the argument a5.sh gets. --overlay (the
try before the commit) copies this checkout's a5.sh and a5_check.py into the clone as a scratch commit on COMMIT. Scratch under the
fixed folder build/t01f/a5-trial/ (removed first). One line per case, `TRIAL PASS|FAIL <case>`; exit 0 when all pass."""

import hashlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
from scratch_repo import ScratchRepo  # noqa: E402

SDP_MAKE = os.path.expanduser("~/qnx800/host/linux/x86_64/usr/bin/make")
FAKE_OBJCOPY = '#!/bin/sh\n# fake objcopy: -O binary --only-section=S IN OUT -> OUT is a copy of IN\nfor a in "$@"; do in=$out; out=$a; done\ncp -- "$in" "$out"\n'
# a host traceprinter stand-in (tests/host/test_t01e_paste_sdp.py's form): two version lines, then the input's bytes
FAKE_TRACEPRINTER = r'''#!/bin/sh
in='' out=''
while [ $# -gt 0 ]; do
  case "$1" in -f) in=$2; shift 2 ;; -o) out=$2; shift 2 ;; *) shift ;; esac
done
{
  echo "TRACEPRINTER version 1.02"
  echo "TRACEPARSER LIBRARY version 1.02"
  od -An -tx1 -v "$in"
} > "$out"
exit 0
'''
FAKE_GCC = '#!/bin/sh\necho "x86_64-pc-nto-qnx8.0.0-gcc (fake, the A5 trial) 12.2.0"\n'


def main(argv):
    overlay = argv[2:] == ["--overlay"]
    if len(argv) != 2 + overlay:
        print(__doc__)
        return 2
    commit, fix = argv[:2]
    base = os.path.join(REPO, "build", "t01f", "a5-trial")
    if os.path.exists(base):
        shutil.rmtree(base)
    os.makedirs(base)
    s = ScratchRepo(os.path.join(base, "fake"), minimal_env=True)          # only its fake SDP is used
    trial_home = os.path.join(base, "home")
    os.makedirs(trial_home)
    shutil.copy2(SDP_MAKE, os.path.join(s.sdp_bin, "make"))
    for name, text in (("ntox86_64-objcopy", FAKE_OBJCOPY), ("x86_64-pc-nto-qnx8.0.0-gcc", FAKE_GCC),
                       ("traceprinter", FAKE_TRACEPRINTER)):   # T-01f: the host traceprinter for step 8, listed
        p = os.path.join(s.sdp_bin, name)
        with open(p, "w") as f:
            f.write(text)
        os.chmod(p, 0o755)
    s.write_descriptor()
    clone = os.path.join(base, "repo")
    nogit = {"PATH": "/usr/bin:/bin", "HOME": trial_home, "LC_ALL": "C"}   # built here (R282 condition 3)
    if os.environ.get("TMPDIR"):
        nogit["TMPDIR"] = os.environ["TMPDIR"]
    subprocess.run(["/usr/bin/git", "clone", "-q", "--no-local", REPO, clone], check=True, env=nogit, timeout=300)
    subprocess.run(["/usr/bin/git", "-C", clone, "-c", "advice.detachedHead=false", "checkout", "-q", commit],
                   check=True, env=nogit, timeout=300)
    if overlay:
        for n in ("a5.sh", "a5_check.py"):
            shutil.copy2(os.path.join(HERE, n), os.path.join(clone, "docs", "evidence", "T-01f", n))
        subprocess.run(["/usr/bin/git", "-C", clone, "add", "docs/evidence/T-01f"], check=True, env=nogit, timeout=60)
        subprocess.run(["/usr/bin/git", "-C", clone, "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                        "commit", "-q", "-m", "scratch: a5.sh before its commit"], check=True, env=nogit, timeout=60)
        print("overlay: this checkout's a5.sh and a5_check.py, as a scratch commit on %s" % commit)
    env = dict(nogit, QNX_HOST=s.qnx_host, QNX_TARGET=s.qnx_target,
               MAKEFLAGS="-I" + os.path.join(s.sdp, "target", "qnx", "usr", "include"),
               PATH=os.pathsep.join((s.sdp_bin, s.sdp_common_bin, "/usr/bin", "/bin")))
    a5 = ["bash", os.path.join(clone, "docs", "evidence", "T-01f", "a5.sh")]
    out_dir = os.path.join(clone, "build", "t01f", "a5")
    results = []
    home = os.path.expanduser("~")

    def shown(t):   # a5.sh writes the trial home as ~: shown <trial-home> (R220); the trial folder <trial>; then ~
        return t.replace("~/", "<trial-home>/").replace(base, "<trial>").replace(home, "~")

    def case(name, cmd, want_rc, needle, e=None, cwd=clone):
        p = subprocess.run(cmd, cwd=cwd, env=e or env, capture_output=True, text=True, timeout=3000,
                           stdin=subprocess.DEVNULL)
        text = shown(p.stdout + p.stderr)
        ok = p.returncode == want_rc and needle in text
        results.append(ok)
        print("TRIAL %s %s: exit %d (want %d), %r %s" % ("PASS" if ok else "FAIL", name, p.returncode, want_rc,
                                                           needle, "found" if needle in text else "NOT found"))
        if not ok:
            print("  " + text[-2000:].replace("\n", "\n  "))
        return text

    case("a GIT_* variable set", a5 + [fix], 2, "GIT_* variables are set", e=dict(env, GIT_DIR="/nowhere"))
    case("QNX_HOST unset", a5 + [fix], 2, "QNX_HOST/QNX_TARGET are not set",
         e={k: v for k, v in env.items() if k != "QNX_HOST"})
    case("no argument", a5, 2, "usage: bash docs/evidence/T-01f/a5.sh <fix commit>")
    case("an unknown commit", a5 + ["0" * 40], 2, "no commit")
    with open(os.path.join(clone, "README.untracked-trial"), "w") as f:
        f.write("x\n")
    case("a tree that is not clean", a5 + [fix], 2, "the tree is not clean")
    os.remove(os.path.join(clone, "README.untracked-trial"))
    os.makedirs(out_dir)
    case("an output folder that exists", a5 + [fix], 2, "exists (an earlier run's output)")
    os.rmdir(out_dir)
    # K4 under the SDP's make (a fact T-01e's trial found, T-01e stop-a5.md): GNU Make 4.4.1 takes a -f file
    # given in MAKEFLAGS from the environment *in place of* the repository's Makefile (4.3, the suite's make, ignores
    # it). The repository's Makefile is then never read, so none of its recipes runs and nothing is built or stamped:
    # checked here by the other file being read and no build stamp written
    other = os.path.join(base, "other.mk")
    with open(other, "w") as f:
        f.write("$(info OTHER_MK_READ)\n")
    case("K4 under the SDP's make: MAKEFLAGS=-f <other.mk> from the environment reads only other.mk",
         ["make", "-C", clone, "target"], 0, "OTHER_MK_READ", e=dict(env, MAKEFLAGS="-f " + other))
    stamped = os.path.exists(os.path.join(clone, "build", "target", "build-stamp.txt"))
    results.append(not stamped)
    print("TRIAL %s K4 under the SDP's make: no build stamp written: %s" % ("PASS" if not stamped else "FAIL",
                                                                         not stamped))
    subprocess.run(["/usr/bin/git", "-C", clone, "clean", "-q", "-fdx", "--", "build"], env=nogit, timeout=60)
    text = case("the full run (the SDP's make, the SDP's MAKEFLAGS): a5=FAIL from A5.4 only (a fake traceprinter)",
                a5 + [fix], 1, "a5=FAIL")
    fails = [l for l in text.splitlines() if l.startswith("A5.") and " FAIL " in l]
    ok = len(fails) == 1 and fails[0].startswith("A5.4 FAIL ")
    results.append(ok)
    print("TRIAL %s the full run's only FAIL is A5.4: %r" % ("PASS" if ok else "FAIL", [f[:60] for f in fails]))
    with open(s.traceprinter, "rb") as f:
        fake_sha = hashlib.sha256(f.read()).hexdigest()
    case("a5_check.py --traceprinter <the fake's package and SHA-256> on the full run's output",
         ["python3", "-I", "-B", os.path.join(clone, "docs", "evidence", "T-01f", "a5_check.py"), out_dir,
          "--traceprinter", "com.example.scratch.sdp 1.0.0", fake_sha], 0, "a5=PASS")
    print("--- the full run's a5.txt (the home folder as ~, the trial folder as <trial>):")
    with open(os.path.join(out_dir, "a5.txt"), encoding="utf-8", errors="replace") as f:
        print(shown(f.read()).rstrip())
    with open(os.path.join(out_dir, "green-stamp.txt"), encoding="utf-8", errors="replace") as f:
        make_lines = [l for l in f.read().split("\n") if l.startswith("make_")]
    print("--- the green stamp's make lines: " + " | ".join(shown(l) for l in make_lines))
    del text
    print("trial: %d of %d PASS" % (sum(results), len(results)))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
