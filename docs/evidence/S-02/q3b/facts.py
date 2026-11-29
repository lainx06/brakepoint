"""facts.py: throwaway, not product code (S-02 NEXT 48, R312). The facts of the owner's first build at 46f87e3
(~/s02-scratch/q3, read in place) that stop-q3b.md section 1 cites, printed without any field 2 of a shadow line (R312:
only the user names, the line and field counts, field 3's values and yes/no results). Nothing is written but stdout.

Usage (repository root): python3 -I -B docs/evidence/S-02/q3b/facts.py ~/s02-scratch/q3
"""
import hashlib
import os
import re
import sys

B64 = rb"[A-Za-z0-9+/]+={0,2}"
F2 = re.compile(rb"@S@" + B64 + rb"@" + B64)
F3 = re.compile(rb"[0-9]+")
NAME = re.compile(rb"[A-Za-z0-9_.-]{1,32}")


def tilde(p):
    h = os.environ.get("HOME", "").rstrip("/")
    return p.replace(h, "~") if h.startswith("/") else p


def rows(p):
    with open(p, "rb") as f:
        d = f.read()
    nl = d.endswith(b"\n")
    return d, nl, [l.split(b":") for l in (d[:-1] if nl else d).split(b"\n")]


def main():
    rd = sys.argv[1]
    rec = os.path.join(rd, "records", "build-q3.txt")
    with open(rec, "rb") as f:
        r = f.read()
    print("facts: build record %s sha256=%s bytes=%d" % (tilde(rec), hashlib.sha256(r).hexdigest(), len(r)))
    for l in r.decode().split("\n"):
        if re.match(r"^(commit=|script_sha256=|trial|build_q3=)", l):
            print("  record: %s" % l)
    lists = {}
    for s in ("clone", "trial"):
        p = os.path.join(rd, "trial-cmp", "build-%s.txt" % s)
        lists[s] = [l.split("  ", 1) for l in open(p).read().splitlines()]
        print("facts: trial-cmp/build-%s.txt: %d files: %s" % (s, len(lists[s]), " ".join(n for _, n in lists[s])))
    names_same = [n for _, n in lists["clone"]] == [n for _, n in lists["trial"]]
    differ = [n for (a, n), (b, _) in zip(lists["clone"], lists["trial"]) if a != b]
    print("facts: the two lists name the same files in the same order: %s; files whose SHA-256 differs: %s"
          % ("yes" if names_same else "no", " ".join(differ) or "none"))
    paths = {"clone": os.path.join(rd, "clone", "build", "image", "output", "build", "shadow"),
             "trial": os.path.join(rd, "image-trial", "output", "build", "shadow")}
    got = {}
    for s, p in paths.items():
        plain = os.path.isfile(p) and not os.path.islink(p)
        d, nl, rs = rows(p)
        got[s] = rs
        print("facts: %s shadow %s: plain file %s; ASCII only %s; ends in a newline %s; holds a CR %s; lines %d"
              % (s, tilde(p), "yes" if plain else "no", "yes" if all(b < 128 for b in d) else "no",
                 "yes" if nl else "no", "yes" if b"\r" in d else "no", len(rs)))
        for i, x in enumerate(rs, 1):
            form = len(x) >= 3 and F2.fullmatch(x[1]) is not None and F3.fullmatch(x[2]) is not None
            user = x[0].decode() if form and NAME.fullmatch(x[0]) else "<not shown>"
            f3 = x[2].decode() if form else "<not shown>"
            later = " ".join(v.decode() if re.fullmatch(rb"[0-9]*", v) else "<not shown>" for v in x[3:])
            print("  line %d: fields %d; user %s; field 2 in the form @S@ base64 @ base64: %s; field 3 %s; fields 4-%d: %s"
                  % (i, len(x), user, "yes" if form else "no", f3, len(x), later))
    for i, (x, y) in enumerate(zip(got["clone"], got["trial"]), 1):
        print("facts: line %d, clone vs trial: whole line equal %s; each field equal: %s"
              % (i, "yes" if x == y else "no", " ".join("%d=%s" % (k, "yes" if a == b else "no")
                                                       for k, (a, b) in enumerate(zip(x, y), 1))))
    look = [os.path.join("records", "build-q3.txt"), os.path.join("records", "clone-deploy-manifest.txt")]
    look += [os.path.join("records", "build-q3-logs", n) for n in sorted(os.listdir(os.path.join(rd, "records", "build-q3-logs")))]
    look += [os.path.join("trial-cmp", n) for n in sorted(os.listdir(os.path.join(rd, "trial-cmp")))
             if os.path.isfile(os.path.join(rd, "trial-cmp", n))]
    held = [n for n in look if b"@S@" in open(os.path.join(rd, n), "rb").read()]
    print("facts: of the %d files of records/, records/build-q3-logs/ and trial-cmp/ (not its x-* trees), holding '@S@': %s"
          % (len(look), " ".join(held) or "none"))
    base = os.path.join(rd, "clone", "build", "image")
    named = []
    for dp, dns, fns in os.walk(base):
        dns.sort()
        for fn in sorted(fns):
            q = os.path.join(dp, fn)
            if "shadow" in fn and not os.path.islink(q) and os.path.isfile(q):
                named.append(os.path.relpath(q, rd))
    print("facts: files under clone/build/image named *shadow* (names only): %s" % " ".join(named))
    return 0


if __name__ == "__main__":
    sys.exit(main())
