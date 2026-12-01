#!/usr/bin/env python3
"""throwaway, not product code (S-02 E8, R186). NEXT 56 steps 2-3: the facts the read stop cites beside learned.py's
output, each read from a named local file with its SHA-256 (the home folder written as ~, as data).

1. Where the monitor's stderr line "trace system is in use by another program" comes from: its count in
   docs/evidence/S-02/scratch/e8_monitor.c at 50d0713 (the source built), and the offsets of that text and of four
   others in the library the learning image staged (~/s02-scratch/q5a/e8-bin/libsecpolev.so.1, checked against the
   build record's e8_libsecpolev line).
2. The SDP header secpol/secpolev.h: the lines that name secpolgenerate.
3. The help pages (R321 Q-Q5-6 and F-Q5-6): pidin.html's sentence on the `_` format code; the security guide's
   sentences that use `pidin -f a_n`; using_secpolgenerate_secure_system.html's minimum rule set for secpolgen_t.
Read only; no QEMU, no network, no AI; stdlib only. Short quotations only, as citations.
Usage (repository root): python3 -I -B docs/evidence/S-02/e8q5/facts.py
"""

import hashlib
import html
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~").rstrip("/")
LIB = os.path.join(HOME, "s02-scratch", "q5a", "e8-bin", "libsecpolev.so.1")
BUILD = os.path.join(HOME, "s02-scratch", "q5a", "records", "build-q5a.txt")
HDR = os.path.join(HOME, "qnx800", "target", "qnx", "usr", "include", "secpol", "secpolev.h")
HELP = os.path.join(HOME, "qnx800", "target", "qnx", "usr", "help", "eclipse", "plugins")
PIDIN = os.path.join(HELP, "com.qnx.doc.neutrino.utilities", "topic", "p", "pidin.html")
SEC = os.path.join(HELP, "com.qnx.doc.security.system", "topic", "manual")
STRINGS = [b"trace system is in use by another program", b"/dev/secpolgenerate/request", b"secpolgen_init",
           b"failed to attach to /dev/name/local/_tracelog: %s", b"_tracelog"]


def t(s):
    return s.replace(HOME, "~") if HOME.startswith("/") else s


def sha(b):
    return hashlib.sha256(b).hexdigest()


def text(path):
    raw = open(path, "rb").read()
    s = raw.decode("utf-8", "replace")
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"</(p|pre|li|div|tr|h1|h2|dd|dt)>", "\n", s)
    s = html.unescape(re.sub(r"<[^>]+>", "", s))
    return raw, re.sub(r"[ \t]+", " ", s)


def sentence(s, needle):
    """The whitespace-joined text from the sentence start before needle to the next full stop after it."""
    flat = re.sub(r"\s+", " ", s)
    out = []
    for m in re.finditer(re.escape(needle), flat):
        a = max(flat.rfind(". ", 0, m.start()) + 2, 0)
        b = flat.find(". ", m.end())
        out.append(flat[a:b + 1 if b >= 0 else len(flat)].strip())
    return out


def main():
    me = open(os.path.realpath(__file__), "rb").read()
    print("facts: script sha256=%s; HOME written as ~" % sha(me))
    # 1. the stderr line's source
    p = subprocess.run(["/usr/bin/git", "cat-file", "blob", "50d0713:docs/evidence/S-02/scratch/e8_monitor.c"],
                       stdin=subprocess.DEVNULL, capture_output=True, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                       timeout=60)
    src = p.stdout if p.returncode == 0 else b""
    print("1. e8_monitor.c at 50d0713 sha256=%s bytes=%d: 'trace system is in use' %d time(s), "
          "'in use' %d time(s)" % (sha(src), len(src), src.count(b"trace system is in use"), src.count(b"in use")))
    lib = open(LIB, "rb").read()
    rec = [l for l in open(BUILD, encoding="utf-8").read().split("\n") if l.startswith("file e8_libsecpolev ")]
    print("1. %s sha256=%s bytes=%d; the build record's line: %s" % (t(LIB), sha(lib), len(lib), rec))
    print("   same as the record: %s" % ("yes" if len(rec) == 1 and ("sha256=%s" % sha(lib)) in rec[0] else "NO"))
    for s in STRINGS:
        offs = [m.start() for m in re.finditer(re.escape(s), lib)]
        print("   %r: %d time(s) at offset(s) %s" % (s.decode(), len(offs), offs))
    # 2. the header
    h = open(HDR, "rb").read()
    print("2. %s sha256=%s bytes=%d; lines naming secpolgenerate:" % (t(HDR), sha(h), len(h)))
    hl = h.decode("utf-8", "replace").split("\n")
    for i, l in enumerate(hl, 1):
        if "secpolgenerate" in l:
            print("   %d: %s" % (i, l.rstrip()))
            if i < len(hl):
                print("   %d: %s" % (i + 1, hl[i].rstrip()))
    # 3. the help pages
    raw, s = text(PIDIN)
    print("3. %s sha256=%s" % (t(PIDIN), sha(raw)))
    for x in sentence(s, "Display the process's security type"):
        print("   pidin.html: %s" % x)
    for page in ("using_security_policies.html", "setup_security_types.html"):
        raw, s = text(os.path.join(SEC, page))
        print("3. %s sha256=%s" % (t(os.path.join(SEC, page)), sha(raw)))
        for x in sentence(s, "pidin -f a_n"):
            print("   %s: %s" % (page, x))
    page = os.path.join(SEC, "using_secpolgenerate_secure_system.html")
    raw, s = text(page)
    print("3. %s sha256=%s; the secpolgen_t minimum set as the page prints it:" % (t(page), sha(raw)))
    i = s.find("type secpolgen_t;")
    j = s.find("allow_attach secpolgen_t /dev/name/local/_tracelog;")
    for l in s[i:j + len("allow_attach secpolgen_t /dev/name/local/_tracelog;")].split("\n") if 0 <= i < j else []:
        if l.strip():
            print("   | %s" % l.rstrip())
    for x in sentence(s, "channel_connect"):
        print("   note: %s" % x)
    print("facts=DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
