#!/usr/bin/env python3
"""throwaway, not product code (T-12b plan step 10; R386 item 2 in docs/tasks/T-12.md, F-S2-a): before
host/a6_forms8.py recomputes SUMMARY's max_lateness_ns and contact on the committed forms, run that recompute over
every committed simd section and list any section it would refuse (a refusal is a stop).

host/a6_check.py's rule 10 (stall_summary_problems) checks the SUMMARY line's form with that line alone
(format_problems(name, summary)); a T-03a-form SUMMARY (log= and fault=) fails that lone-line check, so the recompute is
skipped on every T-03a, T-03b and T-03c section. The recompute below is a6's own (the same lines: max_lateness_ns from
the TRACE wall-time gaps less 10 ms, contact from the first 13-field TRACE with contact=1, its CONTACT lines exactly one
at that tick), run where a6 skipped it and the section's form, checked whole, has no problem.

Reads git's tree and blobs at HEAD, never the working tree: every serial.log under docs/evidence/, and every tracked
excerpt file (a name holding "excerpt", not a .py, holding a simd section; its line prefixes taken off as
tests/host/test_t12b_witness.py's excerpt_sections() does); runs git with PATH, HOME and LC_ALL only; writes nothing.
Usage (repository root):
  python3 -I -B docs/evidence/T-12b/step10_prescan.py
Last line: PRESCAN refused=<n> (0: no committed section is refused by the recompute).
"""
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import a6_forms8 as F  # noqa: E402  (its A6: host/a6_check.py's own functions; evidence8: the reader)

A6, E8 = F.A6, F.evidence8
PREFIX = re.compile(r"^ *[0-9]+(?:: |\t| \| )")   # an excerpt's line-number prefix (test_t12b_witness.PREFIX)


def git(*args):
    env = {"PATH": "/usr/bin:/bin", "HOME": os.path.expanduser("~"), "LC_ALL": "C"}
    r = subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, timeout=300, env=env,
                       stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise SystemExit("git %s: %s" % (" ".join(args), r.stderr.decode("utf-8", "replace").strip()))
    return r.stdout


def recompute(name, lines):
    """a6's rule-10 recompute (host/a6_check.py stall_summary_problems, the lines after its STALL checks), run on a
    committed-form section where a6's own lone-line check skipped it: (ran, problems)."""
    summary = [l for l in lines if l.startswith("SUMMARY ")]
    if len(summary) != 1 or not A6.format_problems(name, summary) or A6.format_problems(name, lines):
        return False, []
    traces = [l.split() for l in lines if l.startswith("TRACE ")]
    try:
        w = [int(f[-1]) for f in traces]
        ticks = [int(f[1]) for f in traces]
    except (ValueError, IndexError):
        return False, []
    gaps = {ticks[i]: max(w[i] - w[i - 1], 0) for i in range(1, len(w))}
    s = A6.tokens_kv(summary[0])
    p = []
    late = max(g - A6.TICK_NS for g in gaps.values()) if gaps else None
    if late is not None and int(s["max_lateness_ns"]) != late:
        p.append("%s: SUMMARY max_lateness_ns=%s, recomputed from the TRACE wall times: %d" % (
            name, s["max_lateness_ns"], late))
    first = next((int(f[1]) for f in traces if len(f) == 13 and f[11] == "1"), None)
    if s["contact"] != ("none" if first is None else str(first)):
        p.append("%s: SUMMARY contact=%s, the first TRACE tick with contact=1 is %s" % (name, s["contact"], first))
    contacts = [l.split()[1] for l in lines if l.startswith("CONTACT ")]
    if contacts != ([] if first is None else [str(first)]):
        p.append("%s: CONTACT lines %s, expected %s" % (name, contacts, "none" if first is None else
                                                        "one at tick %s" % first))
    return True, p


def main():
    head = git("rev-parse", "HEAD").decode().strip()
    tree = git("ls-tree", "-r", "--name-only", "HEAD").decode().splitlines()
    logs = [p for p in tree if p.startswith("docs/evidence/") and os.path.basename(p) == "serial.log"]
    excerpts = [p for p in tree if "excerpt" in os.path.basename(p) and not p.endswith(".py")]
    print("# HEAD %s; %d committed serial.log files under docs/evidence/, %d tracked excerpt files" % (
        head, len(logs), len(excerpts)))
    counts = dict(sections=0, committed=0, own_ran=0, skipped=0, ran=0, refused=0, new_form=0, other=0, files=0)
    for path in logs + excerpts:
        text = git("cat-file", "blob", "HEAD:%s" % path).decode("latin-1")
        if path in excerpts:
            if "CRASHLAB BEGIN simd" not in text:
                continue
            text = "\n".join(PREFIX.sub("", l.rstrip("\r"), count=1) for l in text.split("\n")) + "\n"
            log = E8.parse(text, test_owner="lab_test")
        else:
            log = E8.parse(text)
        counts["files"] += 1
        for name, sec in sorted(log.sections.items()):
            if not E8.is_simd_section(name):
                continue
            counts["sections"] += 1
            lines = sec["lines"]
            form, _ = E8.section_form(lines)
            if form in ("t07", "2d"):
                counts["new_form"] += 1   # a6_forms8's own recompute already runs on these
                continue
            if form != "committed":
                counts["other"] += 1
                continue
            counts["committed"] += 1
            summary = [l for l in lines if l.startswith("SUMMARY ")]
            if len(summary) == 1 and not A6.format_problems(name, summary):
                counts["own_ran"] += 1    # a6's own recompute runs here (the lone-line check passes)
                continue
            counts["skipped"] += 1
            ran, p = recompute(name, lines)
            if ran:
                counts["ran"] += 1
            else:
                print("NOT_RUN %s %s (one SUMMARY line: %s; the section's form whole: %s)" % (
                    path, name, len(summary) == 1, A6.format_problems(name, lines)[:1] or "no problem"))
            for x in p:
                counts["refused"] += 1
                print("REFUSED %s %s" % (path, x))
    print("PRESCAN files=%(files)d sections=%(sections)d committed_form=%(committed)d "
          "a6_recompute_ran=%(own_ran)d a6_recompute_skipped=%(skipped)d recomputed_here=%(ran)d "
          "new_form=%(new_form)d other_form=%(other)d" % counts)
    print("PRESCAN refused=%d" % counts["refused"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
