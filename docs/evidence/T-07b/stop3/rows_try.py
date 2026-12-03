#!/usr/bin/python3 -I
"""rows_try.py: throwaway, not product code (T-07b stop 3b, NEXT 80: "every reader tried on its committed inputs").
f8_rows.c's row-list reader on the host: its definitions from "#define ROWS_MAX" to "static int nrows;" and its
functions from in_set() to read_rows() (the lines before read_ctl()), cut from docs/evidence/T-07b/stop3/f8_rows.c by
those lines (each found once) and compiled with the host's gcc and a main that prints what read_rows() read. Then:
  - the committed row lists (stop3/rows/t07bn.txt, t07bt.txt): every row as the lists say;
  - seeds, each a planted list under the scratch folder: the limits accepted at their edge, and everything over an edge
    or out of the form refused, never cut (R344's F-1 rule: an over-long word or line is refused).
Writes only under build/t07b/rows-try (a fixed path, emptied first).
Usage (repository root): python3 -I -B docs/evidence/T-07b/stop3/rows_try.py
Exit 0 when every case gives the result wanted for it; 1 otherwise.
"""
import hashlib
import os
import shutil
import subprocess
import sys

SRC = "docs/evidence/T-07b/stop3/f8_rows.c"
E = "docs/evidence/T-07b/stop3/rows"
W = "build/t07b/rows-try"
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
MAIN = r"""
int main(int argc, char **argv)
{
    if (argc != 2 || read_rows(argv[1]) != 0) {
        printf("REFUSED\n");
        return 2;
    }
    printf("ROWS %d\n", nrows);
    for (int i = 0; i < nrows; i++) {
        printf("ROW %s %s %d %u\n", rows[i].label, rows[i].scn, rows[i].traced, rows[i].f2_at);
    }
    return 0;
}
"""


def cut():
    lines = open(SRC, encoding="ascii").read().split("\n")

    def one(text, starts=False):
        hits = [i for i, l in enumerate(lines) if (l.startswith(text) if starts else l == text)]
        if len(hits) != 1:
            sys.exit("rows_try: %r is not one line of %s" % (text, SRC))
        return hits[0]
    a0, a1 = one("#define ROWS_MAX 8"), one("static int nrows;")
    b0, b1 = one("static int in_set(char c, const char *extra)"), one("static int read_ctl(char *name, size_t n)")
    if not a0 < a1 < b0 < b1:
        sys.exit("rows_try: the lines are not in order")
    print("cut: %s lines %d-%d and %d-%d" % (SRC, a0 + 1, a1 + 1, b0 + 1, b1))
    head = "#define _POSIX_C_SOURCE 200809L\n#include <stdio.h>\n#include <string.h>\n#include <sys/types.h>\n"
    return head + "\n".join(lines[a0:a1 + 1]) + "\n\n" + "\n".join(lines[b0:b1]) + MAIN


def run(argv):
    p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, env=ENV, timeout=60)
    return p.returncode, (p.stdout + p.stderr).decode("latin-1").rstrip("\n")


def main():
    if not os.path.isfile("docs/tasks/T-07b.md"):
        print("rows_try: run me from the repository root")
        return 1
    if os.path.isdir(W):
        shutil.rmtree(W)
    os.makedirs(W)
    print("input %s sha256=%s" % (SRC, hashlib.sha256(open(SRC, "rb").read()).hexdigest()))
    c = os.path.join(W, "rows_host.c")
    open(c, "w", encoding="ascii").write(cut())
    print("harness %s sha256=%s" % (c, hashlib.sha256(open(c, "rb").read()).hexdigest()))
    exe = os.path.join(W, "rows_host")
    rc, out = run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-o", exe, c])
    print("compile rc=%d%s" % (rc, (" " + out) if out else ""))
    if rc != 0:
        return 1
    bad = 0

    def case(name, path, want):
        nonlocal bad
        rc, out = run([exe, path])
        got = out.split("\n")
        ok = got == want
        bad += not ok
        print("%s %s rc=%d: %s" % ("same" if ok else "DIFFERS", name, rc, " | ".join(got)))
        if not ok:
            print("   wanted: %s" % " | ".join(want))

    case("committed t07bn.txt", E + "/t07bn.txt",
         ["ROWS 5", "ROW f8a f8-120.scn 0 0", "ROW f8b f8-150.scn 0 0", "ROW f8c f8-180.scn 0 0",
          "ROW f8x2 f8-150.scn 0 150", "ROW f8v4 f8v4-150.scn 0 0"])
    case("committed t07bt.txt", E + "/t07bt.txt", ["ROWS 1", "ROW f8t f8-150.scn 1 0"])
    ok_row = "f8a f8-120.scn 0 none\n"
    seeds = [   # name, file bytes, wanted lines (None: REFUSED)
        ("label 24 characters", b"A" * 24 + b" x.scn 0 none\n", ["ROWS 1", "ROW %s x.scn 0 0" % ("A" * 24)]),
        ("label 25 characters", b"A" * 25 + b" x.scn 0 none\n", None),
        ("label with _", b"f8_a x.scn 0 none\n", None),
        ("scenario 59+4 characters", b"a " + b"s" * 59 + b".scn 0 none\n", ["ROWS 1", "ROW a %s.scn 0 0" % ("s" * 59)]),
        ("scenario 60+4 characters", b"a " + b"s" * 60 + b".scn 0 none\n", None),
        ("scenario without .scn", b"a f8-120 0 none\n", None),
        ("scenario with /", b"a ../f8-120.scn 0 none\n", None),
        ("traced 2", b"a x.scn 2 none\n", None),
        ("traced 01", b"a x.scn 01 none\n", None),
        ("fault F2:999999", b"a x.scn 0 F2:999999\n", ["ROWS 1", "ROW a x.scn 0 999999"]),
        ("fault F2:1000000", b"a x.scn 0 F2:1000000\n", None),
        ("fault F2:0", b"a x.scn 0 F2:0\n", None),
        ("fault F2:01", b"a x.scn 0 F2:01\n", None),
        ("fault F3:150", b"a x.scn 0 F3:150\n", None),
        ("fault None", b"a x.scn 0 None\n", None),
        ("two spaces", b"a  x.scn 0 none\n", None),
        ("trailing space", b"a x.scn 0 none \n", None),
        ("tab", b"a\tx.scn 0 none\n", None),
        ("three words", b"a x.scn 0\n", None),
        ("five words", b"a x.scn 0 none x\n", None),
        ("repeated label", (ok_row * 2).encode(), None),
        ("8 rows", "".join("r%d x.scn 0 none\n" % i for i in range(8)).encode(),
         ["ROWS 8"] + ["ROW r%d x.scn 0 0" % i for i in range(8)]),
        ("9 rows", "".join("r%d x.scn 0 none\n" % i for i in range(9)).encode(), None),
        ("comment 199 bytes", b"#" * 199 + b"\n" + ok_row.encode(), ["ROWS 1", "ROW f8a f8-120.scn 0 0"]),
        ("comment 200 bytes", b"#" * 200 + b"\n" + ok_row.encode(), None),
        ("comment 250 bytes (its tail would read as a row if cut)", b"#" * 229 + b" " + ok_row.encode()[:-1] + b"\n",
         None),
        ("no last newline", ok_row.encode()[:-1], None),
        ("NUL in a row", b"f8a\x00 f8-120.scn 0 none\n", None),
        ("CRLF", ok_row.replace("\n", "\r\n").encode(), None),
        ("empty line", b"\n" + ok_row.encode(), None),
        ("comments only", b"# a list with no row\n", None),
        ("empty file", b"", None),
    ]
    for i, (name, data, want) in enumerate(seeds):
        p = os.path.join(W, "seed-%02d.txt" % i)
        open(p, "wb").write(data)
        case("seed " + name, p, want if want is not None else ["REFUSED"])
    n = 2 + len(seeds)
    print("rows_try=%s (%d cases, %d differ)" % ("PASS" if bad == 0 else "FAIL", n, bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
