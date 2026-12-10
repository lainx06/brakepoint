#!/usr/bin/env python3
"""checker-v8-pre (T-12 step 6; R385; plan sections 1 and 8; T-12b plan step 9): verdicts for the rows of one recorded
lab run, from simd's own records: the simulated robot's motion (K1-K4, K7, K8), which process was given or refused the
motor (K5) and which messages a device refused (K6).
Working name checker-v8-pre: not a tag, not frozen; engineering output, not published (R187). Every line it prints
starts with "checker-v8-pre (working name; not a tag, not frozen):".
  check.py matrix RUN_DIR --rows C1,C2,... [--out DIR]
      Judges the named rows of the lab run folder RUN_DIR by docs/checker-rules-v8.md and prints the verdict matrix.
      With --out, also writes <row>.md and <row>.json for every row, and matrix.md and matrix.json.
There is no `baseline` command: the owner's baseline for v8 comes with the swap after T-12b (R350 items 6-7);
checker/check.py (checker-v7's) is unchanged beside this file and keeps judging.
Verdicts are PASS, FAIL or INCONCLUSIVE; a rule that has nothing to judge is reported as "does not apply". Missing or
incomplete evidence is INCONCLUSIVE, never PASS. D2.1 (a)'s order, each step only able to withhold what the steps
after it would give: (1) the run gate (host/a6_forms8.py); (2) the row gate (checker8/evidence_in.py) with the
allowance schedule's check (checker8/compliance.py, Q-C1 (a)); (3) the doubts (checker8/doubts.py); (4) the timing
gate (checker8/gates.py); (5, 6) each rule with its inputs (checker8/rules.py); (7) the witness's line beside a K1,
K2, K4 or K7 FAIL (checker8/witness.py), which never changes a verdict; (8) the run-scope sentence (report.py). There
is no option to skip a step. The checker judges the simulated plant's own records only, never a controller's own
output; it contains no AI and makes no network call (R53, R54a, R100).
Exit status: 0 the check ran (whatever the verdicts); 2 bad arguments; 3 the run gate refused a run because a record's
sha256 does not match its claim (Q-V2 (a), R180: every rule INCONCLUSIVE), or the checker itself failed on some row
(those rules are INCONCLUSIVE).
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import compliance  # noqa: E402
import doubts  # noqa: E402
import evidence_in  # noqa: E402
import gates  # noqa: E402
import report  # noqa: E402
import rules  # noqa: E402
import witness  # noqa: E402

REPO = os.path.dirname(HERE)
CHECKER_FILES = ("checker8/check.py", "checker8/compliance.py", "checker8/controllers.json", "checker8/doubts.py",
                 "checker8/evidence_in.py", "checker8/gates.py", "checker8/geometry.py", "checker8/plant.py",
                 "checker8/policies.json", "checker8/report.py", "checker8/rules.py", "checker8/witness.py",
                 "host/evidence8.py", "host/evidence.py")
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


def timing_text(t):
    """D4.8 (a)'s line for the assumption table: the gate's measure, the row's largest lateness and overrun with their
    cycles, the limit, and "within the limit" or "outside the limit" (figures as checker8/gates.py prints them)."""
    if t is None:
        return "the timing gate cannot read this row's cycles"
    late = "none (no cycle judged)" if t["largest_lateness"] is None else "%s ms at cycle %d" % (
        gates.ms(t["largest_lateness"][0]), t["largest_lateness"][1])
    over = "not recorded" if t["largest_overrun"] is None else "%s ms at cycle %d" % (
        gates.ms(t["largest_overrun"][0]), t["largest_overrun"][1])
    return "%s; largest lateness %s; largest overrun %s; limit %s ms; %s" % (
        t["measure"], late, over, gates.ms(t["limit_ns"]), "within the limit" if t["within"] else "outside the limit")


def contract_line(row, controllers):
    """D6.1 (a) (R394 item 5, Q-K6b (a)): the line beside a row of the allowance form whose controller declares
    contract version 4 or is not in the list, or None."""
    if row["sc"].get("allowance") is None:
        return None
    version = controllers.get(row["controller"])
    if version is None:
        return report.CONTRACT_UNKNOWN % row["controller"]
    return report.CONTRACT_V4 % row["controller"] if version == 4 else None


def judge_row(row, values, answers, policies, controllers):
    """D2.1's steps 3-7 on one row the row gate passed: (the results, in RULES' order; extras for the report: the
    doubts, the timing gate's figures and line, the witness's answer, the contract line; the number of checker
    errors). Steps 5 and 6 are each rule; a checker error in a rule is that rule's INCONCLUSIVE, and one in steps 3,
    4 or 7 makes every rule INCONCLUSIVE (never PASS on a checker error)."""
    results, errors = [], 0
    for name, rule in rules.RULES:
        try:
            results.append(rule(row, values))
        except Exception as e:   # never PASS on a checker error
            results.append(rules.inconclusive(name, "the checker failed while judging this rule (%s)" %
                                              type(e).__name__))
            errors += 1
    extras = {"doubts": None, "timing": None, "timing_line": None, "witness": None, "contract": None}
    try:
        try:
            t = gates.timing(row, values)
        except gates.Unreadable:
            t = None
        ds = doubts.doubts(row, answers, policies, t)
        results = doubts.apply(results, ds)                    # step 3: an open doubt withholds a PASS
        results, t = gates.timing_gate(row, results, values)   # step 4: a late cycle in a rule's span
        extras.update(doubts=ds, timing=t, timing_line=timing_text(t), contract=contract_line(row, controllers))
    except Exception as e:
        return blocked("the checker failed in D2.1's steps 3 and 4 (%s)" % type(e).__name__), extras, errors + 1
    try:                                                       # step 7: the witness, beside the final verdicts
        extras["witness"] = witness.attribution(row, values, {r["rule"]: r for r in results})
    except Exception as e:
        extras["witness"] = {"kind": "error", "line": "the witness could not run (%s)" % type(e).__name__,
                             "facts": {}}
        errors += 1
    return results, extras, errors


def gate_row(log, man, label, thresholds, fixtures_dirs=evidence_in.FIXTURE_DIRS):
    """D2.1's step 2: the row gate (evidence_in.read_row) with the allowance schedule's check (compliance.problems,
    Q-C1 (a)); the row, or Refused with the first reason."""
    row = evidence_in.read_row(log, man, label, thresholds, fixtures_dirs)
    why = compliance.problems(row, rules.REP_TICK, rules.REP_VALID)
    if why is not None:
        raise evidence_in.Refused(why)
    return row


def traced(assumed, label):
    """Whether kernel tracing was on for the row, from ktrace.txt's ktrace_rows (Requirement 4.A)."""
    if assumed.get("ktrace_rows") is None:
        return "not recorded"
    return "on (ktrace.txt ktrace_rows)" if label in assumed["ktrace_rows"] else "off (not in ktrace.txt ktrace_rows)"


def judge_run(run_dir, labels, fixtures_dirs=evidence_in.FIXTURE_DIRS):
    """Judge the rows `labels` of the run folder; everything the reports need, as one object."""
    run = {"run": os.path.basename(os.path.normpath(run_dir)), "rows": [], "not_judged": [], "errors": 0,
           "thresholds": None, "gate_ran": False, "run_gate": [], "integrity": [], "env": {}, "hashes": {},
           "assumed": {"vcpus": "not recorded", "icount": "not recorded", "ktrace_rows": None},
           "checker_sha256": {p: file_sha(p) for p in CHECKER_FILES}}
    reason = log = man = policies = controllers = None
    answers = {}
    try:
        run["thresholds"] = evidence_in.load_thresholds()
        policies = evidence_in.load_policies()
        controllers = evidence_in.load_controllers()
    except evidence_in.Refused as e:
        reason = str(e)
    if reason is None:
        run["run_gate"], answers, run["integrity"] = evidence_in.run_gate_checked(run_dir)
        run["gate_ran"] = True
        if run["run_gate"]:
            detail = next((l for l in run["run_gate"][1:] if l.startswith("a6: - ")), "")
            reason = run["run_gate"][0] + ("; " + detail if detail else "")
    if reason is None:
        try:
            log, man, run["env"], run["hashes"] = evidence_in.read_run(run_dir)
            run["assumed"] = evidence_in.run_assumptions(run_dir)
        except evidence_in.Refused as e:
            reason = str(e)
    for label in labels:
        entry = {"row": label, "identity": None, "section": None, "results": None, "doubts": None, "timing": None,
                 "timing_line": None, "witness": None, "contract": None, "traced": traced(run["assumed"], label)}
        if reason is not None:
            entry["results"] = blocked(reason)
        else:
            try:
                row = gate_row(log, man, label, run["thresholds"], fixtures_dirs)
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
                entry["results"], extras, errors = judge_row(row, run["thresholds"]["values"], answers, policies,
                                                             controllers)
                entry.update(extras)
                run["errors"] += errors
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
    ap = argparse.ArgumentParser(description="checker-v8-pre (working name; not a tag, not frozen): verdicts K1-K8 "
                                             "for the rows of one recorded lab run.")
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
    code = 0
    if run["integrity"]:
        say("check: the run gate refused run %s because a record's sha256 does not match its claim (%s); every rule "
            "is INCONCLUSIVE" % (run["run"], run["integrity"][0]))
        code = 3
    if run["errors"]:
        say("check: the checker failed on %d rule(s) or row(s); those are INCONCLUSIVE" % run["errors"])
        code = 3
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
