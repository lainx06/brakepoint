#!/usr/bin/env python3
"""T-04f: copy one a7.sh run's records into the repository (R294 QA2, R295).

Usage: python3 -I -B copy_a7_run.py OUT RUN DEST

  OUT   the a7.sh output folder (OUT/a7-log/, OUT/crashlab/ the clone)
  RUN   the lab run's folder name in the clone, lab-<UTC time>, under docs/evidence/T-04f/runs/
  DEST  a folder that does not exist yet; gets a7-log/, run/ and copy.txt

a7-log/: each file, with the home folder written as ~ (str.replace on the bytes: data, never program text).
run/: each file byte for byte; refused if any holds the home folder's path, since a changed byte would break the
run's own hashes (deploy-manifest.sha256, serial-raw.sha256).
copy.txt: per file, the source's SHA-256, the copy's SHA-256, its size and how many home paths were replaced.
Then every copied file is scanned for the home path and for the login name as a whole word; a hit fails (exit 1)
and names the file, never the login. Exit 0 when all is copied and the scan is clean, 2 on a refusal.
"""
import hashlib
import os
import pwd
import re
import sys


def refuse(msg):
    print(f"copy_a7_run refused: {msg}")
    sys.exit(2)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def files_under(top):
    out = []
    for d, dirs, names in os.walk(top):
        dirs.sort()
        for n in sorted(names):
            p = os.path.join(d, n)
            if os.path.islink(p) or not os.path.isfile(p):
                refuse(f"not a plain file: {os.path.relpath(p, top)}")
            out.append(os.path.relpath(p, top))
    return out


def main():
    if len(sys.argv) != 4:
        refuse("usage: copy_a7_run.py OUT RUN DEST")
    out, run, dest = sys.argv[1:]
    if not re.fullmatch(r"lab-[0-9]{8}T[0-9]{6}Z", run):
        refuse("RUN is not lab-<UTC time>")
    home = os.environ.get("HOME", "")
    if not home.startswith("/") or home == "/":
        refuse("HOME is not an absolute folder")
    home_b = home.encode()
    login_re = re.compile(rb"(?<![A-Za-z0-9_])" + re.escape(pwd.getpwuid(os.getuid()).pw_name.encode())
                          + rb"(?![A-Za-z0-9_])")
    log_src = os.path.join(out, "a7-log")
    run_src = os.path.join(out, "crashlab", "docs", "evidence", "T-04f", "runs", run)
    for p in (log_src, run_src):
        if not os.path.isdir(p):
            refuse(f"missing folder {p.replace(home, '~', 1) if p.startswith(home) else p}")
    if os.path.lexists(dest):
        refuse("DEST exists")
    plan = [("a7-log", log_src, f, True) for f in files_under(log_src)]
    plan += [("run", run_src, f, False) for f in files_under(run_src)]
    for part, top, rel, _ in plan:
        b = open(os.path.join(top, rel), "rb").read()
        if not b and part == "a7-log":
            refuse(f"{part}/{rel} is empty")
    rows = []
    for part, top, rel, replace in plan:
        b = open(os.path.join(top, rel), "rb").read()
        n = b.count(home_b)
        if n and not replace:
            refuse(f"{part}/{rel} holds the home folder's path; copying it unchanged would publish it")
        c = b.replace(home_b, b"~") if replace else b
        target = os.path.join(dest, part, rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "xb") as f:
            f.write(c)
        if open(target, "rb").read() != c:
            refuse(f"{part}/{rel}: the copy reads back different")
        rows.append((f"{part}/{rel}", sha(b), sha(c), len(c), n))
    with open(os.path.join(dest, "copy.txt"), "x") as f:
        f.write("# T-04f copy_a7_run.py: path, source sha256, copy sha256, copy size in bytes, home paths replaced\n")
        f.write(f"# OUT={out.replace(home, '~', 1) if out.startswith(home) else out} RUN={run}\n")
        for r in rows:
            f.write(f"{r[0]} {r[1]} {r[2]} {r[3]} home_replaced={r[4]}\n")
        f.write(f"files={len(rows)} a7-log={sum(1 for r in rows if r[0].startswith('a7-log/'))} "
                f"run={sum(1 for r in rows if r[0].startswith('run/'))} "
                f"run_byte_identical={sum(1 for r in rows if r[0].startswith('run/') and r[1] == r[2])}\n")
    bad = 0
    for p in files_under(dest):
        b = open(os.path.join(dest, p), "rb").read()
        if home_b in b or login_re.search(b):
            print(f"copy_a7_run SCAN FAIL {p}: holds the home path or the login name")
            bad = 1
    print(f"copy_a7_run: files={len(rows)} scan={'FAIL' if bad else 'clean'} (home path, login name as a word)")
    sys.exit(bad)


if __name__ == "__main__":
    main()
