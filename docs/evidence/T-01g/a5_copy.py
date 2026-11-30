#!/usr/bin/env python3
"""T-01g A5 (NEXT 52, plan section 4 step 5): copy the owner's build/t01g/a5/ into docs/evidence/T-01g/a5/, the clone
folders start/ and green/ left out, with the home folder written as ~ in every file, the byte copies included (HOME is
read as data and replaced by bytes.replace, never pasted into program text: R282 Q5). Records, into
docs/evidence/T-01g/a5/copy.txt: each file's lines holding the home folder before the copy, its size and SHA-256 before
and after; then runs a5_check.py on the copy and compares its A5.n and a5= lines with those at the end of the owner's
a5.txt. T-01f's a5_copy.py with T-01g's paths, T-01g's byte copies (a5.sh's cp -p: the stamps and the manifests) and
eight check lines (A5.1-A5.7 and a5=).
Usage, from the repository root:  python3 -I -B docs/evidence/T-01g/a5_copy.py
Refuses (exit 2) when HOME is not an absolute path, the source is missing or holds anything but regular files and the
two clone folders, a file is empty, or the destination exists. Exit 0 when a5_check.py on the copy exits 0 and prints
the same lines as the owner's a5.txt; 1 otherwise."""

import hashlib
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(REPO, "build", "t01g", "a5")
DST = os.path.join(HERE, "a5")
CLONES = ("start", "green")
# a5.sh's byte copies (cp -p): the stamps and the manifests
BYTE_COPIES = ("start-target-stamp.txt", "start-matrix-stamp.txt", "green-target-stamp.txt", "green-manifest-none.txt",
               "green-manifest-matrix.txt", "green-matrix-stamp.txt")
CHECK_LINES = 8


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def check_lines(text):
    return [l for l in text.splitlines() if l.startswith("A5.") or l.startswith("a5=")]


def main():
    home = os.environ.get("HOME", "").rstrip("/")
    if not home or not os.path.isabs(home):
        print("a5_copy: refusing: HOME is not an absolute path")
        return 2
    if not os.path.isdir(SRC):
        print("a5_copy: refusing: no build/t01g/a5/ (the owner's A5 output)")
        return 2
    if os.path.lexists(DST):
        print("a5_copy: refusing: docs/evidence/T-01g/a5/ exists")
        return 2
    names = sorted(os.listdir(SRC))
    files = []
    for n in names:
        p = os.path.join(SRC, n)
        if n in CLONES and os.path.isdir(p) and not os.path.islink(p):
            continue
        if os.path.islink(p) or not os.path.isfile(p):
            print("a5_copy: refusing: %s is not a regular file" % n)
            return 2
        files.append(n)
    missing = [n for n in BYTE_COPIES + ("a5.txt",) if n not in files]
    if missing:
        print("a5_copy: refusing: missing %s" % " ".join(missing))
        return 2
    for n in files:
        if os.path.getsize(os.path.join(SRC, n)) == 0:
            print("a5_copy: refusing: %s is empty" % n)
            return 2
    os.makedirs(DST)
    hb = home.encode()
    out = ["# T-01g A5: the owner's build/t01g/a5/ (NEXT 52), copied by the builder with a5_copy.py; the clone "
           "folders %s are not copied (full clones)" % " and ".join(f + "/" for f in CLONES),
           "## the home folder written as ~ in every file (HOME read as data, bytes.replace); per file: lines holding "
           "the home folder before the copy, size and SHA-256 before and after (byte copies marked)"]
    for n in files:
        with open(os.path.join(SRC, n), "rb") as f:
            data = f.read()
        new = data.replace(hb, b"~")
        with open(os.path.join(DST, n), "xb") as f:
            f.write(new)
        with open(os.path.join(DST, n), "rb") as f:
            back = f.read()
        if back != new:
            print("a5_copy: %s: the copy does not read back as written" % n)
            return 1
        out.append("##   %-26s home_lines=%d bytes %d -> %d sha256 %s -> %s %s%s" % (
            n, sum(hb in l for l in data.split(b"\n")), len(data), len(back), sha256(data), sha256(back),
            "SAME" if data == back else "CHANGED", " (byte copy)" if n in BYTE_COPIES else ""))
    with open(os.path.join(DST, "a5.txt"), encoding="utf-8") as f:
        owner = check_lines(f.read())
    p = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "a5_check.py"), DST], capture_output=True,
                       text=True, timeout=120, stdin=subprocess.DEVNULL)
    mine = check_lines(p.stdout)
    out.append("## a5_check.py on the copy (python3 -I -B docs/evidence/T-01g/a5_check.py docs/evidence/T-01g/a5):")
    out += p.stdout.rstrip("\n").splitlines()
    same = len(owner) == CHECK_LINES and mine == owner
    out.append("## exit %d; %d lines, the owner's a5.txt %d lines (want %d): %s" % (
        p.returncode, len(mine), len(owner), CHECK_LINES, "SAME" if same else "DIFFERENT"))
    text = "\n".join(out).replace(home, "~") + "\n"
    with open(os.path.join(DST, "copy.txt"), "x", encoding="utf-8") as f:
        f.write(text)
    sys.stdout.write(text)
    return 0 if p.returncode == 0 and same else 1


if __name__ == "__main__":
    sys.exit(main())
