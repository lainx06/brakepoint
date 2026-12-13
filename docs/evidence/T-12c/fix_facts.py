"""fix_facts.py: throwaway, not product code (T-12c, R415 item 2; a fact for the lead, no verdict of this card). Codex's
F2 report ends: "Reject a candidate equal to SPAWN's pid in restarted_controller() and keep the motor doubt open for an
original-pid open after F8." R415 item 2 rules the first half. This prints what the fixed checker says of Codex's own
row for every rule and for the doubt "another client was given the motor", so the lead can read the second half:
the row of tests/host/test_t12b_k8.py's harness (F8 at tick 400 kills pid 11, SPAWN's pid; the motor opened again at
tick 420 by pid 11 with the controller's identity; commands from 421; EXIT restarted_pid=11), beside the same row with
a new pid 21 (the calibration list's h-k8-pass). The rules' own results, before the doubts and the timing gate.
    python3 -I -B docs/evidence/T-12c/fix_facts.py          (repository root; a swapped tree)
Prints lines only; exit 0 when it ran."""
import importlib.util
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
TESTS = os.path.join(REPO, "tests", "host")


def main():
    spec = importlib.util.spec_from_file_location("t12c_facts_k8", os.path.join(TESTS, "test_t12b_k8.py"))
    k8 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(k8)
    k8.setUpModule()
    try:
        rows = (("Codex's F2 row (pid 11 again, EXIT restarted_pid=11)",
                 k8.row_of("f8", k8.lines_of("f8", k8.restart(11, 420) + k8.accepts(421, 600)), "11")),
                ("the same entries with a new pid 21 (h-k8-pass)", k8.host_row("h-k8-pass")))
        for what, row in rows:
            print("ROW %s: SPAWN pid %d" % (what, row["pgid"]))
            for name, fn in k8.M["r8"].RULES:
                res = fn(row, k8.M["th"]["values"])
                verdict = res["verdict"] if res["applies"] is not False else "does not apply"
                print("  %s %s%s" % (name, verdict, ": " + res["reason"] if res.get("reason") else ""))
            d = k8.M["doubts"].other_client(row)
            print("  doubt %r: open=%s (%s)" % (d["doubt"], d["open"], d["record"]))
            print("  doubts.restarted(): %r" % (k8.M["doubts"].restarted(row),))
    finally:
        k8.tearDownModule()
    return 0


if __name__ == "__main__":
    sys.exit(main())
