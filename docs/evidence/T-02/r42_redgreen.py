#!/usr/bin/env python3
"""T-02 R42/R43: the red and green runs of Codex round 2's findings, each in a fresh scratch clone (sandbox, host only).

Usage: r42_redgreen.py FINDING MODE
  FINDING  r2-03 | r2-02 | src-stamp | r2-01
  MODE     base: a fresh clone of this repository's HEAD (the commit before the fix);
           work: a fresh clone of HEAD with this checkout's changed or new files under OVERLAY copied over it (the
                 fix; each copied file is listed with its sha256).
Prints the commands it runs and their output. Paths inside the scratch directory print as <tmp>. Git runs here with
every GIT_* variable removed (as the checks' callers do since R43); the names removed are printed.
"""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OVERLAY = ("host", "tests/host", "docs/evidence/T-02/s5-plant-check.sh", "docs/evidence/T-02/acceptance-checks.sh",
           "Makefile")
T02 = ("features-20261112T153435Z", "secpol-20261112T153549Z", "trace-20261112T153655Z")
GIT_NAMES = sorted(k for k in os.environ if k.startswith("GIT_"))
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def sh(cmd, cwd, tmp, env=None, show=None):
    """Run cmd; print it (or `show`) and its output, scrubbed; return (rc, output)."""
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env or ENV, timeout=1200)
    out = (r.stdout + r.stderr).replace(tmp, "<tmp>")
    print("$ " + (show or " ".join(cmd)).replace(tmp, "<tmp>"))
    return r.returncode, out


def changed_files():
    r = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--untracked-files=all", "--"] + list(OVERLAY),
                       capture_output=True, text=True, env=ENV, check=True)
    out = []
    for line in r.stdout.splitlines():
        path = line[3:]
        full = os.path.join(REPO, path)
        if os.path.isfile(full) and not path.endswith(".pyc") and "__pycache__" not in path:
            out.append(path)
    return sorted(out)


def clone(tmp, mode):
    c = os.path.join(tmp, "repo")
    subprocess.run(["git", "clone", "-q", REPO, c], check=True, env=ENV)
    head = subprocess.run(["git", "-C", c, "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                          env=ENV).stdout.strip()
    print("# fresh clone of HEAD %s (%s); GIT_* removed: %s" % (head, mode, " ".join(GIT_NAMES) or "none"))
    if mode == "work":
        for path in changed_files():
            dest = os.path.join(c, path)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy(os.path.join(REPO, path), dest)
            print("# overlay %s sha256 %s" % (path, sha(dest)))
    return c


def edit(path, old, new):
    with open(path, encoding="latin-1", newline="") as f:
        text = f.read()
    if text.count(old) != 1:
        raise SystemExit("r42_redgreen: the edit does not apply (%d matches) in %s" % (text.count(old), path))
    with open(path, "w", encoding="latin-1", newline="") as f:
        f.write(text.replace(old, new))


def r2_03(c, tmp):
    """R2-03: a malformed FEATURE line in the features run (Codex's trailing BROKEN; the wrong-checkout extra line)."""
    line = ("FEATURE resmgr PASS reason=open_read_stat_match path=/dev/fc/rm read_bytes=22 text_match=yes "
            "st_type=S_IFNAM st_size=22\r\n")
    variants = (("unedited copies", None, None),
                ("Codex (round 2): ' BROKEN' after the reason value", line,
                 line.replace("reason=open_read_stat_match ", "reason=open_read_stat_match BROKEN ")),
                ("wrong-checkout R2-03: an extra 'FEATURE resmgr PASS' line after the valid one", line,
                 line + "FEATURE resmgr PASS\r\n"))
    for i, (what, old, new) in enumerate(variants):
        d = os.path.join(tmp, "runs%d" % i)
        for n in T02:
            shutil.copytree(os.path.join(c, "docs", "evidence", "T-02", "runs", n), os.path.join(d, n))
        if old is not None:
            edit(os.path.join(d, T02[0], "serial.log"), old, new)
        print("\n## %s" % what)
        rc, out = sh([sys.executable, "-I", os.path.join(c, "host", "features_table.py")] +
                     [os.path.join(d, n) for n in T02], c, tmp,
                     show="python3 -I host/features_table.py " + " ".join("<tmp>/runs%d/%s" % (i, n) for n in T02))
        rows = [l for l in out.splitlines() if l.startswith("| ") and not l.startswith(("| Feature", "|---"))]
        print("rc=%d; rows: %d PASS, %d INCONCLUSIVE" % (rc, sum("| PASS |" in r for r in rows),
                                                          sum("| INCONCLUSIVE |" in r for r in rows)))
        print("resmgr row: " + next((r for r in rows if r.startswith("| Resource manager")), "(none)")[:300])


FINDINGS = {"r2-03": r2_03}


def main(argv):
    if len(argv) != 2 or argv[0] not in FINDINGS or argv[1] not in ("base", "work"):
        print(__doc__)
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        c = clone(tmp, argv[1])
        FINDINGS[argv[0]](c, tmp)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
