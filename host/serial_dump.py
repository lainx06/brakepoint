#!/usr/bin/env python3
"""Condense a T-01 serial log (ruling R22) and check the deployed binaries against the deploy manifest.

The guest's autorun.sh prints each deployed binary as:

    === CRASHLAB DUMP BEGIN <name> <bytes>
    <output of od -An -tx1 -v: hex byte pairs separated by spaces>
    === CRASHLAB DUMP END <name>

Each such section is replaced in the condensed log by exactly one line:

    dump <file>: <bytes> B, sha256 <hash>, matches manifest: yes|no

where <file> is /data/crashlab/bin/<name>, <bytes> the number of bytes decoded and <hash> their SHA-256. All other
lines are copied byte for byte. "yes" needs: the END line present, only hex byte pairs inside, decoded size equal to
the declared size, and the SHA-256 equal to the manifest's line for stage/bin/<name>.

T-01b scope 3 (finding E-05): lines are split on "\n" only, like host/evidence.py; a "DUMP END" with no dump open
is a problem; and a dump that starts inside an open "=== CRASHLAB BEGIN <program>" section says "no" (autorun.sh
prints the dumps before any program runs, so only a program could print one there).

Exit status: 0 = every binary listed in the manifest (stage/bin/*) has exactly one dump and every dump says "yes";
3 = anything else (missing, duplicated, truncated, malformed or mismatched dump); 1 = bad arguments or unreadable
input. The report (--report) lists the raw log's SHA-256 and the reason for each problem.

Usage: serial_dump.py --raw RAW_LOG --manifest MANIFEST --out CONDENSED_LOG --report REPORT
"""

import argparse
import hashlib
import os
import re
import sys

# python3 -I leaves this script's folder off sys.path; add it (never the cwd) for the shared marker rules.
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import evidence  # noqa: E402

GUEST_BIN_DIR = "/data/crashlab/bin"
BEGIN_RE = re.compile(r"^=== CRASHLAB DUMP BEGIN (\S+) (\d+)\s*$")
END_RE = re.compile(r"^=== CRASHLAB DUMP END (\S+)\s*$")
HEX_PAIR_RE = re.compile(r"^[0-9a-fA-F]{2}$")
MANIFEST_RE = re.compile(r"^([0-9a-f]{64})  stage/bin/(\S+)$")


def read_manifest(path):
    """Return {binary name: sha256} for the stage/bin/* lines of the deploy manifest."""
    hashes = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = MANIFEST_RE.match(line.rstrip("\n"))
            if m:
                hashes[m.group(2)] = m.group(1)
    return hashes


def split_keep(text):
    """Split on "\n" only, keeping each line's "\n" (see host/evidence.py)."""
    parts = text.split("\n")
    return [p + "\n" for p in parts[:-1]] + ([parts[-1]] if parts[-1] else [])


def strip_eol(line):
    line = line[:-1] if line.endswith("\n") else line
    return line[:-1] if line.endswith("\r") else line


def condense(raw_text, manifest):
    """Return (condensed text, list of problems, list of per-dump results)."""
    out, problems, results, seen = [], [], [], {}
    lines = split_keep(raw_text)
    open_section = None   # the "=== CRASHLAB BEGIN <program>" section currently open, if any
    i = 0
    while i < len(lines):
        line = lines[i]
        bare = strip_eol(line)
        m = BEGIN_RE.match(bare)
        if not m:
            pb, pe = evidence.BEGIN_RE.match(bare), evidence.END_RE.match(bare)
            if pb:
                open_section = pb.group(1)
            elif pe:
                open_section = None
            stray = END_RE.match(bare)
            if stray:
                problems.append("line %d: DUMP END %s with no dump open" % (i + 1, stray.group(1)))
            out.append(line)
            i += 1
            continue
        name, declared = m.group(1), int(m.group(2))
        inside = open_section
        data, bad_tokens, ended = bytearray(), 0, False
        i += 1
        while i < len(lines):
            body = strip_eol(lines[i])
            e = END_RE.match(body)
            if e:
                ended = e.group(1) == name
                if not ended:
                    bad_tokens += 1   # END for a different name: treat the section as malformed
                i += 1
                break
            if BEGIN_RE.match(body):
                break                 # a new section started: this one was truncated
            for tok in body.split():
                if HEX_PAIR_RE.match(tok):
                    data.append(int(tok, 16))
                else:
                    bad_tokens += 1
            i += 1
        digest = hashlib.sha256(bytes(data)).hexdigest()
        reasons = []
        if not ended:
            reasons.append("no END line (truncated)")
        if bad_tokens:
            reasons.append("%d non-hex token(s)" % bad_tokens)
        if len(data) != declared:
            reasons.append("decoded %d B, declared %d B" % (len(data), declared))
        if name not in manifest:
            reasons.append("not in manifest")
        elif manifest[name] != digest:
            reasons.append("sha256 differs from manifest %s" % manifest[name])
        if name in seen:
            reasons.append("duplicate dump")
        if inside is not None:
            reasons.append("dump inside program section %s" % inside)
        seen[name] = True
        ok = not reasons
        newline = "\r\n" if line.endswith("\r\n") else "\n"
        out.append("dump %s/%s: %d B, sha256 %s, matches manifest: %s%s"
                   % (GUEST_BIN_DIR, name, len(data), digest, "yes" if ok else "no", newline))
        results.append((name, ok, reasons))
        if not ok:
            problems.append("%s: %s" % (name, "; ".join(reasons)))
    for name in sorted(manifest):
        if name not in seen:
            problems.append("%s: no dump in the log" % name)
    return "".join(out), problems, results


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--raw", required=True)
    p.add_argument("--manifest", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--report", required=True)
    a = p.parse_args(argv)
    try:
        with open(a.raw, "rb") as f:
            raw = f.read()
        manifest = read_manifest(a.manifest)
    except OSError as e:
        print("serial_dump: %s" % e, file=sys.stderr)
        return 1
    # latin-1 maps every byte to one character, so non-dump lines are copied byte for byte.
    text, problems, results = condense(raw.decode("latin-1"), manifest)
    with open(a.out, "wb") as f:
        f.write(text.encode("latin-1"))
    with open(a.report, "w", encoding="utf-8") as f:
        f.write("raw_serial_log_sha256=%s\n" % hashlib.sha256(raw).hexdigest())
        f.write("manifest_binaries=%d\n" % len(manifest))
        for name, ok, reasons in results:
            f.write("dump %s: %s%s\n" % (name, "yes" if ok else "no", "" if ok else " (" + "; ".join(reasons) + ")"))
        for prob in problems:
            f.write("problem: %s\n" % prob)
        f.write("overall=%s\n" % ("OK" if not problems and manifest else "PROBLEM"))
    if not manifest:
        return 3   # a manifest without binaries can't show what ran
    return 0 if not problems else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
