#!/usr/bin/env python3
"""T-04g plan, fact F9 (measurement only; no product code): what a fresh generator clone per run costs, and whether a
content check of its working files (each tracked file's git blob id against the generator commit's tree, read from
this checkout's git; every other entry outside .git counted as extra) sees a changed file and an extra file.

    measure_clone.py REPO GENERATOR WORK

WORK must not exist; it is made, used and removed here. It prints one line per step, with its time in seconds."""

import hashlib
import os
import shutil
import subprocess
import sys
import time


def git(root, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    p = subprocess.run(["git", "--no-replace-objects", "-C", root] + list(args), capture_output=True, env=env,
                       stdin=subprocess.DEVNULL)
    if p.returncode != 0:
        raise SystemExit("git %s: %s" % (" ".join(args), p.stderr.decode("utf-8", "replace").strip()))
    return p.stdout


def tree(repo, gen):
    out = {}
    for ent in git(repo, "ls-tree", "-r", "-z", "--full-tree", gen).split(b"\0"):
        if ent:
            meta, path = ent.split(b"\t", 1)
            mode, typ, oid = meta.decode().split()
            out[path.decode("utf-8", "surrogateescape")] = (mode, typ, oid)
    return out


def blob_id(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def check(clone, want):
    dirs = {"."}
    for p in want:
        d = os.path.dirname(p)
        while d:
            dirs.add(d)
            d = os.path.dirname(d)
    seen, diffs, nbytes = set(), [], 0
    for d, ds, fs in os.walk(clone):
        rel_d = os.path.relpath(d, clone)
        if rel_d == ".":
            ds[:] = [x for x in ds if x != ".git"]
        for n in ds + fs:
            rel = os.path.normpath(os.path.join(rel_d, n))
            full = os.path.join(clone, rel)
            if rel in dirs and os.path.isdir(full) and not os.path.islink(full):
                continue
            if rel not in want:
                diffs.append("extra %s" % rel)
                continue
            seen.add(rel)
            mode, typ, oid = want[rel]
            if mode == "120000":
                got = blob_id(os.readlink(full).encode()) if os.path.islink(full) else None
            elif os.path.islink(full) or not os.path.isfile(full):
                got = None
            else:
                with open(full, "rb") as f:
                    data = f.read()
                nbytes += len(data)
                got = blob_id(data)
            if got != oid:
                diffs.append("changed %s" % rel)
    diffs += ["missing %s" % p for p in sorted(set(want) - seen)]
    return diffs, len(seen), nbytes


def main(argv):
    repo, gen, work = argv[1:4]
    os.mkdir(work)                       # exclusive: refuses an existing folder
    dst = os.path.join(work, "repo")
    t = time.monotonic()
    git(repo, "clone", "--quiet", "--shared", "--no-checkout", "--", repo, dst)
    git(dst, "-c", "advice.detachedHead=false", "checkout", "--quiet", "--detach", gen)
    print("clone+checkout %.2f s" % (time.monotonic() - t))
    t = time.monotonic()
    want = tree(repo, gen)
    print("ls-tree %.2f s: %d entries, modes %s" % (time.monotonic() - t, len(want),
                                                     sorted({m for m, _, _ in want.values()})))
    t = time.monotonic()
    diffs, n, nbytes = check(dst, want)
    print("check, fresh clone %.2f s: %d files, %d bytes, %d differences %s" % (time.monotonic() - t, n, nbytes,
                                                                             len(diffs), diffs[:5]))
    with open(os.path.join(dst, "host", "planted.txt"), "w") as f:
        f.write("an untracked file\n")
    with open(os.path.join(dst, "docs", "evidence", "T-04c", "subjects.json"), "ab") as f:
        f.write(b" ")
    os.makedirs(os.path.join(dst, "host", "__pycache__"))
    with open(os.path.join(dst, "host", "__pycache__", "x.cpython-312.pyc"), "wb") as f:
        f.write(b"\0")
    t = time.monotonic()
    diffs, n, nbytes = check(dst, want)
    print("check, three seeded changes %.2f s: %d differences %s" % (time.monotonic() - t, len(diffs), diffs))
    t = time.monotonic()
    shutil.rmtree(work)
    print("remove %.2f s" % (time.monotonic() - t))


if __name__ == "__main__":
    main(sys.argv)
