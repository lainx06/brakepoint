#!/usr/bin/env python3
"""checker-v8-pre's additions to the lab's shared evidence reader (T-12 step 2; R385 item 1; plan section 3, the
`host/evidence.py` row; docs/checker-rules-v8.md, "Section forms"). Working name checker-v8-pre: not a tag, not frozen;
engineering output, not published (R187).

host/evidence.py is unchanged beside this file (it is guarded by the baseline and pinned by checker-v7's records); at
the swap after T-12b it takes these names. Everything not named here is host/evidence.py's own, re-exported below, so a
caller (host/a6_forms8.py's run gate) can use this module where it used host/evidence.py.

What this file adds, each against docs/trace-format.md:
  - the line kinds of the T-07 form and the allowance records, LAUNCH, CYCLE and REJECT, are plant-trace lines owned
    by a simd section ("Parser rules"; T-17 list item 2, T-11b list item 1): one outside every simd section is a
    problem for the whole run and corrupts the section it is in, as for the committed kinds;
  - a line inside a simd section whose kind is not a plant-trace kind corrupts that section (F-S1-2, R330: the parser
    rules say the parser refuses unknown kinds; host/evidence.py passes them through);
  - FAULT F8 is accept-log input, as F2 and F3 are ("Accept log and replay", T-07b): the accept log and its hash keep
    it (host/evidence.py drops it);
  - the form of a simd section: a committed form, the T-07 form or the 2D form, and a section that mixes forms named as
    such (R384 item 5; T-17 list item 1);
  - check-run compares every section hash a TEST line records (trace_sha256, runner_section_sha256) with a printed
    section of the same log (F-S1-1, R330: check-run printed PASS on a copy whose serial.log had lines added; only
    a6's Q12 saw it).

The marker rules (sections, BEGIN/END/DONE) are host/evidence.py's parse, called unchanged: this file only adds
problems to its result, so the lab and the checker cannot disagree about what a section is (R58 Q9).
"""

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import evidence  # noqa: E402
from evidence import (  # noqa: E402,F401  (re-exported: the reader's other names, unchanged)
    BEGIN_RE, DEFAULT_LOCKS, DONE_RE, END_RE, LAB_TEST, MARKER, MOTOR_TEST, RUNNER_KINDS, SIM_TEST, boot_test_problems,
    expected_for, is_runner_section, is_simd_section, kv, lines_of, plant_text, read_text, section_text, sha_text,
    writer_plain)

NEW_SIMD_KINDS = ("LAUNCH", "CYCLE", "REJECT")   # docs/trace-format.md, "The T-07 form" and "REJECT and the allowance
#                                                   records"
SIMD_KINDS = evidence.SIMD_KINDS + NEW_SIMD_KINDS
INPUT_FAULT_RE = re.compile(r"^FAULT \d+ F[238] ")   # "Accept log and replay": F8 joins F2 and F3 (T-07b)
TEST_SHA_RE = re.compile(r"^TEST \S+ .* (trace_sha256|runner_section_sha256)=([0-9a-f]{64})(?: |$)")
FORMS = ("committed", "t07", "2d")


def kind(line):
    return line.split(" ", 1)[0]


def parse(text, feature_owner=None, test_owner=MOTOR_TEST):
    """host/evidence.py's parse, then the new kinds' ownership and the unknown-kind rule (F-S1-2) added to its result.
    The walk below follows parse's own section tracking: BEGIN opens, any END closes, DONE is after the sections."""
    log = evidence.parse(text, feature_owner, test_owner)
    current = None
    after_done = False
    for n, line in enumerate(lines_of(text), 1):
        if line.startswith(MARKER):
            b, e, d = BEGIN_RE.match(line), END_RE.match(line), DONE_RE.match(line)
            if b:
                current = b.group(1)
            elif e:
                current = None
            elif d:
                after_done = True
            continue
        k = kind(line)
        if k in NEW_SIMD_KINDS:
            # as host/evidence.py treats a committed plant-trace kind (its parse, "owner == SIMD_OWNER")
            if after_done:
                log.problems.append("line %d: plant-trace line %r after DONE" % (n, k))
            if not is_simd_section(current):
                why = "line %d: plant-trace line %r outside a simd section" % (n, k)
                log.problems.append(why)
                if current is not None:
                    log.mark(current, why)
        elif is_simd_section(current) and k not in SIMD_KINDS and \
                evidence.result_owner(line, feature_owner or {}, test_owner) is None:
            log.mark(current, "line %d: %r is not a plant-trace line kind (docs/trace-format.md, \"Parser rules\")"
                     % (n, line[:40]))
    return log


def is_input_line(line):
    """A line of the accept log: WRITER, ACCEPT, LOG, FAULT F2/F3/F8 (not F1/F4-F7: made from the scenario)."""
    return line.startswith(("WRITER ", "ACCEPT ", "LOG ")) or INPUT_FAULT_RE.match(line) is not None


def accept_log(lines):
    """The accept log a replay takes, each line with "\\n" (host/evidence.py's, with FAULT F8 kept)."""
    return "".join(writer_plain(l) + "\n" for l in lines if is_input_line(l))


def trace_hashes(log):
    """host/evidence.py's trace_hashes with this file's accept log."""
    out = []
    for name, sec in log.sections.items():
        if is_simd_section(name):
            lines = sec["lines"]
            out.append((name, sum(1 for l in lines if l.startswith("TRACE ")), sha_text(plant_text(lines)),
                        sha_text(accept_log(lines)), sha_text(section_text(name, sec)), log.section_problems(name)))
    return out


def section_form(lines):
    """(form, None) with form one of FORMS, or (None, reason) for a section that mixes forms or has no SCENARIO line.
    A section is 2D only when its SCENARIO line (" plant=2d ") and its LAUNCH line ("plant=2d") both say so
    (docs/trace-format.md, "The 2D form"); a committed form has no LAUNCH, CYCLE or REJECT line."""
    if not lines or not lines[0].startswith("SCENARIO "):
        return None, "the first line is not SCENARIO"
    scen2d = " plant=2d " in lines[0]
    launches = [l for l in lines if l.startswith("LAUNCH ")]
    if not launches:
        if scen2d:
            return None, "a mixed section: a 2D SCENARIO line in a section of a committed form (no LAUNCH line)"
        new = next((l for l in lines if kind(l) in ("CYCLE", "REJECT")), None)
        if new is not None:
            return None, "a mixed section: a %s line in a section of a committed form (no LAUNCH line)" % kind(new)
        return "committed", None
    if len(launches) != 1:
        return None, "%d LAUNCH lines (exactly one)" % len(launches)
    m = re.fullmatch(r"LAUNCH prefix=\S+ contract=([45]) plant=(1d|2d)", launches[0])
    if m is None:
        return None, "the LAUNCH line is not in its form: %r" % launches[0][:60]
    if (m.group(2) == "2d") != scen2d:
        return None, "a mixed section: SCENARIO %s, LAUNCH plant=%s" % ("plant=2d" if scen2d else "1D", m.group(2))
    form = "2d" if scen2d else "t07"
    width = 51 if scen2d else 13
    for line in lines:
        f = line.split(" ")
        if f[0] == "TRACE" and len(f) != width:
            return None, "a mixed section: a TRACE line of %d fields in a %s section" % (len(f) - 1, form)
        if f[0] == "CONTACT" and (len(f) == 6 and f[2].startswith("with=")) != scen2d:
            return None, "a mixed section: a CONTACT line of the other form in a %s section" % form
        if f[0] == "ACCEPT" and len(f) != (5 if scen2d else 4):
            return None, "a mixed section: an ACCEPT line of %d fields in a %s section" % (len(f) - 1, form)
    return form, None


def section_hash_problems(log):
    """F-S1-1: every section hash a TEST line records must be the SHA-256 of a printed section of the same log, of the
    kind it names (trace_sha256: a simd section; runner_section_sha256: a runner section). a6's Q12 also checks which
    section; this only checks that the log was not changed after the rows hashed it."""
    simd = {sha_text(section_text(n, s)) for n, s in log.sections.items() if is_simd_section(n)}
    runner = {sha_text(section_text(n, s)) for n, s in log.sections.items() if is_runner_section(n)}
    p = []
    for sec in log.sections.values():
        for line in sec["lines"]:
            for key, sha in re.findall(r" (trace_sha256|runner_section_sha256)=([0-9a-f]{64})(?= |$)", line) \
                    if line.startswith("TEST ") else ():
                if sha not in (simd if key == "trace_sha256" else runner):
                    p.append("serial.log: %s %s=%s... is not the hash of any printed %s section" % (
                        " ".join(line.split(" ")[:2]), key, sha[:16], "simd" if key == "trace_sha256" else "runner"))
    return p


def run_problems(run_dir, locks_dir=DEFAULT_LOCKS):
    """host/evidence.py's run cross-checks, then the section hashes of F-S1-1."""
    p = evidence.run_problems(run_dir, locks_dir)
    exp = expected_for(os.path.basename(os.path.normpath(run_dir)))
    profile = exp["profile"] if exp else None
    owner = SIM_TEST if profile == "sim" else (LAB_TEST if profile == "lab" else MOTOR_TEST)
    return p + section_hash_problems(parse(read_text(os.path.join(run_dir, "serial.log")) or "", test_owner=owner))


def main(argv):
    ap = argparse.ArgumentParser(description="checker-v8-pre (working name; not a tag, not frozen): host/evidence.py's "
                                             "check-run and trace-hashes with the forms of T-12")
    ap.add_argument("command", choices=["check-run", "trace-hashes"])
    ap.add_argument("run_dir")
    ap.add_argument("--locks", default=DEFAULT_LOCKS)
    a = ap.parse_args(argv)
    if not os.path.isdir(a.run_dir):
        print("evidence8: no such folder %s" % a.run_dir)
        return 1
    exp = expected_for(os.path.basename(os.path.normpath(a.run_dir)))
    if a.command == "trace-hashes":
        owner = SIM_TEST if exp and exp["profile"] == "sim" else MOTOR_TEST
        rows = trace_hashes(parse(read_text(os.path.join(a.run_dir, "serial.log")) or "", test_owner=owner))
        for name, n, plant, alog, whole, probs in rows:
            print("%s trace_lines=%d plant_sha256=%s accept_log_sha256=%s section_sha256=%s%s"
                  % (name, n, plant, alog, whole, "" if not probs else " PROBLEMS: " + "; ".join(probs)))
        bad = not rows or any(r[5] for r in rows)
        print("trace-hashes: %d simd section(s), %s" % (len(rows), "problems" if bad else "markers clean"))
        return 1 if bad else 0
    problems = run_problems(a.run_dir, a.locks)
    if exp and exp["suite"] == "boot-test":
        problems += boot_test_problems(parse(read_text(os.path.join(a.run_dir, "serial.log")) or ""))
    name = os.path.basename(os.path.normpath(a.run_dir))
    for prob in problems:
        print("  - %s" % prob)
    print("%s run=%s (%d problem(s))" % ("PASS" if not problems else "FAIL", name, len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
