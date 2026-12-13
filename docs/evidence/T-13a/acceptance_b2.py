#!/usr/bin/env python3
"""throwaway, not product code (T-13a, NEXT B2, R418's acceptance): runs `./brakepoint explain`, `export` and `doctor`
as R418 names them and checks each result against something the command did not make.
  B1 explain on block L's L1 copy (docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z), row C7, rule K2: exit 0; the
     printed cell is FAIL and the printed sentence is K2's `sentence` in C7.json, and the printed section is C7.md's
     `## K2` section line for line, both from the checker run directly here (`checker/check.py matrix`, its own -B
     wrapper) on a remade copy; an unknown row (Z9) and an unknown rule (K9) each exit 3.
  B2 export: two exports of L1's copy are byte for byte equal; every MANIFEST.sha256 line's hash is its member's, and
     every other member is listed; names sorted, every member's time 0, owner and group 0 with no names; a copy of
     docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z exported, then one byte of its serial.log changed
     (byte 1283, 0x32 to 0x30) and exported again: the two archives' sha256 differ.
  B3 doctor: on this checkout, every line is PASS or FAIL and the exit is 1 exactly when a `verify.sh` line FAILs; the
     repository's tracked status is the same before and after. A scratch copy (git clone --shared of 589f417, the
     commit before the swap, under build/t13a/accb2/, with this tree's `brakepoint` and `cli/brakepoint.py` copied
     in): its doctor, then the same with docs/verify-runs.txt removed: that item's line FAILs and the exit is 1.
Usage (repository root; build/t13a/accb2 must not exist):
    python3 -I -B docs/evidence/T-13a/acceptance_b2.py
Prints each command, its exit and output, then `B<n>=PASS|FAIL <why>` lines; the repository's path is written <repo>.
Writes only build/t13a/accb2/. Exit 0 when every item is PASS, 1 otherwise.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
ACC = os.path.join(REPO, "build", "t13a", "accb2")
L1 = "docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z"
REF = "docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z"
BEFORE_SWAP = "589f417"
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent"), "LANG": "C.UTF-8"}
RESULTS = []


def say(text=""):
    print(str(text).replace(REPO, "<repo>"))


def verdict(item, ok, why):
    RESULTS.append(ok)
    say("%s=%s %s" % (item, "PASS" if ok else "FAIL", why))


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def run(argv, cwd=REPO, show=True):
    say("$ " + " ".join(argv))
    p = subprocess.run(argv, cwd=cwd, env=dict(ENV, TMPDIR=os.path.join(ACC, "tmp")), capture_output=True,
                       text=True, timeout=3600, stdin=subprocess.DEVNULL)
    if show:
        say(p.stdout.rstrip("\n"))
    if p.stderr:
        say("stderr: " + p.stderr.rstrip("\n"))
    say("exit=%d" % p.returncode)
    return p.returncode, p.stdout


def git(*args):
    return subprocess.run(["git"] + list(args), env=ENV, capture_output=True, text=True, timeout=600,
                          stdin=subprocess.DEVNULL)


def direct(run_dir, rows, out):
    w = os.path.join(ACC, "bin", "python3")
    if not os.path.exists(w):
        os.makedirs(os.path.dirname(w))
        with open(w, "w") as f:
            f.write('#!/bin/bash\nexec -a "$0" %s -B "$@"\n' % sys.executable)
        os.chmod(w, 0o755)
    p = subprocess.run([w, "-I", "-B", "checker/check.py", "matrix", run_dir, "--rows", rows, "--out", out], cwd=REPO,
                       env=dict(ENV, TMPDIR=os.path.join(ACC, "tmp")), capture_output=True, timeout=3600,
                       stdin=subprocess.DEVNULL)
    return p.returncode


def remade(src, dest_parent):
    dest = os.path.join(dest_parent, os.path.basename(src))
    shutil.copytree(os.path.join(REPO, src), dest)
    if not os.path.exists(os.path.join(dest, "serial.log")):
        os.rename(os.path.join(dest, "serial-log.txt"), os.path.join(dest, "serial.log"))
    return dest


def section(md, rule):
    out = None
    for line in md.split("\n"):
        if line.startswith("## "):
            if out is not None:
                break
            if line.split(" ")[1] == rule:
                out = []
        if out is not None:
            out.append(line)
    while out and out[-1] == "":
        out.pop()
    return out or []


def b1():
    say("# B1 explain")
    code, out = run(["./brakepoint", "explain", L1, "C7", "K2"])
    rc = direct(remade(L1, os.path.join(ACC, "b1")), "C7", os.path.join(ACC, "b1", "out"))
    with open(os.path.join(ACC, "b1", "out", "C7.json"), encoding="utf-8") as f:
        k2 = [r for r in json.load(f)["rules"] if r["rule"] == "K2"]
    with open(os.path.join(ACC, "b1", "out", "C7.md"), encoding="utf-8") as f:
        sec = section(f.read(), "K2")
    say("B1 direct checker exit=%d; C7.json K2: verdict %s, sentence %r; C7.md's K2 section: %d lines" % (
        rc, k2[0]["verdict"] if k2 else None, k2[0]["sentence"] if k2 else None, len(sec)))
    cell = len(k2) == 1 and k2[0]["verdict"] == "FAIL" and \
        ("The checker's cell: FAIL\nThe checker's sentence: %s\n" % k2[0]["sentence"]) in out
    same_section = len(sec) > 3 and ("\n".join(sec) + "\n") in out
    row_code, _ = run(["./brakepoint", "explain", L1, "Z9", "K2"])
    rule_code, _ = run(["./brakepoint", "explain", L1, "C7", "K9"])
    verdict("B1", code == 0 and rc == 0 and cell and same_section and row_code == 3 and rule_code == 3,
            "(explain exit %d; cell FAIL and K2's sentence as C7.json gives them: %s; the K2 section as C7.md gives it: "
            "%s; unknown row exit %d, unknown rule exit %d)" % (code, cell, same_section, row_code, rule_code))


def manifest_check(path):
    with tarfile.open(path) as t:
        members = t.getmembers()
        names = [m.name for m in members]
        man = [n for n in names if n.endswith("/MANIFEST.sha256")]
        lines = [l for l in t.extractfile(man[0]).read().decode().split("\n") if l] if len(man) == 1 else []
        bad = [l for l in lines if hashlib.sha256(t.extractfile(l.split("  ", 1)[1]).read()).hexdigest() !=
               l.split("  ", 1)[0]]
        listed = {l.split("  ", 1)[1] for l in lines}
    unlisted = sorted(set(names) - listed - set(man))
    fixed = {(m.mtime, m.uid, m.gid, m.uname, m.gname) for m in members} == {(0, 0, 0, "", "")}
    return len(man) == 1 and not bad and not unlisted, names == sorted(names) and fixed, len(lines), len(names)


def b2():
    say("# B2 export")
    os.makedirs(os.path.join(ACC, "b2"))
    a, b = os.path.join(ACC, "b2", "l1-a.tar"), os.path.join(ACC, "b2", "l1-b.tar")
    ca, _ = run(["./brakepoint", "export", L1, "--out", a])
    cb, _ = run(["./brakepoint", "export", L1, "--out", b])
    with open(a, "rb") as f:
        da = f.read()
    with open(b, "rb") as f:
        db = f.read()
    equal = len(da) > 0 and da == db
    say("B2 sha256 %s  l1-a.tar (%d bytes); %s  l1-b.tar (%d bytes); byte for byte equal: %s" % (
        sha(a), len(da), sha(b), len(db), equal))
    ok_man, ok_form, n_lines, n_members = manifest_check(a)
    say("B2 manifest: %d lines for %d members; every hash its member's and every other member listed: %s; names "
        "sorted, times 0, owners 0 with no names: %s" % (n_lines, n_members, ok_man, ok_form))
    runs = os.path.join(ACC, "b2", "runs")
    os.makedirs(runs)
    ref = remade(REF, runs)
    x1, x2 = os.path.join(ACC, "b2", "ref-1.tar"), os.path.join(ACC, "b2", "ref-2.tar")
    c1, _ = run(["./brakepoint", "export", ref, "--out", x1], show=False)
    p = os.path.join(ref, "serial.log")
    with open(p, "rb") as f:
        data = f.read()
    assert data[1283:1284] == b"\x32", "byte 1283 is not 0x32"
    with open(p, "wb") as f:
        f.write(data[:1283] + b"\x30" + data[1284:])
    say("B2 changed byte 1283 of the copy's serial.log, 0x32 to 0x30")
    c2, _ = run(["./brakepoint", "export", ref, "--out", x2], show=False)
    differ = sha(x1) != sha(x2)
    say("B2 sha256 %s  ref-1.tar; %s  ref-2.tar; differ: %s" % (sha(x1), sha(x2), differ))
    verdict("B2", (ca, cb, c1, c2) == (0, 0, 0, 0) and equal and ok_man and ok_form and differ,
            "(exits %d %d %d %d; two exports equal: %s; manifest: %s; fixed names, times and owners: %s; a changed "
            "byte gives another archive: %s)" % (ca, cb, c1, c2, equal, ok_man, ok_form, differ))


def doctor_ok(code, out):
    lines = out.split("\n")[:-1]
    form = bool(lines) and all(l.startswith(("doctor: PASS ", "doctor: FAIL ")) for l in lines[:-1])
    bad = [l for l in lines if l.startswith("doctor: FAIL verify.sh")]
    return form and code == (1 if bad else 0), bad


def b3():
    say("# B3 doctor")
    before = git("-C", REPO, "status", "--porcelain", "--untracked-files=no").stdout
    code, out = run(["./brakepoint", "doctor"])
    after = git("-C", REPO, "status", "--porcelain", "--untracked-files=no").stdout
    here_ok, here_bad = doctor_ok(code, out)
    say("B3 this checkout: exit %d; verify.sh lines that FAIL: %d; tracked status the same before and after: %s" % (
        code, len(here_bad), before == after))
    clone = os.path.join(ACC, "b3", "clone")
    os.makedirs(os.path.dirname(clone))
    g1 = git("clone", "-q", "--shared", REPO, clone)
    g2 = git("-C", clone, "checkout", "-q", "--detach", BEFORE_SWAP)
    say("B3 scratch copy: git clone --shared, checkout %s: exits %d %d" % (BEFORE_SWAP, g1.returncode, g2.returncode))
    os.makedirs(os.path.join(clone, "cli"), exist_ok=True)
    shutil.copy2(os.path.join(REPO, "brakepoint"), os.path.join(clone, "brakepoint"))
    shutil.copy2(os.path.join(REPO, "cli", "brakepoint.py"), os.path.join(clone, "cli", "brakepoint.py"))
    c0, o0 = run([os.path.join(clone, "brakepoint"), "doctor"], cwd=clone)
    ok0, bad0 = doctor_ok(c0, o0)
    os.remove(os.path.join(clone, "docs", "verify-runs.txt"))
    say("B3 planted: docs/verify-runs.txt removed from the scratch copy")
    c1, o1 = run([os.path.join(clone, "brakepoint"), "doctor"], cwd=clone)
    ok1, bad1 = doctor_ok(c1, o1)
    want = "doctor: FAIL verify.sh: docs/verify-runs.txt is in the checkout (verify.sh names it)"
    new = sorted(set(o1.split("\n")) - set(o0.split("\n")))
    say("B3 lines of the planted run not in the first: %r" % new)
    verdict("B3", here_ok and before == after and g1.returncode == g2.returncode == 0 and ok0 and c0 == 0 and ok1 and
            c1 == 1 and want in o1.split("\n"),
            "(this checkout: exit %d, lines and exit agree: %s, %d verify.sh FAIL; scratch copy: exit %d; planted "
            "missing docs/verify-runs.txt: its line FAILs: %s, exit %d)" % (code, here_ok, len(here_bad), c0,
                                                                         want in o1.split("\n"), c1))


def main():
    if os.path.lexists(ACC):
        print("acceptance_b2: build/t13a/accb2 exists: remove it first", file=sys.stderr)
        return 2
    os.makedirs(os.path.join(ACC, "tmp"))
    say("HEAD %s" % git("-C", REPO, "rev-parse", "HEAD").stdout.strip())
    for p in ("brakepoint", "cli/brakepoint.py", "checker/check.py", "docs/evidence/T-13a/acceptance_b2.py"):
        say("sha256 %s  %s" % (sha(os.path.join(REPO, p)), p))
    b1()
    b2()
    b3()
    say("ACCEPTANCE_B2=%s (%d items)" % ("PASS" if all(RESULTS) and len(RESULTS) == 3 else "FAIL", len(RESULTS)))
    return 0 if all(RESULTS) and len(RESULTS) == 3 else 1


if __name__ == "__main__":
    sys.exit(main())
