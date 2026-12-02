"""docs/evidence/P-03/copy_records.py: copy run and suite records from build/p03/ into docs/evidence/P-03/, the home
folder written as ~ and TMPDIR as <tmpdir>, replaced as data (T-01e). The plan commit used the same code as a scratch
file (build/p03/copy_records.py); committed from the red commit on (T-04f: a check's code is committed).
Usage: python3 -I -B docs/evidence/P-03/copy_records.py SRC DST [SRC DST ...]   (DST must not exist)"""
import os
import sys

home = os.environ.get("HOME", "").rstrip("/")
tmpd = os.environ.get("TMPDIR", "").rstrip("/")
args = sys.argv[1:]
assert args and len(args) % 2 == 0, "pairs of SRC DST"
for src, dst in zip(args[::2], args[1::2]):
    assert os.path.getsize(src) > 0, src
    assert not os.path.exists(dst), "exists: " + dst
    with open(src, encoding="utf-8", errors="strict") as f:
        t = f.read()
    nh = t.count(home) if home else 0
    nt = t.count(tmpd) if tmpd else 0
    if tmpd:
        t = t.replace(tmpd, "<tmpdir>")
    if home:
        t = t.replace(home, "~")
    with open(dst, "x", encoding="utf-8") as f:
        f.write(t)
    print("%s: copied with the home folder written as ~ (%d time(s)) and TMPDIR as <tmpdir> (%d time(s))"
          % (os.path.basename(dst), nh, nt))
