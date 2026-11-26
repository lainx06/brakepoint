#!/usr/bin/env python3
"""T-01f A5 (card A5; plan.md section 5; R288 Q9): the owner's real build, judged from the files a5.sh wrote in OUT.
T-01e's approved a5_check.py with T-01f's two more conditions (A5.8, A5.9).

  python3 -I -B docs/evidence/T-01f/a5_check.py OUT [--traceprinter PACKAGE SHA256]

One line per condition, `A5.<n> PASS|FAIL <what>`, then a5=PASS or a5=FAIL (exit 0 or 1; 2 for bad arguments):
  A5.1  make target at the start commit exited 0 (start_target_exit=0 in a5.txt)
  A5.2  make target at the fix commit exited 0
  A5.3  make image PROFILE=none at the fix commit exited 0, and its manifest is there and non-empty
  A5.4  make image PROFILE=trace at the fix commit exited 0 (the real traceprinter passed sdp-target's checks), and its
        manifest holds exactly one traceprinter_package= line, naming the package of plan fact F3, exactly one
        traceprinter_sha256= line with F3's SHA-256, and exactly one `<sha256>  stage/bin/traceprinter` line, with it
  A5.5  the fix commit's stamp has one program_sha256 line per file in its build/target/x86_64/, with that file's
        SHA-256, and at least one
  A5.6  both builds made the same program names, and each program's .text, .rodata and .data are EQUAL (sections.txt)
  A5.7  make deploy PROFILE=none at the fix commit exited 0, and the stamp its sub-make wrote names the SDP's
        make (make_source=sdp ...) with the make_sha256 of green's own make target stamp: the sub-makes ran the
        parent's make, the one the owner's PATH finds first after qnxsdp-env.sh
  A5.8  (Q9) make -i target at the fix commit, with the make on PATH and with /usr/bin/make: each exited 2 with
        the parse-time -i line (scope 1), and the stamp's SHA-256 is the same before and after
  A5.9  (Q9) make ktrace-decode RUN_DIR=<the committed traced run> at the fix commit exited 0, decode.txt has at least
        one row= line, and its traceprinter_sha256= is the host traceprinter's SHA-256 a5.sh recorded
--traceprinter PACKAGE SHA256 replaces F3's values (for the sandbox trial's fake SDP only; a5.sh never passes it).
Missing or empty evidence is a FAIL, never a PASS."""

import os
import re
import sys

PROGRAM_LINE = re.compile(r"^program_sha256 ([0-9a-f]{64}) (\S+)$")
SHA_LINE = re.compile(r"^([0-9a-f]{64})  (\S+)$")
SECTION_LINE = re.compile(r"^section (\S+): (.*)$")


def read(out, name):
    p = os.path.join(out, name)
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def exits(a5):
    return dict(re.findall(r"(?m)^(\w+_exit)=(\d+)$", a5 or ""))


def sha_file(text):
    out = {}
    for line in (text or "").splitlines():
        m = SHA_LINE.match(line)
        if m:
            out[m.group(2)] = m.group(1)
    return out


# plan fact F3 (facts.txt): the real SDP's traceprinter and the one descriptor that lists it
TRACEPRINTER_PACKAGE = "com.qnx.qnx800.target.microkernel.tools 0.1.0.00132T202605281115L"
TRACEPRINTER_SHA256 = "b0da37a44041f4d8ba14bb542367d4449baa63726412ff67724434b5a93cc7a6"


def key_lines(text, key):
    return [l[len(key) + 1:] for l in (text or "").splitlines() if l.startswith(key + "=")]


def main(argv):
    package, tp_sha = TRACEPRINTER_PACKAGE, TRACEPRINTER_SHA256
    if len(argv) == 4 and argv[1] == "--traceprinter":
        package, tp_sha, argv = argv[2], argv[3], argv[:1]
    if len(argv) != 1 or not os.path.isdir(argv[0]):
        print("usage: a5_check.py OUT [--traceprinter PACKAGE SHA256] (OUT: the folder a5.sh wrote)")
        return 2
    out = argv[0]
    a5 = read(out, "a5.txt")
    e = exits(a5)
    results = []

    def cond(n, ok, what):
        results.append(ok)
        print("A5.%d %s %s" % (n, "PASS" if ok else "FAIL", what))

    cond(1, e.get("start_target_exit") == "0", "make target at the start commit: exit %s" % e.get("start_target_exit"))
    cond(2, e.get("green_target_exit") == "0", "make target at the fix commit: exit %s" % e.get("green_target_exit"))
    man = read(out, "green-manifest-none.txt")
    cond(3, e.get("green_image_none_exit") == "0" and bool(man),
         "make image PROFILE=none at the fix commit: exit %s, manifest %s" % (
             e.get("green_image_none_exit"), "%d bytes" % len(man) if man else "missing or empty"))
    tman = read(out, "green-manifest-trace.txt")
    pk, sh = key_lines(tman, "traceprinter_package"), key_lines(tman, "traceprinter_sha256")
    staged = [h for h, p in (SHA_LINE.match(l).groups() for l in (tman or "").splitlines() if SHA_LINE.match(l))
              if p == "stage/bin/traceprinter"]
    cond(4, e.get("green_image_trace_exit") == "0" and bool(tman) and pk == [package] and sh == [tp_sha]
         and staged == [tp_sha],
         "make image PROFILE=trace at the fix commit: exit %s, manifest %s; traceprinter_package %r, "
         "traceprinter_sha256 %r, stage/bin/traceprinter lines %r (want %r and %s once each)" % (
             e.get("green_image_trace_exit"), "%d bytes" % len(tman) if tman else "missing or empty", pk, sh, staged,
             package, tp_sha))
    stamp = read(out, "green-stamp.txt") or ""
    lines = [PROGRAM_LINE.match(l) for l in stamp.splitlines() if l.startswith("program_sha256")]
    stamp_progs = {m.group(2): m.group(1) for m in lines if m}
    files = sha_file(read(out, "green-bin.sha256"))
    ok4 = bool(files) and all(lines) and len(lines) == len(stamp_progs) and stamp_progs == files
    cond(5, ok4, "the stamp's program lines against the files built: %d lines, %d files, %s" % (
        len(lines), len(files), "equal" if stamp_progs == files else "DIFFERENT: %s" % sorted(
            set(stamp_progs.items()) ^ set(files.items()))))
    start_files = sha_file(read(out, "start-bin.sha256"))
    secs = {}
    for line in (read(out, "sections.txt") or "").splitlines():
        m = SECTION_LINE.match(line)
        if m:
            secs[m.group(1)] = m.group(2)
    names_equal = bool(files) and sorted(start_files) == sorted(files)
    bad = sorted(p for p in files if not (p in secs and re.fullmatch(
        r"\s*\.text=EQUAL\(\d+/\d+ bytes\) \.rodata=EQUAL\(\d+/\d+ bytes\) \.data=EQUAL\(\d+/\d+ bytes\)", secs[p])))
    same_file = sum(1 for p in files if start_files.get(p) == files[p])
    cond(6, names_equal and not bad, "the same %d program names in both builds: %s; sections EQUAL for %d of %d%s "
         "(whole files byte-identical: %d, not a condition)" % (
             len(files), names_equal, len(files) - len(bad), len(files),
             "; not EQUAL: " + " ".join(bad) if bad else "", same_file))
    dstamp = read(out, "green-deploy-stamp.txt")
    src_lines, dsha = key_lines(dstamp, "make_source"), key_lines(dstamp, "make_sha256")
    gsha = key_lines(stamp, "make_sha256")
    cond(7, e.get("green_deploy_exit") == "0" and bool(dstamp) and len(src_lines) == 1
         and src_lines[0].startswith("sdp ") and len(dsha) == 1 and dsha == gsha,
         "make deploy PROFILE=none at the fix commit: exit %s, its stamp %s; make_source %r, make_sha256 %r "
         "(green's make target stamp: %r)" % (e.get("green_deploy_exit"), "there" if dstamp else "missing or empty",
                                               src_lines, dsha, gsha))
    # A5.8 (Q9): make -i target, refused while make reads the Makefile, with both real makes; nothing built
    refuse = dict(re.findall(r"(refuse_\w+?)=(\S+)", a5 or ""))
    i_line = re.compile(r"^Makefile:[0-9]+: \*\*\* refusing: the make flag -i is refused: it passes over a refused step "
                        r"and goes on; make stopped while reading the Makefile \(T-01f scope 1\)\.  Stop\.$")
    parts = []
    ok8 = True
    for label in ("path", "system"):
        console = read(out, "refuse-%s.txt" % label) or ""
        has = any(i_line.match(l.rstrip("\r")) for l in console.splitlines())
        rc, b, a = (refuse.get("refuse_%s_%s" % (label, k)) for k in ("exit", "stamp_before", "stamp_after"))
        good = rc == "2" and has and b is not None and b not in ("none", "") and a == b
        ok8 = ok8 and good
        parts.append("%s: exit %s, the -i line %s, stamp %s" % (label, rc, "found" if has else "NOT found",
                                                              "unchanged" if b and b != "none" and a == b else
                                                              "CHANGED or missing (%s, %s)" % (b, a)))
    cond(8, ok8, "make -i target at the fix commit: " + "; ".join(parts))
    # A5.9 (Q9): ktrace-decode with the SDP's host traceprinter on a committed traced run
    dec = read(out, "green-decode.txt")
    host_tp = key_lines(a5, "host_traceprinter_sha256")
    rows = [l for l in (dec or "").splitlines() if l.startswith("row=")]
    dtp = key_lines(dec, "traceprinter_sha256")
    cond(9, e.get("green_decode_exit") == "0" and bool(dec) and bool(rows) and len(host_tp) == 1
         and len(host_tp[0]) == 64 and dtp == host_tp,
         "make ktrace-decode at the fix commit: exit %s, decode.txt %s, %d row(s); traceprinter_sha256 %r, the host "
         "traceprinter's %r" % (e.get("green_decode_exit"), "there" if dec else "missing or empty", len(rows), dtp,
                                 host_tp))
    ok = bool(results) and all(results)
    print("a5=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
