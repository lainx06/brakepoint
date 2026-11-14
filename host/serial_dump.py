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

T-05 (rulings R66, R70; docs/trace-format.md, "Kernel trace"): the kernel traces of a lab run. The manifest's
`ktrace_rows=` line names the rows lab_test traces (from locks/ktrace; no line, or `none`: no row). lab_test prints,
inside its own section, one `KTRACE-ROWS <rows|none>` line and, for each of those rows, one
`KTRACE row=<row> state=<ok|...> ... kev_bytes=<n> kev_sha256=<hex> tracelogger_sha256=<hex> logger_lines=<n> ...`
line; autorun.sh then prints each complete trace file as

    === CRASHLAB KDUMP BEGIN <row> <bytes>
    <od -An -tx1 -v>
    === CRASHLAB KDUMP END <row>

Each KDUMP section is replaced in the condensed log by exactly one line:

    ktrace <row>: <bytes> B, sha256 <hash>, dump: ok|bad

"ok" needs: the END line present, only hex byte pairs inside, the decoded size equal to the declared size and within
the 16 MiB capacity limit, a row the manifest names, no second dump of that row, and not inside a program's section.
With --kev-dir, and only when the whole log has no problem, the bytes of every good dump that is also the file
lab_test hashed are written to <dir>/<row>.kev; with --ktrace-report, a report is written when the manifest names
rows or the log holds any KTRACE or KDUMP line:

    ktrace_rows=<rows|none>
    row=<row> state=.. tracelogger_exit=.. kev_bytes=.. kev_sha256=.. dump_bytes=.. dump_sha256=.. match=yes|no
        tracelogger_sha256=.. sdp_tracelogger_sha256=.. tracelogger_match=yes|no logger_lines=.. usable=yes|no
    problem: ...
    overall=OK|PROBLEM
(each row on one line). `match` says the dump is the file lab_test hashed in the guest (same size, same SHA-256).
`usable` says the trace may be used as evidence: state=ok, match=yes, the guest's tracelogger is the SDP's (the
manifest's sdp_tracelogger_sha256), and tracelogger printed nothing (logger_lines=0).
A kernel-trace problem (exit status 3, like a binary's): a bad dump; a dump of a row whose state is not ok; a row
with state=ok and no dump, or whose dump is not the file lab_test hashed; a named row without exactly one KTRACE
line; a KTRACE line outside lab_test's section, for a row the manifest does not name, or repeating a key; a
KTRACE-ROWS line that is missing, repeated or not the manifest's rows; a malformed ktrace_rows= line. A row whose
state is not ok and that has no dump is not a problem of the run: that row simply has no kernel trace (usable=no).

Exit status: 0 = every binary listed in the manifest (stage/bin/*) has exactly one dump, every dump says "yes", and
there is no kernel-trace problem; 3 = anything else (missing, duplicated, truncated, malformed or mismatched dump);
1 = bad arguments or unreadable input. The report (--report) lists the raw log's SHA-256 and the reason for each
problem.

Usage: serial_dump.py --raw RAW_LOG --manifest MANIFEST --out CONDENSED_LOG --report REPORT
                      [--kev-dir DIR] [--ktrace-report FILE]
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
# T-05: kernel traces
KBEGIN_RE = re.compile(r"^=== CRASHLAB KDUMP BEGIN (\S+) (\d+)\s*$")
KEND_RE = re.compile(r"^=== CRASHLAB KDUMP END (\S+)\s*$")
KTRACE_RE = re.compile(r"^KTRACE row=(\S+)((?: \S+=\S*)*)$")
KTRACE_ROWS_RE = re.compile(r"^KTRACE-ROWS (.*)$")
ROW_LABEL_RE = re.compile(r"^[A-Za-z0-9-]{1,24}$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
KEV_MAX_BYTES = 16 * 1024 * 1024   # the capacity limit lab_test also applies (target/include/lab_ktrace.h)
ROW_FIELDS = ("state", "tracelogger_exit", "kev_bytes", "kev_sha256")


def read_manifest(path):
    """Return {binary name: sha256} for the stage/bin/* lines of the deploy manifest."""
    hashes = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = MANIFEST_RE.match(line.rstrip("\n"))
            if m:
                hashes[m.group(2)] = m.group(1)
    return hashes


def read_ktrace(path):
    """The manifest's kernel-trace lines: {"rows": [row, ...] ([] for none or no line), "sdp": the SDP tracelogger's
    sha256 or None, "problems": [...]} (T-05)."""
    out = {"rows": [], "sdp": None, "problems": []}
    with open(path, encoding="utf-8") as f:
        lines = [l.rstrip("\n") for l in f]
    rows = [l[len("ktrace_rows="):] for l in lines if l.startswith("ktrace_rows=")]
    sdp = [l[len("sdp_tracelogger_sha256="):] for l in lines if l.startswith("sdp_tracelogger_sha256=")]
    if len(rows) > 1 or len(sdp) > 1:
        out["problems"].append("manifest: more than one ktrace_rows= or sdp_tracelogger_sha256= line")
    elif rows and rows[0] != "none":
        labels = rows[0].split(" ")
        if not all(ROW_LABEL_RE.match(x) for x in labels) or len(set(labels)) != len(labels) or "none" in labels:
            out["problems"].append("manifest: malformed ktrace_rows= line %r" % rows[0][:60])
        else:
            out["rows"] = labels
    if len(sdp) == 1 and SHA_RE.match(sdp[0]):
        out["sdp"] = sdp[0]
    return out


def split_keep(text):
    """Split on "\n" only, keeping each line's "\n" (see host/evidence.py)."""
    parts = text.split("\n")
    return [p + "\n" for p in parts[:-1]] + ([parts[-1]] if parts[-1] else [])


def strip_eol(line):
    line = line[:-1] if line.endswith("\n") else line
    return line[:-1] if line.endswith("\r") else line


def new_ktrace():
    """What condense() collects about kernel traces: per row its good and bad dumps and its KTRACE lines."""
    return {"dumps": {}, "lines": {}, "rows_lines": [], "seen": False}


def read_kdump(lines, i, name):
    """Read a KDUMP section whose BEGIN line is lines[i - 1]. Returns (bytes, bad tokens, ended, over, next index).
    It ends at its END line, or (truncated) where the next dump of either kind begins."""
    data, bad_tokens, ended, over = bytearray(), 0, False, False
    while i < len(lines):
        body = strip_eol(lines[i])
        e = KEND_RE.match(body)
        if e:
            ended = e.group(1) == name
            if not ended:
                bad_tokens += 1   # END for a different row: treat the section as malformed
            i += 1
            break
        if KBEGIN_RE.match(body) or BEGIN_RE.match(body):
            break                 # a new dump started: this one was truncated
        for tok in body.split():
            if not HEX_PAIR_RE.match(tok):
                bad_tokens += 1
            elif len(data) > KEV_MAX_BYTES:
                over = True       # capacity: keep reading to the END line, keep no more bytes
            else:
                data.append(int(tok, 16))
        i += 1
    return bytes(data), bad_tokens, ended, over or len(data) > KEV_MAX_BYTES, i


def condense(raw_text, manifest, ktrace_rows=(), kt=None):
    """Return (condensed text, list of problems, list of per-dump results). ktrace_rows: the rows the manifest says are
    traced; kt (new_ktrace()) collects the kernel-trace dumps and lines for ktrace_report()."""
    out, problems, results, seen = [], [], [], {}
    kt = kt if kt is not None else new_ktrace()
    lines = split_keep(raw_text)
    open_section = None   # the "=== CRASHLAB BEGIN <program>" section currently open, if any
    i = 0
    while i < len(lines):
        line = lines[i]
        bare = strip_eol(line)
        m = BEGIN_RE.match(bare)
        k = KBEGIN_RE.match(bare) if not m else None
        if k:
            name, declared = k.group(1), int(k.group(2))
            inside = open_section
            data, bad_tokens, ended, over, i = read_kdump(lines, i + 1, name)
            digest = hashlib.sha256(data).hexdigest()
            reasons = []
            if not ended:
                reasons.append("no END line (truncated)")
            if bad_tokens:
                reasons.append("%d non-hex token(s)" % bad_tokens)
            if over:
                reasons.append("over the capacity limit of %d B (a limit of this reader, not a malformed dump)"
                               % KEV_MAX_BYTES)
            elif len(data) != declared:
                reasons.append("decoded %d B, declared %d B" % (len(data), declared))
            if not ROW_LABEL_RE.match(name):
                reasons.append("not a row label")
            elif name not in ktrace_rows:
                reasons.append("row not in the manifest's ktrace_rows")
            if name in kt["dumps"]:
                reasons.append("duplicate dump")
            if inside is not None:
                reasons.append("dump inside program section %s" % inside)
            ok = not reasons
            kt["seen"] = True
            kt["dumps"].setdefault(name, []).append((data, digest, ok))
            newline = "\r\n" if line.endswith("\r\n") else "\n"
            out.append("ktrace %s: %d B, sha256 %s, dump: %s%s" % (name, len(data), digest, "ok" if ok else "bad",
                                                                   newline))
            results.append(("ktrace " + name, ok, reasons))
            if not ok:
                problems.append("ktrace %s: %s" % (name, "; ".join(reasons)))
            continue
        if not m:
            pb, pe = evidence.BEGIN_RE.match(bare), evidence.END_RE.match(bare)
            if pb:
                open_section = pb.group(1)
            elif pe:
                open_section = None
            stray = END_RE.match(bare)
            if stray:
                problems.append("line %d: DUMP END %s with no dump open" % (i + 1, stray.group(1)))
            kstray = KEND_RE.match(bare)
            if kstray:
                problems.append("ktrace: line %d: KDUMP END %s with no dump open" % (i + 1, kstray.group(1)))
            if bare.startswith("KTRACE"):
                kl, kr = KTRACE_RE.match(bare), KTRACE_ROWS_RE.match(bare)
                if bare.startswith("KTRACE-LOG "):
                    pass          # tracelogger's own output, as lab_test printed it: kept, counted by logger_lines
                elif open_section != evidence.LAB_TEST:
                    problems.append("ktrace: line %d: a KTRACE line outside the %s section" % (i + 1,
                                                                                               evidence.LAB_TEST))
                elif kl:
                    kt["seen"] = True
                    kt["lines"].setdefault(kl.group(1), []).append(kl.group(2))
                elif kr:
                    kt["seen"] = True
                    kt["rows_lines"].append(kr.group(1))
                else:
                    problems.append("ktrace: line %d: a malformed KTRACE line %r" % (i + 1, bare[:60]))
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


def ktrace_fields(text):
    """The key=value fields of a KTRACE line after row=<row>; ValueError naming a repeated key."""
    pairs = [t.split("=", 1) for t in text.split(" ") if t]
    keys = [k for k, _ in pairs]
    for key in keys:
        if keys.count(key) > 1:
            raise ValueError(key)
    return dict(pairs)


def ktrace_report(rows, sdp, kt):
    """(report lines, problems, {row: bytes to write as <row>.kev}) for the rows the manifest names (T-05). The
    problems of bad dumps themselves are condense()'s; these are the cross-checks between the manifest, lab_test's
    KTRACE lines and the dumps."""
    report, problems, files = ["ktrace_rows=%s" % (" ".join(rows) or "none")], [], {}
    want_rows = " ".join(rows) or "none"
    if rows and len(kt["rows_lines"]) != 1:
        problems.append("%d KTRACE-ROWS lines in the %s section (exactly 1 needed)" % (len(kt["rows_lines"]),
                                                                                    evidence.LAB_TEST))
    for got in kt["rows_lines"]:
        if got != want_rows:
            problems.append("lab_test says KTRACE-ROWS %s, the manifest says %s" % (got[:60], want_rows))
    if not rows and len(kt["rows_lines"]) > 1:
        problems.append("%d KTRACE-ROWS lines (at most 1)" % len(kt["rows_lines"]))
    for row in sorted(set(kt["lines"]) - set(rows)):
        problems.append("ktrace %s: a KTRACE line for a row the manifest's ktrace_rows does not name" % row)
    for row in rows:
        lines, f = kt["lines"].get(row, []), {}
        if len(lines) != 1:
            problems.append("ktrace %s: %d KTRACE lines in the %s section (exactly 1 needed)" % (
                row, len(lines), evidence.LAB_TEST))
        else:
            try:
                f = ktrace_fields(lines[0])
            except ValueError as e:
                problems.append("ktrace %s: its KTRACE line repeats the key %s" % (row, e))
            missing = [k for k in ROW_FIELDS if k not in f]
            if f and missing:
                problems.append("ktrace %s: its KTRACE line has no %s" % (row, " ".join(missing)))
                f = {}
        state = f.get("state", "missing")
        dumps = kt["dumps"].get(row, [])
        good = dumps[0] if len(dumps) == 1 and dumps[0][2] else None
        match = good is not None and state == "ok" and f.get("kev_bytes") == str(len(good[0])) and \
            f.get("kev_sha256") == good[1]
        if state == "ok" and not dumps:
            problems.append("ktrace %s: state=ok but there is no dump of it" % row)
        elif state == "ok" and good is not None and not match:
            problems.append("ktrace %s: the dump (%d B, sha256 %s) is not the file lab_test hashed (%s B, sha256 %s)"
                            % (row, len(good[0]), good[1], f.get("kev_bytes"), f.get("kev_sha256")))
        elif state != "ok" and dumps:
            problems.append("ktrace %s: a dump of a capture whose state is %s" % (row, state))
        tl_match = sdp is not None and f.get("tracelogger_sha256") == sdp
        usable = match and tl_match and f.get("logger_lines") == "0"
        if match:
            files[row] = good[0]
        report.append("row=%s state=%s tracelogger_exit=%s kev_bytes=%s kev_sha256=%s dump_bytes=%s dump_sha256=%s "
                      "match=%s tracelogger_sha256=%s sdp_tracelogger_sha256=%s tracelogger_match=%s logger_lines=%s "
                      "usable=%s" % (row, state, f.get("tracelogger_exit", "none"), f.get("kev_bytes", "none"),
                                     f.get("kev_sha256", "none"), len(good[0]) if good else "none",
                                     good[1] if good else "none", "yes" if match else "no",
                                     f.get("tracelogger_sha256", "none"), sdp or "none", "yes" if tl_match else "no",
                                     f.get("logger_lines", "none"), "yes" if usable else "no"))
    return report, problems, files


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--raw", required=True)
    p.add_argument("--manifest", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--report", required=True)
    p.add_argument("--kev-dir")
    p.add_argument("--ktrace-report")
    a = p.parse_args(argv)
    try:
        with open(a.raw, "rb") as f:
            raw = f.read()
        manifest = read_manifest(a.manifest)
        ktm = read_ktrace(a.manifest)
    except OSError as e:
        print("serial_dump: %s" % e, file=sys.stderr)
        return 1
    # latin-1 maps every byte to one character, so non-dump lines are copied byte for byte.
    kt = new_ktrace()
    text, problems, results = condense(raw.decode("latin-1"), manifest, ktm["rows"], kt)
    kreport, kproblems, kfiles = ktrace_report(ktm["rows"], ktm["sdp"], kt)
    kproblems = ktm["problems"] + kproblems
    problems += ["ktrace: %s" % x if not x.startswith("ktrace ") else x for x in kproblems]
    with open(a.out, "wb") as f:
        f.write(text.encode("latin-1"))
    with open(a.report, "w", encoding="utf-8") as f:
        f.write("raw_serial_log_sha256=%s\n" % hashlib.sha256(raw).hexdigest())
        f.write("manifest_binaries=%d\n" % len(manifest))
        for name, ok, reasons in results:
            why = "" if ok else " (" + "; ".join(reasons) + ")"
            if name.startswith("ktrace "):
                f.write("%s: %s%s\n" % (name, "ok" if ok else "bad", why))
            else:
                f.write("dump %s: %s%s\n" % (name, "yes" if ok else "no", why))
        for prob in problems:
            f.write("problem: %s\n" % prob)
        f.write("overall=%s\n" % ("OK" if not problems and manifest else "PROBLEM"))
    if a.ktrace_report and (ktm["rows"] or kt["seen"] or ktm["problems"]):
        bad = [x for x in problems if x.startswith("ktrace")]
        with open(a.ktrace_report, "w", encoding="utf-8") as f:
            f.write("".join(l + "\n" for l in kreport))
            for prob in bad:
                f.write("problem: %s\n" % prob)
            f.write("overall=%s\n" % ("OK" if not bad else "PROBLEM"))
    if a.kev_dir and kfiles and not problems:
        os.makedirs(a.kev_dir, exist_ok=True)
        for row, data in sorted(kfiles.items()):
            with open(os.path.join(a.kev_dir, row + ".kev"), "wb") as f:
                f.write(data)
    if not manifest:
        return 3   # a manifest without binaries can't show what ran
    return 0 if not problems else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
