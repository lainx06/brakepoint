#!/usr/bin/env python3
"""T-04d milestone 1 (plan.md section 1.1, "Re-checks"; R148's pattern, no QEMU): the changed run gate on every
committed run, against the run gate of this card's start.

    recheck_r165.py NEW_COMMIT [--old OLD_COMMIT]

Two clean clones (`git clone --no-local`, tags included) under build/r165-recheck/: old OLD_COMMIT (default 88b5dc9)
and new NEW_COMMIT. In each, host/a6_check.py runs on every card's committed runs folder (docs/evidence/<card>/runs),
every GIT_* variable removed, no bytecode written. CHECK lines:
  - for every runs folder, the two outputs are byte-identical (the same A6 PASS / A6 FAIL lines and the same reasons,
    the kept failing records included), with the old and new exit codes printed;
  - every run of verify.sh's run list (docs/verify-runs.txt) and every committed matrix run is A6 PASS on new;
  - in the new clone, host/freeze_check.py . T-04d names checker-v6 (the newest checker tag, before the owner's
    checker-v7) and lists the run gate's changed files, which only the owner's checker-v7 baseline and tag resolve;
  - ./verify.sh --evidence-only in the new clone exits 0 with one SAME line per listed run.
Exit 0 only if every CHECK passes. The clones are removed at the end (paths guarded)."""

import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
ROOT = os.path.join(REPO, "build", "r165-recheck")
bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    bad += 0 if ok else 1


def env():
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


def sh(args, cwd=REPO, timeout=600, ok=(0,)):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, env=env(), timeout=timeout)
    if p.returncode not in ok:
        raise SystemExit("failed: %s\n%s%s" % (" ".join(args), p.stdout, p.stderr))
    return p


def clone(name, commit):
    d = os.path.join(ROOT, name)
    assert d.startswith(ROOT + os.sep)
    if os.path.isdir(d):
        shutil.rmtree(d)
    sh(["git", "clone", "--quiet", "--no-local", REPO, d])
    sh(["git", "-C", d, "checkout", "--quiet", "--detach", commit])
    return d


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    old = "88b5dc9"
    if "--old" in argv:
        old = argv[argv.index("--old") + 1]
        args.remove(old)
    if len(args) != 1:
        print(__doc__)
        return 2
    new_c = sh(["git", "rev-parse", args[0] + "^{commit}"]).stdout.strip()
    old_c = sh(["git", "rev-parse", old + "^{commit}"]).stdout.strip()
    os.makedirs(ROOT, exist_ok=True)
    print("re-check R165: old %s, new %s" % (old_c, new_c))
    do, dn = clone("old", old_c), clone("new", new_c)
    cards = sorted(c for c in os.listdir(os.path.join(dn, "docs", "evidence"))
                   if os.path.isdir(os.path.join(dn, "docs", "evidence", c, "runs")))
    new_out = {}
    for card in cards:
        runs = "docs/evidence/%s/runs" % card
        po = sh([sys.executable, "-I", "-B", "host/a6_check.py", runs], cwd=do, timeout=3000, ok=(0, 1))
        pn = sh([sys.executable, "-I", "-B", "host/a6_check.py", runs], cwd=dn, timeout=3000, ok=(0, 1))
        n = len(re.findall(r"(?m)^A6 (?:PASS|FAIL) run=", pn.stdout))
        passed = len(re.findall(r"(?m)^A6 PASS run=\S+ \(acceptance\)$", pn.stdout))
        check(po.stdout == pn.stdout and po.stderr == pn.stderr and po.returncode == pn.returncode,
              "%s: a6 old and new give byte-identical output (%d run line(s), %d acceptance PASS; exit old %d, new %d)"
              % (runs, n, passed, po.returncode, pn.returncode))
        new_out[card] = pn.stdout
    with open(os.path.join(dn, "docs", "verify-runs.txt"), encoding="utf-8") as f:
        listed = [l.split()[0] for l in f if l.strip() and not l.startswith("#")]
    for run in listed:
        card, rid = run.split("/")[2], run.rsplit("/", 1)[1]
        check(re.search(r"(?m)^A6 PASS run=%s \(acceptance\)$" % re.escape(rid), new_out.get(card, "")) is not None,
              "verify.sh's run %s: A6 PASS on new" % rid)
    for card in cards:
        for rid in sorted(os.listdir(os.path.join(dn, "docs", "evidence", card, "runs"))):
            if rid.startswith("matrix-"):
                check(re.search(r"(?m)^A6 PASS run=%s \(acceptance\)$" % re.escape(rid), new_out[card]) is not None,
                      "matrix run %s/%s: A6 PASS on new" % (card, rid))
    pf = sh([sys.executable, "-I", "-B", "host/freeze_check.py", ".", "T-04d"], cwd=dn, ok=(0, 1))
    print("$ python3 -I -B host/freeze_check.py . T-04d   (new clone; exit %d)" % pf.returncode)
    print(pf.stdout.rstrip())
    v6 = sh(["git", "rev-parse", "checker-v6^{commit}"], cwd=dn).stdout.strip()
    check(pf.stdout.startswith("lab_freeze=none\nlab_freeze_changed_files=none\nchecker_v6=%s\n" % v6) and
          "changed checker_v6 host/a6_check.py" in pf.stdout,
          "the freeze check names checker-v6 (the newest tag before the owner's checker-v7) and the changed run gate")
    pv = subprocess.run(["bash", "./verify.sh", "--evidence-only"], cwd=dn, capture_output=True, text=True, env=env(),
                        timeout=3000)
    same = len(re.findall(r"(?m)^\S+  a6 PASS  .*verdicts EQUAL  replay SAME$", pv.stdout))
    print("$ ./verify.sh --evidence-only   (new clone; exit %d)" % pv.returncode)
    print("\n".join(l[:200] for l in pv.stdout.splitlines()[-12:]))
    check(pv.returncode == 0 and same == len(listed), "verify.sh --evidence-only on new: exit 0, %d of %d SAME" % (
        same, len(listed)))
    for d in (do, dn):
        shutil.rmtree(d)
    print("re-check R165: %s" % ("every CHECK passed" if not bad else "%d CHECK(s) failed" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
