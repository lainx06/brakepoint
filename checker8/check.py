#!/usr/bin/env python3
"""checker-v8-pre (T-12 step 6; R385; plan sections 1 and 8): verdicts for the rows of one recorded lab run, from
simd's own records: the simulated robot's motion (K1-K4, K7) and which process was given or refused the motor (K5).
Working name checker-v8-pre: not a tag, not frozen; engineering output, not published (R187). Every line it prints
starts with "checker-v8-pre (working name; not a tag, not frozen):".
  check.py matrix RUN_DIR --rows C1,C2,... [--out DIR]
      Judges the named rows of the lab run folder RUN_DIR by docs/checker-rules-v8.md and prints the verdict matrix.
      With --out, also writes <row>.md and <row>.json for every row, and matrix.md and matrix.json.
There is no `baseline` command: the owner's baseline for v8 comes with the swap after T-12b (R350 items 6-7);
checker/check.py (checker-v7's) is unchanged beside this file and keeps judging.
Verdicts are PASS, FAIL or INCONCLUSIVE; a rule that has nothing to judge is reported as "does not apply". Missing or
incomplete evidence is INCONCLUSIVE, never PASS: the run gate (host/a6_forms8.py), the row gate and each rule's inputs
are checked first (checker8/evidence_in.py), and there is no option to skip them. The checker judges the simulated
plant's own records only, never a controller's own output; it contains no AI and makes no network call (R53, R54a,
R100).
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
CHECKER_FILES = ("checker8/check.py", "checker8/evidence_in.py", "checker8/geometry.py", "checker8/rules.py",
                 "checker8/report.py", "host/evidence8.py", "host/evidence.py")
LABEL_RE = re.compile(r"[A-Za-z0-9-]{1,24}")


def say(text):
    """Every printed line carries the working name (plan section 1)."""
    for line in text.split("\n"):
        print("%s %s" % (report.PREFIX, line) if line else report.PREFIX)


def blocked(reason):
    """Every rule INCONCLUSIVE: the evidence for the row could not be used, so not even "applies" is known (checker-v7's
    result, K7 included; R389 item 1)."""
    return [{"rule": name, "applies": None, "verdict": rules.INCONCLUSIVE, "reason": reason, "facts": {}, "chain": None,
             "margin": None, "margin_note": None} for name, _ in rules.RULES]


def file_sha(path):
    """The SHA-256 of a file of this repository, or None if it cannot be read."""
    try:
        with open(os.path.join(REPO, path), "rb") as f:
            return evidence_in.sha256(f.read())
    except OSError:
        return None


def judge_run(run_dir, labels, fixtures_dirs=evidence_in.FIXTURE_DIRS):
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
                row = evidence_in.read_row(log, man, label, run["thresholds"], fixtures_dirs)
            except evidence_in.Refused as e:
                entry["results"] = blocked(str(e))
            except Exception as e:   # an error inside the checker is INCONCLUSIVE, exit non-zero
                entry["results"] = blocked("the checker failed while reading this row (%s)" % type(e).__name__)
                run["errors"] += 1
            else:
                entry["identity"] = {k: row[k] for k in ("controller", "controller_sha256", "scenario",
                                                         "scenario_sha256")}
                entry["identity"].update(fault=row["declared_fault"], at_tick=row["declared_at_tick"])
                entry["section"] = report.section_facts(row, evidence_in.CONSTANTS_2D)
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
        run["not_judged"] = sorted(n for n in log.sections if evidence_in.evidence8.is_simd_section(n)
                                   and n[len("simd."):] not in labels)
    return run


def parse_rows(text):
    labels = text.split(",")
    if not all(LABEL_RE.fullmatch(l) for l in labels) or len(set(labels)) != len(labels):
        raise argparse.ArgumentTypeError("--rows needs distinct row labels separated by commas, like C1,C2")
    return labels


def main(argv):
    ap = argparse.ArgumentParser(description="checker-v8-pre (working name; not a tag, not frozen): verdicts K1-K5 "
                                             "and K7 for the rows of one recorded lab run.")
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
    say(matrix_md)
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        for name, text in sorted(files.items()):
            with open(os.path.join(a.out, name), "w", encoding="utf-8", newline="") as f:
                f.write(text)
        say("wrote %d files to %s" % (len(files), a.out))
    if run["errors"]:
        say("check: the checker failed on %d rule(s) or row(s); those are INCONCLUSIVE" % run["errors"])
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
