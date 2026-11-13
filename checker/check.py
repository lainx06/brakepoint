#!/usr/bin/env python3
"""The checker (T-04a): verdicts for the rows of one recorded lab run, from the simulated robot's motion.

  check.py matrix RUN_DIR --rows C1,C2,... [--out DIR]
      Judges the named rows of the lab run folder RUN_DIR by the rules K1-K4 (docs/checker-rules.md) and prints the
      verdict matrix. With --out, also writes <row>.md and <row>.json for every row, and matrix.md and matrix.json.

Verdicts are PASS, FAIL or INCONCLUSIVE; a rule that has nothing to judge is reported as "does not apply". Missing or
incomplete evidence is INCONCLUSIVE, never PASS: the run gate, the row gate and each rule's inputs are checked first
(checker/evidence_in.py), and there is no option to skip them. The checker judges plant motion only, never a
controller's own output; it contains no AI and makes no network call (rulings R53, R54a).

Exit status: 0 the check ran (whatever the verdicts); 2 bad arguments; 3 the checker itself failed on some row
(those rules are INCONCLUSIVE).
"""

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import evidence_in  # noqa: E402
import report  # noqa: E402
import rules  # noqa: E402

REPO = os.path.dirname(HERE)
CHECKER_FILES = ("checker/check.py", "checker/evidence_in.py", "checker/rules.py", "checker/report.py",
                 "host/evidence.py")
LABEL_RE = re.compile(r"[A-Za-z0-9-]{1,24}")


def blocked(reason):
    """Every rule INCONCLUSIVE: the evidence for the row could not be used, so not even "applies" is known."""
    return [{"rule": name, "applies": None, "verdict": rules.INCONCLUSIVE, "reason": reason, "facts": {},
             "chain": None} for name, _ in rules.RULES]


def file_sha(path):
    with open(os.path.join(REPO, path), "rb") as f:
        return evidence_in.sha256(f.read())


def judge_run(run_dir, labels, fixtures_dir=evidence_in.FIXTURES):
    """Judge the rows `labels` of the run folder; everything the reports need, as one object."""
    run = {"run": os.path.basename(os.path.normpath(run_dir)), "rows": [], "not_judged": [], "errors": 0,
           "thresholds": None, "gate_ran": False, "run_gate": [], "env": {}, "hashes": {},
           "checker_sha256": {p: file_sha(p) for p in CHECKER_FILES}}
    reason = log = man = None
    try:
        run["thresholds"] = evidence_in.load_thresholds()
    except evidence_in.Refused as e:
        reason = str(e)
    if reason is None:
        run["run_gate"] = evidence_in.run_gate(run_dir)
        run["gate_ran"] = True
        if run["run_gate"]:
            detail = next((l for l in run["run_gate"][1:] if l.startswith("a6: - ")), "")
            reason = run["run_gate"][0] + ("; " + detail if detail else "")
    if reason is None:
        try:
            log, man, run["env"], run["hashes"] = evidence_in.read_run(run_dir)
        except evidence_in.Refused as e:
            reason = str(e)
    for label in labels:
        entry = {"row": label, "identity": None, "section": None, "results": None}
        if reason is not None:
            entry["results"] = blocked(reason)
        else:
            try:
                row = evidence_in.read_row(log, man, label, run["thresholds"], fixtures_dir)
            except evidence_in.Refused as e:
                entry["results"] = blocked(str(e))
            except Exception as e:   # docs/checker-rules.md: an error inside the checker is INCONCLUSIVE, exit non-zero
                entry["results"] = blocked("the checker failed while reading this row (%s)" % type(e).__name__)
                run["errors"] += 1
            else:
                entry["identity"] = {k: row[k] for k in ("controller", "controller_sha256", "scenario",
                                                         "scenario_sha256", "fault", "at_tick")}
                entry["section"] = {"lidar_latency_ticks": row["sc"]["lidar_latency_ticks"],
                                    "brake_mm_s2": row["sc"]["brake_mm_s2"],
                                    "log_latency_ticks": row["sc"]["log_latency_ticks"],
                                    "max_lateness_ns": row["summary"].get("max_lateness_ns", "not recorded"),
                                    "stalls": row["stalls"]}
                entry["results"] = []
                for name, rule in rules.RULES:
                    try:
                        entry["results"].append(rule(row, run["thresholds"]["values"]))
                    except Exception as e:   # as above: never PASS on a checker error
                        entry["results"].append(rules.inconclusive(
                            name, "the checker failed while judging this rule (%s)" % type(e).__name__))
                        run["errors"] += 1
        run["rows"].append(entry)
    if log is not None:
        run["not_judged"] = sorted(n for n in log.sections if evidence_in.evidence.is_simd_section(n)
                                   and n[len("simd."):] not in labels)
    return run


def parse_rows(text):
    labels = text.split(",")
    if not all(LABEL_RE.fullmatch(l) for l in labels) or len(set(labels)) != len(labels):
        raise argparse.ArgumentTypeError("--rows needs distinct row labels separated by commas, like C1,C2")
    return labels


def main(argv):
    ap = argparse.ArgumentParser(description="Verdicts K1-K4 for the rows of one recorded lab run.")
    sub = ap.add_subparsers(dest="command", required=True)
    m = sub.add_parser("matrix", help="judge the named rows and print the verdict matrix")
    m.add_argument("run_dir")
    m.add_argument("--rows", required=True, type=parse_rows)
    m.add_argument("--out")
    a = ap.parse_args(argv)
    if not os.path.isdir(a.run_dir):
        ap.error("no such run folder: %s" % a.run_dir)
    run = judge_run(a.run_dir, a.rows)
    matrix_obj, matrix_md = report.matrix(run)
    files = {"matrix.json": report.dump(matrix_obj), "matrix.md": matrix_md}
    for entry in run["rows"]:
        obj, md = report.row_report(run, entry)
        files["%s.json" % entry["row"]], files["%s.md" % entry["row"]] = report.dump(obj), md
    sys.stdout.write(matrix_md)
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        for name, text in sorted(files.items()):
            with open(os.path.join(a.out, name), "w", encoding="utf-8", newline="") as f:
                f.write(text)
        print("wrote %d files to %s" % (len(files), a.out))
    if run["errors"]:
        print("check: the checker failed on %d rule(s) or row(s); those are INCONCLUSIVE" % run["errors"])
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
