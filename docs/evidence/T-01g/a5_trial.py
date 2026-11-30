#!/usr/bin/env python3
"""T-01g A5's sandbox trial (plan.md section 4 steps 3 and 4; CLAUDE.md: try an owner script once, on each branch the
owner's run takes, before it is committed for the owner). T-01f's a5_trial.py (docs/evidence/T-01f/a5_trial.py) with
T-01g's paths and the owner's T-01g environment. The builder's sandbox can't run the SDP's qcc (its licence check), so
this runs docs/evidence/T-01g/a5.sh in a clean clone of COMMIT with a fake SDP in the SDP's layout
(tests/host/scratch_repo.py's fake qcc, mkqnximage and mkifs, the fake target tree's listed traceprinter and a
tracelogger, a package descriptor), plus:
  - a copy of the SDP's own make (GNU Make 4.4.1, from ~/qnx800) as <QNX_HOST>/usr/bin/make, listed in the
    descriptor: a5.sh runs every make as $QNX_HOST/usr/bin/make (R316 Q5), so the builds take make-id's SDP branch;
  - a fake ntox86_64-objcopy that copies the whole file as the "section" (the fake programs have no sections; equal
    inputs give EQUAL), and a fake x86_64-pc-nto-qnx8.0.0-gcc that prints a version line;
  - QNX_CONFIGURATION and QNX_CONFIGURATION_EXCLUSIVE set to a trial folder (qnxsdp-env.sh sets both).
It checks the refusals (a GIT_* variable, MAKEFLAGS set, QNX_CONFIGURATION unset, no argument, an unknown commit, a
tree that is not clean, an existing output folder) and one full run, which must end a5=PASS with exit 0 and every
A5.n line a PASS. Then R316's added item: docs/evidence/T-01g/manifest_read.py on the full run's
green-manifest-matrix.txt (its git_commit is FIX_COMMIT, a commit of this repository). Every process runs with an
environment built here (R282 condition 3): PATH, HOME (a trial folder, shown <trial-home>), LC_ALL, TMPDIR, the four
QNX_ variables. Usage, from the repository root:
  python3 -I -B docs/evidence/T-01g/a5_trial.py COMMIT FIX_COMMIT [--overlay]
COMMIT is the commit whose a5.sh is tried (the evidence commit); FIX_COMMIT the argument a5.sh gets. --overlay (the
try before the commit) copies this checkout's a5.sh, a5_check.py and manifest_read.py into the clone as a scratch
commit on COMMIT. Scratch under the fixed folder build/t01g/a5-trial/ (removed first). One line per case, `TRIAL
PASS|FAIL <case>`; exit 0 when all pass."""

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
FAKE_GCC = '#!/bin/sh\necho "x86_64-pc-nto-qnx8.0.0-gcc (fake, the A5 trial) 12.2.0"\n'
FILES = ("a5.sh", "a5_check.py", "manifest_read.py")


def main(argv):
    overlay = argv[2:] == ["--overlay"]
    if len(argv) != 2 + overlay:
        print(__doc__)
        return 2
    commit, fix = argv[:2]
    base = os.path.join(REPO, "build", "t01g", "a5-trial")
    if os.path.exists(base):
        shutil.rmtree(base)
    os.makedirs(base)
    s = ScratchRepo(os.path.join(base, "fake"), minimal_env=True)          # only its fake SDP is used
    trial_home = os.path.join(base, "home")
    conf = os.path.join(base, "qnx-configuration")
    os.makedirs(trial_home)
    os.makedirs(conf)
    shutil.copy2(SDP_MAKE, os.path.join(s.sdp_bin, "make"))
    for name, text in (("ntox86_64-objcopy", FAKE_OBJCOPY), ("x86_64-pc-nto-qnx8.0.0-gcc", FAKE_GCC)):
        p = os.path.join(s.sdp_bin, name)
        with open(p, "w") as f:
            f.write(text)
        os.chmod(p, 0o755)
    tl = os.path.join(s.qnx_target, "x86_64", "usr", "sbin", "tracelogger")
    os.makedirs(os.path.dirname(tl), exist_ok=True)
    with open(tl, "w", encoding="ascii") as f:   # the matrix traces rows: the image hashes the SDP's tracelogger
        f.write("fake tracelogger\n")
    s.write_descriptor()
    clone = os.path.join(base, "repo")
    nogit = {"PATH": "/usr/bin:/bin", "HOME": trial_home, "LC_ALL": "C"}   # built here (R282 condition 3)
    if os.environ.get("TMPDIR"):
        nogit["TMPDIR"] = os.environ["TMPDIR"]
    subprocess.run(["/usr/bin/git", "clone", "-q", "--no-local", REPO, clone], check=True, env=nogit, timeout=300)
    subprocess.run(["/usr/bin/git", "-C", clone, "-c", "advice.detachedHead=false", "checkout", "-q", commit],
                   check=True, env=nogit, timeout=300)
    if overlay:
        for n in FILES:
            shutil.copy2(os.path.join(HERE, n), os.path.join(clone, "docs", "evidence", "T-01g", n))
        subprocess.run(["/usr/bin/git", "-C", clone, "add", "docs/evidence/T-01g"], check=True, env=nogit, timeout=60)
        subprocess.run(["/usr/bin/git", "-C", clone, "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                        "commit", "-q", "-m", "scratch: a5.sh before its commit"], check=True, env=nogit, timeout=60)
        print("overlay: this checkout's %s, as a scratch commit on %s" % (", ".join(FILES), commit))
    env = dict(nogit, QNX_HOST=s.qnx_host, QNX_TARGET=s.qnx_target, QNX_CONFIGURATION=conf,
               QNX_CONFIGURATION_EXCLUSIVE=conf,
               PATH=os.pathsep.join((s.sdp_bin, s.sdp_common_bin, "/usr/bin", "/bin")))
    a5 = ["bash", os.path.join(clone, "docs", "evidence", "T-01g", "a5.sh")]
    out_dir = os.path.join(clone, "build", "t01g", "a5")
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
    case("MAKEFLAGS set (as qnxsdp-env.sh leaves it)", a5 + [fix], 2, "MAKEFLAGS is set in this shell",
         e=dict(env, MAKEFLAGS="-I" + os.path.join(s.sdp, "target", "qnx", "usr", "include")))
    case("QNX_CONFIGURATION unset", a5 + [fix], 2, "QNX_CONFIGURATION is not set",
         e={k: v for k, v in env.items() if k != "QNX_CONFIGURATION"})
    case("no argument", a5, 2, "usage: bash docs/evidence/T-01g/a5.sh <fix commit>")
    case("an unknown commit", a5 + ["0" * 40], 2, "no commit")
    with open(os.path.join(clone, "README.untracked-trial"), "w") as f:
        f.write("x\n")
    case("a tree that is not clean", a5 + [fix], 2, "the tree is not clean")
    os.remove(os.path.join(clone, "README.untracked-trial"))
    os.makedirs(out_dir)
    case("an output folder that exists", a5 + [fix], 2, "exists (an earlier run's output)")
    os.rmdir(out_dir)
    text = case("the full run (the SDP's make by its full path, env -i, no MAKEFLAGS): a5=PASS", a5 + [fix], 0,
                "a5=PASS")
    lines = [l for l in text.splitlines() if l.startswith("A5.")]
    ok = len(lines) == 7 and all(" PASS " in l for l in lines)
    results.append(ok)
    print("TRIAL %s the full run's seven A5 lines all PASS: %d lines, %d PASS" % (
        "PASS" if ok else "FAIL", len(lines), sum(" PASS " in l for l in lines)))
    case("R316: manifest_read.py on the full run's green-manifest-matrix.txt (the checker side's readers)",
         ["python3", "-I", "-B", os.path.join(clone, "docs", "evidence", "T-01g", "manifest_read.py"),
          os.path.join(out_dir, "green-manifest-matrix.txt"), "reference"], 0, "manifest_read=PASS", e=nogit)
    print("--- the full run's a5.txt (the home folder as ~, the trial folder as <trial>):")
    with open(os.path.join(out_dir, "a5.txt"), encoding="utf-8", errors="replace") as f:
        print(shown(f.read()).rstrip())
    p = subprocess.run(["python3", "-I", "-B", os.path.join(clone, "docs", "evidence", "T-01g", "manifest_read.py"),
                        os.path.join(out_dir, "green-manifest-matrix.txt"), "reference"], env=nogit,
                       capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
    print("--- manifest_read.py's output on it:")
    print(shown(p.stdout + p.stderr).rstrip())
    print("trial: %d of %d PASS" % (sum(results), len(results)))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
