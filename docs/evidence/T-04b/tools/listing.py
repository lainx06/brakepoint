"""T-04b scope 3-5 (docs/evidence/T-04b/tools/): the file listing the package and hand-back checks share.

A listing has one line per regular file, sorted by path: `<sha256>  <size>  <relative path>`. Paths use "/", never
start with "/", and have no "." or ".." part. A folder whose listing is made holds only regular files and folders
(a symbolic link or any other kind of file refuses). T-04c: a folder that cannot be listed refuses (S4), and folders()
lists every folder, so a check can refuse an extra one, empty or not (R147 F-7); a listing file keeps its form (files
only), whose folders are exactly the parents of its paths (parents())."""

import hashlib
import os
import re

LINE_RE = re.compile(r"^([0-9a-f]{64})  (\d+)  ((?!/)(?!.*(?:^|/)\.\.?(?:/|$))[^\s]+)$")


class Bad(Exception):
    pass


def make(root):
    """[(path, size, sha256)] of every file below root, sorted by path. Refuses a link or another kind of file."""
    if not os.path.isdir(root) or os.path.islink(root):
        raise Bad("%s is not a folder" % root)
    out = []
    for top, dirs, names in os.walk(root, onerror=raise_walk_error):   # T-04c S4: an unlistable folder refuses
        for d in dirs:
            if os.path.islink(os.path.join(top, d)):
                raise Bad("%s is a symbolic link" % os.path.relpath(os.path.join(top, d), root))
        for n in names:
            p = os.path.join(top, n)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            if os.path.islink(p) or not os.path.isfile(p):
                raise Bad("%s is not a regular file" % rel)
            with open(p, "rb") as f:
                data = f.read()
            out.append((rel, len(data), hashlib.sha256(data).hexdigest()))
    return sorted(out)


def raise_walk_error(e):
    """T-04c S4: os.walk's default ignores a folder it cannot list, hiding its entries; here that refuses."""
    raise Bad("%s cannot be listed (%s)" % (e.filename, e.strerror))


def folders(root):
    """T-04c R147 F-7: every folder below root (not root itself), as relative paths with "/", sorted. A folder that
    cannot be listed, a link or any other kind of entry refuses, as make() refuses them."""
    if not os.path.isdir(root) or os.path.islink(root):
        raise Bad("%s is not a folder" % root)
    out = []
    for top, dirs, names in os.walk(root, onerror=raise_walk_error):
        for d in dirs:
            p = os.path.join(top, d)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            if os.path.islink(p):
                raise Bad("%s is a symbolic link" % rel)
            out.append(rel)
        for n in names:
            p = os.path.join(top, n)
            if os.path.islink(p) or not os.path.isfile(p):
                raise Bad("%s is not a regular file" % os.path.relpath(p, root).replace(os.sep, "/"))
    return sorted(out)


def parents(paths):
    """The folders a set of file paths implies: every proper prefix of each path, sorted."""
    out = set()
    for p in paths:
        parts = p.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            out.add("/".join(parts[:i]))
    return sorted(out)


def text(entries):
    return "".join("%s  %d  %s\n" % (sha, size, rel) for rel, size, sha in entries)


def read(path):
    """The entries of a listing file. Refuses a missing or empty file, a malformed line, a repeated or unsorted path."""
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        raise Bad("%s is missing or empty" % path)
    out = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            m = LINE_RE.match(line.rstrip("\n"))
            if m is None:
                raise Bad("%s line %d is not `<sha256>  <size>  <path>`" % (path, i))
            out.append((m.group(3), int(m.group(2)), m.group(1)))
    paths = [e[0] for e in out]
    if paths != sorted(set(paths)):
        raise Bad("%s repeats a path or is not sorted by path" % path)
    return out


def compare(want, got):
    """The differences between two listings (each [(path, size, sha)]), as sentences; [] when equal."""
    w, g = {e[0]: e for e in want}, {e[0]: e for e in got}
    p = ["missing: %s" % x for x in sorted(set(w) - set(g))]
    p += ["not listed: %s" % x for x in sorted(set(g) - set(w))]
    p += ["differs: %s (listed %d bytes %s..., found %d bytes %s...)" % (x, w[x][1], w[x][2][:12], g[x][1], g[x][2][:12])
          for x in sorted(set(w) & set(g)) if w[x] != g[x]]
    return p
