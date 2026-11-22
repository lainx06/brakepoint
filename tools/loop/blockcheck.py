#!/usr/bin/env python3
"""tools/loop/blockcheck.py (P-01 item 5): the checks run-block.sh applies before it runs a QEMU block file.

Usage: python3 -I tools/loop/blockcheck.py <block copy> <APPROVED.txt> <repo root>
Prints one "ok ..." or "REFUSED: ..." line per finding; the last line is "blockcheck: PASS" or "blockcheck: REFUSED".
Exit 0 = every check passed, 1 = refused, 2 = usage.

A block file is a bash script whose header comment lines declare:
  # timeout: <seconds>            required, 1..86400: run-block.sh runs the block under this hard timeout
  # uses: <path> <sha256>         every script the block runs (repo-relative, or ~/...); its SHA-256 must match
  # icount-ref: <value>           an -icount value as written (in the source text), e.g. shift=auto,rr=record,...
  # icount-var: <key>             the one key whose value may differ from an icount-ref
Checks, over the block and every `uses` file, on every line that is not a comment (first non-blank char '#'):
  1. the block's SHA-256 is listed in APPROVED.txt (`<sha256>  <name>` lines, as sha256sum prints them);
  2. no QEMU sleep option: refused on `sleep=` / `nosleep=` anywhere, or a `sleep` / `nosleep` item in an icount
     value (R216: a sleep option stopped the image finding its disk);
  3. every icount value, written as `-icount <value>` or assigned as `icount=<value>`, equals one icount-ref in every
     comma-separated item, except the value of the icount-var key. `-icount "$icount"` passes the assigned variable
     through: it is accepted only when the same file assigns icount= on a checked line.
Limit (stated in the P-01 report): this reads source text. A value assembled in another variable (for example a
suffix like $rr_opts) is compared as written, not expanded; the run's own records are the after-the-fact check.
"""

import hashlib
import os
import re
import sys

HEADER = re.compile(r"^#\s*(timeout|uses|icount-ref|icount-var):\s*(.*?)\s*$")
SLEEP = re.compile(r"(?<![A-Za-z0-9_])(no)?sleep=")
# -icount followed by a value (quoted or bare), or a shell assignment icount=<value>
ICOUNT_OPT = re.compile(r"(?<![A-Za-z0-9_-])-icount(?:\s+|=)(\"[^\"]*\"|'[^']*'|[^\s;|&]+)")
ICOUNT_SET = re.compile(r"(?<![A-Za-z0-9_$-])icount=(\"[^\"]*\"|'[^']*'|[^\s;|&]+)")
PASS_THROUGH = re.compile(r"^\$(\{icount\}|icount)$")


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def unquote(v):
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def items(value):
    out = []
    for part in value.split(","):
        k, eq, v = part.partition("=")
        out.append((k, v if eq else None))
    return out


def differs(value, ref, var):
    """None if value equals ref except for var's value, else a short reason."""
    a, b = items(value), items(ref)
    if [k for k, _ in a] != [k for k, _ in b]:
        return "items %s, reference %s" % ([k for k, _ in a], [k for k, _ in b])
    for (k, va), (_, vb) in zip(a, b):
        if k != var and va != vb:
            return "%s=%s, reference %s=%s" % (k, va, k, vb)
    return None


def check(block, approved, root):
    out, bad = [], False

    def refuse(msg):
        nonlocal bad
        bad = True
        out.append("REFUSED: " + msg)

    digest = sha256(block)
    listed = set()
    try:
        with open(approved, encoding="utf-8") as f:
            for line in f:
                m = re.match(r"^([0-9a-f]{64})\s", line.rstrip("\r\n") + " ")
                if m and not line.startswith("#"):
                    listed.add(m.group(1))
    except OSError as e:
        refuse("cannot read APPROVED.txt (%s)" % e.strerror)
    if digest in listed:
        out.append("ok approved: sha256 %s is listed in _lead/APPROVED.txt" % digest)
    else:
        refuse("sha256 %s is not listed in _lead/APPROVED.txt" % digest)

    with open(block, encoding="utf-8", errors="replace") as f:
        block_lines = f.read().split("\n")
    head = {"timeout": [], "uses": [], "icount-ref": [], "icount-var": []}
    for line in block_lines:
        m = HEADER.match(line)
        if m:
            head[m.group(1)].append(m.group(2))
    if len(head["timeout"]) != 1 or not re.fullmatch(r"[1-9][0-9]{0,4}", head["timeout"][0]) \
            or int(head["timeout"][0]) > 86400:
        refuse("needs exactly one '# timeout: <seconds>' line, 1 to 86400")
    if head["icount-ref"] and len(head["icount-var"]) != 1:
        refuse("icount-ref lines need exactly one '# icount-var: <key>' line")
    var = head["icount-var"][0] if len(head["icount-var"]) == 1 else None
    refs = head["icount-ref"]

    files = [("block", block, block_lines)]
    for u in head["uses"]:
        m = re.fullmatch(r"(\S+)\s+([0-9a-f]{64})", u)
        if not m:
            refuse("uses line %r is not '<path> <sha256>'" % u)
            continue
        p = m.group(1)
        full = os.path.join(os.path.expanduser("~"), p[2:]) if p.startswith("~/") else os.path.join(root, p)
        if p.startswith("/") or ".." in p.split("/") or not os.path.isfile(full) or os.path.islink(full):
            refuse("uses %s: not a regular file given as a repo path or ~/ path" % p)
            continue
        got = sha256(full)
        if got != m.group(2):
            refuse("uses %s: sha256 %s, the block declares %s" % (p, got, m.group(2)))
            continue
        out.append("ok uses %s sha256 %s" % (p, got))
        with open(full, encoding="utf-8", errors="replace") as f:
            files.append((p, full, f.read().split("\n")))

    n_checked = 0
    for name, _full, lines in files:
        code = [(i, l) for i, l in enumerate(lines, 1) if not l.lstrip().startswith("#")]
        assigns = [(i, unquote(v)) for i, l in code for v in ICOUNT_SET.findall(l)]
        for i, l in code:
            if SLEEP.search(l):
                refuse("%s line %d: a sleep option (sleep= / nosleep=), refused since R216" % (name, i))
        values = [(i, unquote(v)) for i, l in code for v in ICOUNT_OPT.findall(l)]
        for i, v in values + assigns:
            if PASS_THROUGH.match(v):
                if assigns:
                    out.append("ok %s line %d: -icount passes $icount through (its assignments are checked)" % (name, i))
                else:
                    refuse("%s line %d: -icount %s, but this file assigns no icount= on a checked line" % (name, i, v))
                continue
            n_checked += 1
            if any(k in ("sleep", "nosleep") for k, _ in items(v)):
                refuse("%s line %d: icount value %s has a sleep item" % (name, i, v))
                continue
            if not refs:
                refuse("%s line %d: icount value %s, but the block declares no icount-ref" % (name, i, v))
                continue
            reasons = [differs(v, r, var) for r in refs]
            if any(r is None for r in reasons):
                out.append("ok %s line %d: icount %s matches a reference (only %s may differ)" % (name, i, v, var))
            else:
                refuse("%s line %d: icount %s differs from every icount-ref outside %s: %s"
                       % (name, i, v, var, "; ".join(reasons)))
    out.append("icount values checked: %d" % n_checked)
    out.append("blockcheck: " + ("REFUSED" if bad else "PASS"))
    return out, bad


def main(argv):
    if len(argv) != 4:
        print(__doc__.split("\n\n")[1])
        return 2
    out, bad = check(argv[1], argv[2], argv[3])
    print("\n".join(out))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
