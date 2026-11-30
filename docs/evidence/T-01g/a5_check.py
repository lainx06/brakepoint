#!/usr/bin/env python3
"""T-01g A5 (card A5; plan.md section 5; R316 Q5): the owner's real build, judged from the files a5.sh wrote in OUT.
T-01f's approved a5_check.py form (docs/evidence/T-01f/a5_check.py) with T-01g's conditions.

  python3 -I -B docs/evidence/T-01g/a5_check.py OUT

One line per condition, `A5.<n> PASS|FAIL <what>`, then a5=PASS or a5=FAIL (exit 0 or 1; 2 for bad arguments):
  A5.1  at the start commit b6fb141, make target and make matrix-ctl CTRL=target/controllers/reference.c
        NAME=reference exited 0 (start_target_exit=0, start_matrix_ctl_exit=0 in a5.txt)
  A5.2  at the start commit, make image PROFILE=matrix exited non-zero, its console holds the line `build_tools:
        refusing: the stamp names the program reference twice`, and it wrote no deploy manifest (start_manifest=absent)
  A5.3  at the fix commit, make target and make image PROFILE=none exited 0, and that manifest is there and non-empty
  A5.4  at the fix commit, the calibration build's three steps (make target, make matrix-ctl with the same arguments,
        make image PROFILE=matrix) exited 0, and make matrix-ctl printed the line `the calibration build: reference is
        the lab's own binary (the stamp's program line for it); no second line`
  A5.5  the fix commit's calibration stamp holds exactly one `program_sha256 <sha256> reference` line, and its SHA-256
        is the stamp's matrix_ctl_bin_sha256, the file build/target/x86_64/reference's, and the matrix manifest's one
        `<sha256>  stage/bin/reference` line; the image's stage/bin holds exactly lab_test, reference, runner and simd
  A5.6  each make target stamp (start's and the fix commit's first) has one program_sha256 line per file make target
        made, with that file's SHA-256, and at least one
  A5.7  both make targets made the same program names, and each program's .text, .rodata and .data are EQUAL
        (sections.txt; CLAUDE.md, T-01 M4: whole files differ between builds made in two folders)
The whole-file SHA-256s of the two make targets are printed as data (`data:` lines), not judged. Missing or empty
evidence is a FAIL, never a PASS."""

import os
import re
import sys

PROGRAM_LINE = re.compile(r"^program_sha256 ([0-9a-f]{64}) (\S+)$")
SHA_LINE = re.compile(r"^([0-9a-f]{64})  (\S+)$")
SECTION_LINE = re.compile(r"^section (\S+): (.*)$")
TWICE = "build_tools: refusing: the stamp names the program reference twice"
CAL_LINE = "the calibration build: reference is the lab's own binary (the stamp's program line for it); no second line"


def read(out, name):
    try:
        with open(os.path.join(out, name), encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def lines(text):
    return [l[:-1] if l.endswith("\r") else l for l in (text or "").split("\n")]


def sha_file(text):
    out = {}
    for line in lines(text):
        m = SHA_LINE.match(line)
        if m:
            out[m.group(2)] = m.group(1)
    return out


def programs(stamp):
    return [PROGRAM_LINE.match(l).groups() for l in lines(stamp) if PROGRAM_LINE.match(l)]


def main(argv):
    if len(argv) != 1:
        print("usage: a5_check.py OUT")
        return 2
    out = argv[0]
    a5 = read(out, "a5.txt") or ""
    ex = dict(re.findall(r"(?m)^(\w+_exit)=(\d+)$", a5))
    res = []

    def cond(n, ok, what):
        res.append(bool(ok))
        print("A5.%d %s %s" % (n, "PASS" if ok else "FAIL", what))

    cond(1, ex.get("start_target_exit") == "0" and ex.get("start_matrix_ctl_exit") == "0",
         "start: make target exit %s, make matrix-ctl exit %s" % (ex.get("start_target_exit"),
                                                                 ex.get("start_matrix_ctl_exit")))
    img = read(out, "start-image-matrix.txt")
    absent = re.search(r"(?m)^start_manifest=absent$", a5) is not None
    cond(2, ex.get("start_image_matrix_exit") not in (None, "0") and TWICE in lines(img) and absent,
         "start: make image PROFILE=matrix exit %s, the refusal line %s, deploy manifest %s" % (
             ex.get("start_image_matrix_exit"), "found" if img and TWICE in lines(img) else "NOT found",
             "absent" if absent else "not recorded absent"))
    man_none = read(out, "green-manifest-none.txt")
    cond(3, ex.get("green_target_exit") == "0" and ex.get("green_image_none_exit") == "0" and bool(man_none),
         "fix: make target exit %s, make image PROFILE=none exit %s, its manifest %s" % (
             ex.get("green_target_exit"), ex.get("green_image_none_exit"), "there" if man_none else "MISSING or empty"))
    ctl = read(out, "green-matrix-ctl.txt")
    steps = [ex.get(k) for k in ("green_cal_target_exit", "green_matrix_ctl_exit", "green_image_matrix_exit")]
    cond(4, steps == ["0", "0", "0"] and CAL_LINE in lines(ctl),
         "fix: the calibration build's exits %s, the calibration line %s" % (
             " ".join(str(s) for s in steps), "found" if ctl and CAL_LINE in lines(ctl) else "NOT found"))
    st = read(out, "green-matrix-stamp.txt")
    man = read(out, "green-manifest-matrix.txt")
    ref = [s for s, n in programs(st) if n == "reference"]
    kv = dict(l.split("=", 1) for l in lines(st) if "=" in l and not l.startswith(("#", " ")))
    bins = sha_file(read(out, "green-matrix-bin.sha256"))
    staged = [m.group(1) for m in (SHA_LINE.match(l) for l in lines(man)) if m and m.group(2) == "stage/bin/reference"]
    stage = sorted(l for l in lines(read(out, "green-matrix-stage-bin.txt")) if l)
    ok = (len(ref) == 1 and kv.get("matrix_ctl_bin_sha256") == ref[0] and bins.get("reference") == ref[0]
          and staged == ref and stage == ["lab_test", "reference", "runner", "simd"])
    cond(5, ok, "fix: the calibration stamp's reference lines %d, matrix_ctl_bin_sha256 %s, the file %s, the manifest's "
         "stage/bin/reference lines %d %s; stage/bin %s" % (
             len(ref), "equal" if ref and kv.get("matrix_ctl_bin_sha256") == ref[0] else "NOT equal",
             "equal" if ref and bins.get("reference") == ref[0] else "NOT equal", len(staged),
             "equal" if staged == ref and ref else "NOT equal", " ".join(stage) or "MISSING"))
    good, parts = True, []
    for c in ("start", "green"):
        progs = programs(read(out, "%s-target-stamp.txt" % c))
        files = sha_file(read(out, "%s-target-bin.sha256" % c))
        names = [n for _, n in progs]
        same = bool(progs) and len(set(names)) == len(names) and dict((n, s) for s, n in progs) == files
        good &= same
        parts.append("%s %d program line(s), %d file(s), %s" % (c, len(progs), len(files), "equal" if same else
                                                                  "NOT equal"))
    cond(6, good, "the make target stamps' program lines against the files: " + "; ".join(parts))
    sb, gb = sha_file(read(out, "start-target-bin.sha256")), sha_file(read(out, "green-target-bin.sha256"))
    secs = {}
    for l in lines(read(out, "sections.txt")):
        m = SECTION_LINE.match(l)
        if m:
            secs[m.group(1)] = m.group(2)
    # SECTION_LINE's ": " takes the space a2_sections.sh prints before .text (the first trial's fault, a5-trial-try1.txt)
    eq = all(re.fullmatch(r"\.text=EQUAL\(\d+/\d+ bytes\) \.rodata=EQUAL\(\d+/\d+ bytes\) \.data=EQUAL\(\d+/\d+ bytes\)",
                          secs.get(p, "")) for p in gb)
    cond(7, bool(gb) and sorted(sb) == sorted(gb) and sorted(secs) == sorted(gb) and eq,
         "the programs: start %s, fix %s; sections compared %d, all EQUAL: %s" % (
             " ".join(sorted(sb)) or "none", " ".join(sorted(gb)) or "none", len(secs), eq))
    for p in sorted(set(sb) | set(gb)):
        print("data: %s whole file start %s fix %s (%s)" % (p, sb.get(p, "none")[:16], gb.get(p, "none")[:16],
                                                           "equal" if sb.get(p) == gb.get(p) else "differ"))
    ok = all(res) and len(res) == 7
    print("a5=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
