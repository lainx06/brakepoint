#!/usr/bin/env python3
"""T-01g: each condition of a5_check.py shown failing once (CLAUDE.md, T-01 M5), on a scratch copy of the A5 trial's
output (build/t01g/a5-trial/repo/build/t01g/a5/, left in place by a5_trial.py). T-01f's a5check_seeds.py idea
(docs/evidence/T-01f/a5check_seeds.py), with T-01g's conditions. Each seed changes one file of a fresh copy (under the
fixed folder build/t01g/a5-seeds/, removed first and at the end) and must give a5=FAIL with exactly its condition
FAIL; the control (the copy unchanged) must give a5=PASS. Then manifest_read.py (R316's item) on the copy's
green-manifest-matrix.txt: unchanged it must print manifest_read=PASS; each of three seeds must make it exit 1 with its
named line. One line per seed, then `a5check_seeds: N wrong`.

  python3 -I -B docs/evidence/T-01g/a5check_seeds.py
"""

import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(ROOT, "build", "t01g", "a5-trial", "repo", "build", "t01g", "a5")
WORK = os.path.join(ROOT, "build", "t01g", "a5-seeds")
CHECK = os.path.join(HERE, "a5_check.py")
FILES = ("a5.txt", "start-image-matrix.txt", "green-manifest-none.txt", "green-matrix-ctl.txt",
         "green-matrix-stamp.txt", "green-manifest-matrix.txt", "green-matrix-bin.sha256", "green-matrix-stage-bin.txt",
         "start-target-stamp.txt", "start-target-bin.sha256", "green-target-stamp.txt", "green-target-bin.sha256",
         "sections.txt")


def sub(old, new, count=1):
    def f(text):
        if text.count(old) < 1:
            raise ValueError("seed text not found: %r" % old[:60])
        return text.replace(old, new, count)
    return f


def first_program_line(text):
    return next(l for l in text.split("\n") if l.startswith("program_sha256 "))


# (seed, its condition, file, change)
SEEDS = [
    ("start make target exit 1", 1, "a5.txt", sub("start_target_exit=0", "start_target_exit=1")),
    ("start make matrix-ctl exit 2", 1, "a5.txt", sub("start_matrix_ctl_exit=0", "start_matrix_ctl_exit=2")),
    ("start make image PROFILE=matrix exit 0", 2, "a5.txt", sub("start_image_matrix_exit=2", "start_image_matrix_exit=0")),
    ("the refusal line gone", 2, "start-image-matrix.txt",
     sub("the stamp names the program reference twice", "the stamp names the program reference")),
    ("a start deploy manifest", 2, "a5.txt", sub("start_manifest=absent", "start_manifest=present")),
    ("green make image PROFILE=none exit 2", 3, "a5.txt", sub("green_image_none_exit=0", "green_image_none_exit=2")),
    ("the PROFILE=none manifest empty", 3, "green-manifest-none.txt", lambda t: ""),
    ("green make matrix-ctl exit 2", 4, "a5.txt", sub("green_matrix_ctl_exit=0", "green_matrix_ctl_exit=2")),
    ("the calibration line gone", 4, "green-matrix-ctl.txt",
     sub("the calibration build: reference is the lab's own binary", "the calibration build: reference is")),
    ("a second reference line in the stamp", 5, "green-matrix-stamp.txt",
     lambda t: t + [l for l in t.split("\n") if re.match(r"^program_sha256 \S+ reference$", l)][0] + "\n"),
    ("matrix_ctl_bin_sha256 another hash", 5, "green-matrix-stamp.txt",
     lambda t: re.sub(r"(?m)^matrix_ctl_bin_sha256=[0-9a-f]{64}$", "matrix_ctl_bin_sha256=" + "0" * 64, t)),
    ("stage/bin holds hello too", 5, "green-matrix-stage-bin.txt", lambda t: "hello\n" + t),
    ("the manifest's stage/bin/reference line another hash", 5, "green-manifest-matrix.txt",
     lambda t: re.sub(r"(?m)^[0-9a-f]{64}(  stage/bin/reference)$", "0" * 64 + r"\1", t)),
    ("a start program line removed", 6, "start-target-stamp.txt", lambda t: t.replace(first_program_line(t) + "\n", "", 1)),
    ("a green file's hash changed", 6, "green-target-bin.sha256", lambda t: "0" * 64 + t[64:]),
    ("a section DIFF", 7, "sections.txt", sub(".text=EQUAL", ".text=DIFF")),
    ("a program missing in start", 7, "sections.txt", lambda t: re.sub(r"(?m)^(section \S+):.*$", r"\1: MISSING in start", t, count=1)),
]


READ = os.path.join(HERE, "manifest_read.py")
MANIFEST_SEEDS = [
    ("control", lambda t: t, "manifest_read=PASS"),
    ("matrix_ctl_bin_sha256 another hash", lambda t: re.sub(r"(?m)^matrix_ctl_bin_sha256=[0-9a-f]{64}$",
                                                            "matrix_ctl_bin_sha256=" + "0" * 64, t),
     "matrix: the manifest's matrix_ctl_bin_sha256 is not its stage/bin/reference hash"),
    ("the stage/bin/simd line removed", lambda t: re.sub(r"(?m)^[0-9a-f]{64}  stage/bin/simd\n", "", t),
     "manifest_sha(manifest, 'stage/bin/simd') = None"),
    ("git_commit not a commit of this repository", lambda t: re.sub(r"(?m)^git_commit=[0-9a-f]{40}$",
                                                                    "git_commit=" + "0" * 40, t),
     "is not a commit of this repository"),
]


def run(folder):
    p = subprocess.run([sys.executable, "-I", "-B", CHECK, folder], capture_output=True, text=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, stdin=subprocess.DEVNULL)
    fails = [int(m.group(1)) for m in re.finditer(r"(?m)^A5\.(\d+) FAIL ", p.stdout)]
    verdict = re.findall(r"(?m)^a5=(PASS|FAIL)$", p.stdout)
    return p.returncode, fails, verdict


def fresh():
    if os.path.lexists(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)
    for n in FILES:
        shutil.copy2(os.path.join(SRC, n), os.path.join(WORK, n))
    return WORK


def main():
    missing = [n for n in FILES if not os.path.isfile(os.path.join(SRC, n)) or os.path.getsize(os.path.join(SRC, n)) == 0]
    if missing:
        print("a5check_seeds: the trial's output lacks %s (run a5_trial.py first)" % " ".join(missing))
        return 2
    wrong = 0
    try:
        rc, fails, verdict = run(fresh())
        ok = rc == 0 and fails == [] and verdict == ["PASS"]
        wrong += not ok
        print("control (the trial's output unchanged): exit %d, FAIL lines %s, a5=%s: %s" % (
            rc, fails, "".join(verdict), "OK" if ok else "WRONG"))
        for name, n, f, change in SEEDS:
            w = fresh()
            p = os.path.join(w, f)
            with open(p, encoding="utf-8", errors="surrogateescape") as fh:
                text = fh.read()
            new = change(text)
            with open(p, "w", encoding="utf-8", errors="surrogateescape") as fh:
                fh.write(new)
            rc, fails, verdict = run(w)
            ok = new != text and rc == 1 and fails == [n] and verdict == ["FAIL"]
            wrong += not ok
            print("seed A5.%d %-52s (%s): exit %d, FAIL lines %s, a5=%s: %s" % (
                n, name, f, rc, fails, "".join(verdict), "OK" if ok else "WRONG"))
        covered = sorted({n for _, n, _, _ in SEEDS})
        ok = covered == list(range(1, 8))
        wrong += not ok
        print("conditions with a seed: %s: %s" % (covered, "OK" if ok else "WRONG"))
        # manifest_read.py (R316's item) on the trial's matrix manifest: the control passes; each seed fails it
        for name, change, needle in MANIFEST_SEEDS:
            w = fresh()
            p = os.path.join(w, "green-manifest-matrix.txt")
            with open(p, encoding="utf-8") as fh:
                text = fh.read()
            new = change(text)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(new)
            q = subprocess.run([sys.executable, "-I", "-B", READ, p, "reference"], capture_output=True, text=True,
                               timeout=300, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": os.environ["HOME"]},
                               stdin=subprocess.DEVNULL)
            want = 0 if name == "control" else 1
            ok = (new != text or name == "control") and q.returncode == want and needle in q.stdout
            wrong += not ok
            print("manifest_read %-46s: exit %d (want %d), %r %s: %s" % (
                name, q.returncode, want, needle, "found" if needle in q.stdout else "NOT found", "OK" if ok else "WRONG"))
    finally:
        if os.path.lexists(WORK):
            shutil.rmtree(WORK)
    print("a5check_seeds: %d wrong" % wrong)
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
