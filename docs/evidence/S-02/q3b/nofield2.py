"""nofield2.py: throwaway, not product code (S-02 NEXT 48, R312: "Never write a password hash or salt anywhere").

Checks that no field 2 of the given shadow files (the owner's two, read in place), nor either base64 part of one
(@S@<part 1>@<part 2>), is in any of the files given. Nothing of the shadow files is printed: no value, part, length or
count of them. Every line's field 2 must be in the form @S@ + base64 + @ + base64 and each part at least 8 bytes long,
else nothing is searched (a short needle would match by chance) and the result is nofield2=NOT_RUN.

Usage (repository root):
  python3 -I -B docs/evidence/S-02/q3b/nofield2.py --shadow CLONE --shadow TRIAL PATH...
Each PATH is a file or a folder (walked; links are neither followed nor read). Prints the path of each file holding a
needle, the number of files read, and nofield2=PASS (none holds one) or nofield2=FAIL. Exit 0 only for PASS.
"""
import argparse
import os
import re
import sys

B64 = rb"[A-Za-z0-9+/]+={0,2}"
FORM = re.compile(rb"@S@(" + B64 + rb")@(" + B64 + rb")")


def tilde(p):
    h = os.environ.get("HOME", "").rstrip("/")
    return p.replace(h, "~") if h.startswith("/") else p


def needles(paths):
    out = set()
    for p in paths:
        if os.path.islink(p) or not os.path.isfile(p):
            return None, "a shadow file is missing, not a plain file or a link"
        with open(p, "rb") as f:
            d = f.read()
        if not d.endswith(b"\n"):
            return None, "a shadow file does not end in a newline"
        for line in d[:-1].split(b"\n"):
            fl = line.split(b":")
            m = FORM.fullmatch(fl[1]) if len(fl) >= 2 else None
            if m is None:
                return None, "a line's field 2 is not in the form"
            if len(m.group(1)) < 8 or len(m.group(2)) < 8:
                return None, "a part of a field 2 is too short to search for"
            out.update((fl[1], m.group(1), m.group(2)))
    return out, None


def files(paths):
    for p in paths:
        if os.path.islink(p):
            continue
        if os.path.isfile(p):
            yield p
        elif os.path.isdir(p):
            for dp, dns, fns in os.walk(p):
                dns.sort()
                for fn in sorted(fns):
                    q = os.path.join(dp, fn)
                    if not os.path.islink(q) and os.path.isfile(q):
                        yield q


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--shadow", action="append", required=True)
    ap.add_argument("paths", nargs="+")
    a = ap.parse_args()
    if len(a.shadow) != 2:
        print("nofield2: give --shadow twice (the clone's and the trial's)")
        return 2
    print("nofield2: shadow files %s (read in place; nothing of them is printed)" % " ".join(tilde(s) for s in a.shadow))
    ns, why = needles(a.shadow)
    if ns is None:
        print("nofield2: %s; nothing searched" % why)
        print("nofield2=NOT_RUN")
        return 1
    print("nofield2: needles: every line's field 2 and both of its base64 parts")
    print("nofield2: paths given: %s" % " ".join(a.paths))
    n = 0
    hits = []
    for q in files(a.paths):
        n += 1
        with open(q, "rb") as f:
            d = f.read()
        if any(x in d for x in ns):
            hits.append(q)
    for q in hits:
        print("nofield2: HOLDS A NEEDLE: %s" % tilde(q))
    print("nofield2: files read: %d; files holding a field 2 or a part of one: %d" % (n, len(hits)))
    if n == 0:
        print("nofield2=NOT_RUN (no file read)")
        return 1
    print("nofield2=%s" % ("PASS" if not hits else "FAIL"))
    return 0 if not hits else 1


if __name__ == "__main__":
    sys.exit(main())
