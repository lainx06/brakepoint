#!/usr/bin/env python3
"""The verdict baseline gate (T-04a, ruling R55; docs/WORKFLOW.md, "Baseline gate").

tests/baseline/verdicts.json holds the expected verdict for every controller x scenario x rule of one recorded lab
run. Only the owner writes it. This gate compares what the tree's checker gives now with that baseline.

It runs from OUTSIDE the tree it checks: a copy of this file, taken from the commit that holds the baseline, for
example
    D=$(mktemp -d) && git show <baseline commit>:host/baseline_gate.py > "$D/baseline_gate.py"
    python3 -I "$D/baseline_gate.py" --repo .
A copy inside the tree refuses to run, and a copy whose SHA-256 is not the one the baseline records fails.

Exit 1 (R55), until the owner regenerates the baseline:
  - a verdict moved toward PASS: FAIL -> INCONCLUSIVE, FAIL -> PASS, INCONCLUSIVE -> PASS;
  - a baseline row is gone or renamed, or a rule's "applies" changed;
  - a guarded file changed or is gone: a checker file, the thresholds file, the rules document, a scenario fixture, the
    lab's evidence check and its replay driver, this gate, or any file of the recorded run; or the checker folder
    holds a Python file the baseline does not guard; or the baseline does not guard one of the required files;
  - the baseline is missing or malformed, or the checker did not give a result.
Exit 3 (stricter than R55; the owner may accept by regenerating): any other difference, that is a verdict that moved
away from PASS, or a row the baseline does not have.
Exit 0: every row equal and nothing else found.

The gate imports nothing from the tree. It starts the tree's checker as a separate program, after the hashes of the
checker's files were compared with the baseline's. No network, no AI.

Usage: baseline_gate.py --repo TREE [--baseline FILE]     (FILE defaults to TREE/tests/baseline/verdicts.json)
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys

RANK = {"FAIL": 0, "INCONCLUSIVE": 1, "PASS": 2}
GATE_PATH = "host/baseline_gate.py"
REQUIRED = ("checker/check.py", "checker/evidence_in.py", "checker/rules.py", "checker/report.py",
            "checker/thresholds.json", "docs/checker-rules.md", "host/a6_check.py", "host/evidence.py",
            "host/src_stamp.py", "tests/host/sim_replay.c", GATE_PATH)
ROW_KEYS = {"row", "controller", "controller_sha256", "scenario", "fault", "rule", "applies", "verdict"}
TOWARD_PASS, OTHER = 1, 3


def sha_file(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return None


def no_duplicates(pairs):
    keys = [k for k, _ in pairs]
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate key")
    return dict(pairs)


def key_of(row):
    return (row["row"], row["controller"], row["scenario"], row["fault"], row["rule"])


def shown(key):
    return "%s %s x %s (%s) %s" % key


def well_formed(base):
    """Is the baseline (or the checker's output) the object the gate compares? Rows unique, verdict words only."""
    try:
        ok = base["format"] == 1 and isinstance(base["run"]["path"], str) and isinstance(base["run"]["files"], dict) \
            and isinstance(base["guarded"], dict) and isinstance(base["rows"], list) and bool(base["rows"]) \
            and isinstance(base["rows_judged"], list) and all(isinstance(l, str) for l in base["rows_judged"])
        for row in base["rows"]:
            ok = ok and set(row) == ROW_KEYS and (row["verdict"] in RANK or row["verdict"] is None) \
                and (row["verdict"] is None) == (row["applies"] is False)
        return bool(ok) and len({key_of(r) for r in base["rows"]}) == len(base["rows"])
    except (KeyError, TypeError):
        return False


def check(tree, baseline_path, gate_file):
    """[(TOWARD_PASS or OTHER, message), ...]; empty when the tree gives exactly the baseline."""
    found = []
    try:
        with open(baseline_path, "rb") as f:
            base = json.loads(f.read().decode("utf-8"), object_pairs_hook=no_duplicates)
    except (OSError, ValueError):
        found.append((TOWARD_PASS, "the baseline %s is missing or is not strict JSON" % os.path.basename(baseline_path)))
        return found
    if not well_formed(base):
        found.append((TOWARD_PASS, "the baseline is malformed (format, run, guarded, rows_judged or rows)"))
        return found

    # guarded files: what a verdict depends on must be what the owner saw
    guarded = base["guarded"]
    for path in REQUIRED:
        if path not in guarded:
            found.append((TOWARD_PASS, "the baseline does not guard %s" % path))
    for path, want in sorted(guarded.items()):
        got = sha_file(os.path.join(tree, path))
        if got != want:
            found.append((TOWARD_PASS, "guarded file %s changed or is gone (baseline %s, now %s)" % (
                path, str(want)[:12], str(got)[:12])))
    try:
        present = sorted(n for n in os.listdir(os.path.join(tree, "checker")) if n.endswith(".py"))
    except OSError:
        present = []
    for name in present:
        if "checker/" + name not in guarded:
            found.append((TOWARD_PASS, "checker/%s is not guarded by the baseline" % name))
    if sha_file(gate_file) != guarded.get(GATE_PATH):
        found.append((TOWARD_PASS, "the gate being run is not the baseline's gate (run the copy from the baseline's "
                                   "commit)"))

    # the recorded run: every file as the owner saw it, none added
    run_dir = os.path.join(tree, base["run"]["path"])
    for name, want in sorted(base["run"]["files"].items()):
        got = sha_file(os.path.join(run_dir, name))
        if got != want:
            found.append((TOWARD_PASS, "run file %s changed or is gone (baseline %s, now %s)" % (
                name, str(want)[:12], str(got)[:12])))
    try:
        extra = sorted(set(os.listdir(run_dir)) - set(base["run"]["files"]))
    except OSError:
        extra = []
    for name in extra:
        found.append((TOWARD_PASS, "run file %s is not in the baseline" % name))
    if found:
        return found          # the checker is only run once its files are the baseline's

    # the verdicts now
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        p = subprocess.run([sys.executable, "-I", os.path.join(tree, "checker", "check.py"), "baseline", run_dir,
                            "--rows", ",".join(base["rows_judged"])], capture_output=True, text=True, timeout=1800,
                           env=env, cwd=tree)
        now = json.loads(p.stdout, object_pairs_hook=no_duplicates) if p.returncode == 0 else None
    except (OSError, subprocess.SubprocessError, ValueError):
        now = None
    if now is None or not well_formed(now):
        found.append((TOWARD_PASS, "the tree's checker gave no usable result for the baseline's run"))
        return found
    current = {key_of(r): r for r in now["rows"]}
    for row in base["rows"]:
        key = key_of(row)
        if key not in current:
            found.append((TOWARD_PASS, "row %s is gone or renamed" % shown(key)))
            continue
        got = current[key]
        if got["controller_sha256"] != row["controller_sha256"]:
            found.append((TOWARD_PASS, "row %s: the controller's hash changed" % shown(key)))
        if got["applies"] != row["applies"]:
            found.append((TOWARD_PASS, "row %s: applies was %s, now %s" % (shown(key), row["applies"], got["applies"])))
        elif got["verdict"] != row["verdict"]:
            toward = RANK[got["verdict"]] > RANK[row["verdict"]]
            found.append((TOWARD_PASS if toward else OTHER, "row %s: %s -> %s (%s PASS)" % (
                shown(key), row["verdict"], got["verdict"], "toward" if toward else "away from")))
    for key in sorted(set(current) - {key_of(r) for r in base["rows"]}, key=str):
        found.append((OTHER, "row %s is not in the baseline" % shown(key)))
    return found


def main(argv):
    ap = argparse.ArgumentParser(description="The verdict baseline gate (R55). Run a copy from outside the tree.")
    ap.add_argument("--repo", required=True)
    ap.add_argument("--baseline")
    a = ap.parse_args(argv)
    tree = os.path.realpath(a.repo)
    gate_file = os.path.realpath(__file__)
    found = []
    if not os.path.isdir(tree):
        found.append((TOWARD_PASS, "no such tree %s" % a.repo))
    elif os.path.commonpath([tree, gate_file]) == tree:
        found.append((TOWARD_PASS, "REFUSED: this gate file is inside the tree it checks. Copy it out first, from the "
                                   "commit that holds the baseline, and run the copy (see this file's header)"))
    else:
        found += check(tree, a.baseline or os.path.join(tree, "tests", "baseline", "verdicts.json"), gate_file)
    for kind, message in found:
        print("%s %s" % ("GATE FAIL:" if kind == TOWARD_PASS else "GATE DIFF:", message))
    if any(kind == TOWARD_PASS for kind, _ in found):
        print("baseline gate: FAIL (%d finding(s); the owner regenerates the baseline after review)" % len(found))
        return 1
    if found:
        print("baseline gate: DIFFERS (%d difference(s), none toward PASS)" % len(found))
        return 3
    print("baseline gate: PASS (every row equal, every guarded file unchanged)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
