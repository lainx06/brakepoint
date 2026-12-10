#!/usr/bin/env python3
"""step5_d47.py: throwaway, facts only (T-12b plan step 5; docs/spec-v1.md D4.7, ruled (a) by R255): checker8's row
gate, rules and timing gate (checker8/gates.py) on D4.7's four committed rows, read from the working tree. Prints per
row the measure, every late cycle with its lateness in ns and as the gate prints it, the largest lateness and overrun,
"within" or "outside" the limit, and each rule's verdict before and after the gate, with the withheld rule's reason.
Usage, from the repository root: python3 -I -B docs/evidence/T-12b/step5_d47.py"""
import importlib.util
import os
import sys

REPO = os.getcwd()
ROWS = (("T-04b/runs/matrix-ai-patch-1-20261117T224649Z", "M1"), ("T-05/runs/lab-20261114T041215Z", "C5"),
        ("T-03b/runs/lab-20261116T155030Z", "C6"), ("T-04d/runs/lab-20261119T173829Z", "C9"))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    sys.path.insert(0, os.path.join(REPO, "host"))
    v8 = load("d47_evidence_in", "checker8/evidence_in.py")
    sys.path.insert(0, os.path.join(REPO, "checker8"))
    rules = load("d47_rules", "checker8/rules.py")
    sys.path.remove(os.path.join(REPO, "checker8"))
    gates = load("d47_gates", "checker8/gates.py")
    th = v8.load_thresholds()
    print("timing_limit_ns=%d (checker8/thresholds.json)" % th["values"]["timing_limit_ns"])
    for run, label in ROWS:
        log, man, _, _ = v8.read_run(os.path.join(REPO, "docs", "evidence", run))
        row = v8.read_row(log, man, label, th)
        before = [fn(row, th["values"]) for _, fn in rules.RULES]
        after, t = gates.timing_gate(row, before, th["values"])
        print("ROW %s %s ticks_total=%d" % (run, label, row["sc"]["ticks_total"]))
        print("    measure: %s; judged cycles %d" % (t["measure"], t["judged"]))
        for k, lateness, overrun in t["late"]:
            print("    late: cycle %d lateness_ns=%d (%s ms) overrun_ns=%s" % (k, lateness, gates.ms(lateness),
                                                                           "not recorded" if overrun is None
                                                                           else overrun))
        print("    largest lateness %s; largest overrun %s; %s the limit" % (
            t["largest_lateness"], t["largest_overrun"] or "not recorded",
            "within" if t["within"] else "outside"))
        for b, a in zip(before, after):
            print("    %s %s -> %s%s" % (b["rule"], b["verdict"], a["verdict"],
                                       ": " + a["reason"] if a is not b else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
