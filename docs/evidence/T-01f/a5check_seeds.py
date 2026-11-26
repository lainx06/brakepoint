#!/usr/bin/env python3
"""T-01f: a5_check.py's two new conditions (A5.8, A5.9) shown failing (CLAUDE.md, T-01 M5: every condition a check
claims to test is in its PASS expression; show that condition failing once). The A5 trial (a5_trial.py) shows both
passing only. This takes the trial's output folder OUT (build/t01f/a5-trial/repo/build/t01f/a5, left by the trial),
copies its text files (not the start/ and green/ clones) to a scratch folder once per seed, plants one fault, and runs
docs/evidence/T-01f/a5_check.py on it with --traceprinter set to the trial's fake traceprinter (the package and SHA-256
the trial's trace manifest names, as the trial's own last case does). Expected: the control prints a5=PASS; each seed
prints a5=FAIL with exactly its named condition FAIL and every other condition PASS. Each seed must change its file
(a seed that changes nothing is WRONG). Every process runs with an environment built here (PATH, LC_ALL).

  python3 -I -B docs/evidence/T-01f/a5check_seeds.py OUT

Scratch under the fixed folder build/t01f/a5check-seeds/ (removed first and at the end). One line per case, then
`a5check_seeds: N wrong`; exit 0 when none is wrong."""

import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CHECK = os.path.join(HERE, "a5_check.py")
TOP = os.path.join(REPO, "build", "t01f", "a5check-seeds")
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}


def sub(pattern, repl):
    """a seed: replace every match of pattern in one file's text"""
    return lambda text: re.sub(pattern, repl, text, flags=re.M)


def drop(pattern):
    """a seed: remove every line that matches pattern"""
    return lambda text: "".join(l for l in text.splitlines(True) if not re.search(pattern, l))


SHA = r"[0-9a-f]{64}"
SEEDS = [   # (name, the condition that must FAIL, file, seed; None removes the file)
    ("the -i line missing from the PATH make's console", 8, "refuse-path.txt", drop(r"the make flag -i is refused")),
    ("refuse-system.txt missing", 8, "refuse-system.txt", None),
    ("/usr/bin/make's -i run exited 0", 8, "a5.txt", sub(r"\brefuse_system_exit=2\b", "refuse_system_exit=0")),
    ("the stamp changed by the PATH make's -i run", 8, "a5.txt",
     sub(r"\b(refuse_path_stamp_after=)" + SHA, r"\g<1>" + "0" * 64)),
    ("no stamp before /usr/bin/make's -i run (none before and after)", 8, "a5.txt",
     sub(r"\b(refuse_system_stamp_(?:before|after)=)" + SHA, r"\g<1>none")),
    ("ktrace-decode exited 2", 9, "a5.txt", sub(r"^green_decode_exit=0$", "green_decode_exit=2")),
    ("decode.txt missing", 9, "green-decode.txt", None),
    ("decode.txt without row= lines", 9, "green-decode.txt", drop(r"^row=")),
    ("decode.txt naming another traceprinter SHA-256", 9, "green-decode.txt",
     sub(r"^(traceprinter_sha256=)" + SHA + "$", r"\g<1>" + "0" * 64)),
    ("a5.txt without the host traceprinter's SHA-256", 9, "a5.txt", drop(r"^host_traceprinter_sha256=")),
]


def copy_out(out, dest):
    os.makedirs(dest)
    for n in sorted(os.listdir(out)):
        p = os.path.join(out, n)
        if os.path.isfile(p):
            shutil.copy2(p, os.path.join(dest, n))


def check(folder, package, sha):
    p = subprocess.run([sys.executable, "-I", "-B", CHECK, folder, "--traceprinter", package, sha], env=ENV,
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
    conds = dict((int(n), v) for n, v in re.findall(r"(?m)^A5\.(\d+) (PASS|FAIL) ", p.stdout))
    final = re.findall(r"(?m)^a5=(PASS|FAIL)$", p.stdout)
    return p.returncode, conds, final


def main(argv):
    if len(argv) != 1 or not os.path.isdir(argv[0]):
        print(__doc__)
        return 2
    out = argv[0]
    with open(os.path.join(out, "green-manifest-trace.txt"), encoding="utf-8") as f:
        man = f.read()
    package = re.findall(r"(?m)^traceprinter_package=(.*)$", man)
    sha = re.findall(r"(?m)^traceprinter_sha256=(%s)$" % SHA, man)
    if len(package) != 1 or len(sha) != 1:
        print("a5check_seeds: the trial's trace manifest does not name one traceprinter")
        return 2
    if os.path.lexists(TOP):
        shutil.rmtree(TOP)
    wrong = 0
    try:
        ctl = os.path.join(TOP, "control")
        copy_out(out, ctl)
        rc, conds, final = check(ctl, package[0], sha[0])
        ok = rc == 0 and final == ["PASS"] and sorted(conds) == list(range(1, 10)) and set(conds.values()) == {"PASS"}
        wrong += not ok
        print("control: exit %d, a5=%s, conditions %s: %s" % (rc, final, " ".join("%d=%s" % kv for kv in
                                                                                 sorted(conds.items())),
                                                              "OK" if ok else "WRONG"))
        for i, (name, want, fname, seed) in enumerate(SEEDS, 1):
            d = os.path.join(TOP, "seed%02d" % i)
            copy_out(out, d)
            p = os.path.join(d, fname)
            with open(p, encoding="utf-8") as f:
                before = f.read()
            if seed is None:
                os.remove(p)
                changed = True
            else:
                after = seed(before)
                changed = after != before
                with open(p, "w", encoding="utf-8") as f:
                    f.write(after)
            rc, conds, final = check(d, package[0], sha[0])
            fails = sorted(n for n, v in conds.items() if v == "FAIL")
            ok = (changed and rc == 1 and final == ["FAIL"] and sorted(conds) == list(range(1, 10))
                  and fails == [want])
            wrong += not ok
            print("seed %2d (%s, %s): exit %d, a5=%s, FAIL %s (want [%d]); file changed: %s: %s" % (
                i, fname, name, rc, final, fails, want, changed, "OK" if ok else "WRONG"))
    finally:
        if os.path.lexists(TOP):
            shutil.rmtree(TOP)
    print("a5check_seeds: %d wrong" % wrong)
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
