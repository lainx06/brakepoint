#!/usr/bin/env python3
"""The checker (T-04a; checker-v2, T-03b): verdicts for the rows of one recorded lab run, from simd's own records:
the simulated robot's motion (K1-K4) and which process was given or refused the motor (K5, R100).

  check.py matrix RUN_DIR --rows C1,C2,... [--out DIR]
      Judges the named rows of the lab run folder RUN_DIR by the rules K1-K5 (docs/checker-rules.md) and prints the
      verdict matrix. With --out, also writes <row>.md and <row>.json for every row, and matrix.md and matrix.json.
  check.py baseline RUN_DIR --rows C1,C2,... [--guard PATH ...]
      Judges the same way and prints a proposed verdict baseline as JSON (ruling R55): every row x rule, and the
      SHA-256 of every file of the run (subfolders included, T-03b R101), of the checker's own files, of the run gate's
      program, of the rules document
      and of the fixtures the rows ran. Each --guard PATH (inside the repository) adds one more file to guard; the
      baseline gate says which ones it requires. It writes nothing: the owner reviews the output and commits
      tests/baseline/verdicts.json. RUN_DIR must be inside the repository. The record's `card` is the card id in
      locks/card (T-03c R132 #4; checker-v2 wrote the constant T-03b): a locks/card that is missing, a link, or not
      one card id like T-03c (the Makefile's form) refuses the command (exit 2), and no record is printed.

Verdicts are PASS, FAIL or INCONCLUSIVE; a rule that has nothing to judge is reported as "does not apply". Missing or
incomplete evidence is INCONCLUSIVE, never PASS: the run gate, the row gate and each rule's inputs are checked first
(checker/evidence_in.py), and there is no option to skip them. The checker judges the simulated plant's own records
only, never a controller's own output; it contains no AI and makes no network call (rulings R53, R54a, R100).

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
# the files the checker itself knows a verdict depends on; the run gate's program and the rows' fixtures are added
GUARDED_FILES = CHECKER_FILES + ("checker/thresholds.json", "docs/checker-rules.md")
LABEL_RE = re.compile(r"[A-Za-z0-9-]{1,24}")


def blocked(reason):
    """Every rule INCONCLUSIVE: the evidence for the row could not be used, so not even "applies" is known."""
    return [{"rule": name, "applies": None, "verdict": rules.INCONCLUSIVE, "reason": reason, "facts": {},
             "chain": None} for name, _ in rules.RULES]


def file_sha(path):
    """The SHA-256 of a file of this repository, or None if it cannot be read."""
    try:
        with open(os.path.join(REPO, path), "rb") as f:
            return evidence_in.sha256(f.read())
    except OSError:
        return None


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
                # the declared fault (F2, F3 or F4, T-03b); the row's own "fault" is K3's input, F2/F3 only
                entry["identity"] = {k: row[k] for k in ("controller", "controller_sha256", "scenario",
                                                         "scenario_sha256")}
                entry["identity"].update(fault=row["declared_fault"], at_tick=row["declared_at_tick"])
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


def run_listing(run_dir):
    """Every file below the run folder, subfolders included (T-03b, R101: a run's ktrace/*.kev are files of the run
    too), as paths relative to it with "/", sorted."""
    out = []
    for root, dirs, names in os.walk(run_dir):
        dirs.sort()
        out += [os.path.relpath(os.path.join(root, n), run_dir).replace(os.sep, "/") for n in names]
    return sorted(out)


CARD_RE = re.compile(r"T-[0-9]{2}[a-z]?\n?")   # locks/card's form, as the Makefile checks it (T-02 scope 9)


def read_card():
    """T-03c R132 #4: the baseline record's card, read from locks/card: (card, None), or (None, why it is refused)."""
    path = os.path.join(REPO, "locks", "card")
    if os.path.islink(path) or not os.path.isfile(path):
        return None, "locks/card is missing or is not a regular file"
    with open(path, "rb") as f:
        raw = f.read(64)
    text = raw.decode("ascii", "replace")
    if not CARD_RE.fullmatch(text):
        return None, "locks/card must hold one card id like T-03c, found %r" % text[:20]
    return text.rstrip("\n"), None


def parse_rows(text):
    labels = text.split(",")
    if not all(LABEL_RE.fullmatch(l) for l in labels) or len(set(labels)) != len(labels):
        raise argparse.ArgumentTypeError("--rows needs distinct row labels separated by commas, like C1,C2")
    return labels


def main(argv):
    ap = argparse.ArgumentParser(description="Verdicts K1-K5 for the rows of one recorded lab run.")
    sub = ap.add_subparsers(dest="command", required=True)
    m = sub.add_parser("matrix", help="judge the named rows and print the verdict matrix")
    m.add_argument("run_dir")
    m.add_argument("--rows", required=True, type=parse_rows)
    m.add_argument("--out")
    b = sub.add_parser("baseline", help="judge the named rows and print a proposed verdict baseline (JSON)")
    b.add_argument("run_dir")
    b.add_argument("--rows", required=True, type=parse_rows)
    b.add_argument("--guard", action="append", default=[])
    a = ap.parse_args(argv)
    if not os.path.isdir(a.run_dir):
        ap.error("no such run folder: %s" % a.run_dir)
    if a.command == "baseline":
        inside = os.path.relpath(os.path.realpath(a.run_dir), REPO)
        if inside.split(os.sep)[0] == os.pardir:
            ap.error("the run folder of a baseline must be inside the repository")
        extra = [os.path.relpath(os.path.realpath(os.path.join(REPO, g)), REPO) for g in a.guard]
        if any(os.path.isabs(g) or e.split(os.sep)[0] == os.pardir for g, e in zip(a.guard, extra)):
            ap.error("--guard takes paths inside the repository, relative to its root")
        card, why = read_card()   # T-03c R132 #4: before any row is judged, so a refusal prints no record
        if card is None:
            ap.error("the record's card comes from locks/card (R132 #4): %s" % why)
        run = judge_run(a.run_dir, a.rows)
        gate_program = os.path.relpath(evidence_in.RUN_GATE, REPO)
        guarded = {p.replace(os.sep, "/"): file_sha(p) for p in GUARDED_FILES + (gate_program,) + tuple(extra)}
        for entry in run["rows"]:
            if entry["identity"] is not None:
                path = "target/tests/fixtures/" + entry["identity"]["scenario"]
                guarded[path] = file_sha(path)
        run_files = {n: file_sha(os.path.join(inside, n)) for n in run_listing(a.run_dir)}
        sys.stdout.write(report.dump(report.baseline(run, inside.replace(os.sep, "/"), run_files, guarded, card)))
        return 3 if run["errors"] else 0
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
