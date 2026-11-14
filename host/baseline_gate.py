#!/usr/bin/env python3
"""The verdict baseline gate (T-04a, rulings R55 and R63; docs/WORKFLOW.md, "Baseline gate").

tests/baseline/verdicts.json holds the expected verdict for every controller x scenario x rule of one recorded lab
run. Only the owner writes it, and the owner names the commit that holds it. This gate compares what HEAD's checker
gives now with that commit's baseline.

It runs from OUTSIDE the tree it checks: a copy of this file, taken from the commit that holds the baseline, for
example
    B=<the owner's baseline commit>
    D=$(mktemp -d) && git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"
    python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B"
A copy inside the tree refuses to run, and a copy whose SHA-256 is not the one the baseline records fails.

What it does (R63, Codex findings B-T04a-03 and B-T04a-04):
  1. reads tests/baseline/verdicts.json from the named commit (a commit hash, never the working copy's file) and
     requires the baseline's whole grid: every row it judged times every rule K1-K4, once each, and no other row;
  2. copies HEAD into a snapshot in a temporary folder: HEAD's files by `git archive`, and an object store of the
     snapshot's own (a bare clone of the tree, its HEAD set to the archived commit), because the lab's evidence check
     that the checker starts reads the run commit's core from git objects;
  3. in the snapshot and in the working copy: hashes every guarded file, every file of the recorded run and the
     checker folder's Python files, compares tests/baseline/verdicts.json with the named commit's, and checks that
     HEAD is the archived commit;
  4. runs the snapshot's checker on the snapshot's copy of the run (nothing of the working copy is run);
  5. does all of 3 again once the checker has exited.
Anything found in 1 or 3 stops the gate before the checker starts.

Exit 1 (R55), until the owner regenerates the baseline:
  - a verdict moved toward PASS: FAIL -> INCONCLUSIVE, FAIL -> PASS, INCONCLUSIVE -> PASS;
  - a baseline row is gone or renamed, or a rule's "applies" changed;
  - a guarded file changed or is gone: a checker file, the thresholds file, the rules document, a scenario fixture, the
    lab's evidence check and its replay driver, this gate, or any file of the recorded run; or the checker folder
    holds a Python file the baseline does not guard; or the baseline does not guard one of the required files;
  - the named commit is not a commit or holds no baseline, the baseline is malformed or its grid is not whole, the
    working copy's or HEAD's baseline file is not the named commit's, or the snapshot could not be made;
  - anything of 3 changed while the checker ran, or the checker did not give a result.
Exit 3 (stricter than R55; the owner may accept by regenerating): any other difference, that is a verdict that moved
away from PASS, or a row the baseline does not have.
Exit 0: every row equal and nothing else found.
Exit 2: bad arguments (--repo and --baseline-commit are both required).

The gate imports nothing from the tree, starts the snapshot's checker as a separate program, and runs git as
`git --no-replace-objects` with every GIT_* variable removed and no system or global configuration. No network, no AI.

Usage: baseline_gate.py --repo TREE --baseline-commit COMMIT
"""

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

RANK = {"FAIL": 0, "INCONCLUSIVE": 1, "PASS": 2}
RULES = ("K1", "K2", "K3", "K4")
GATE_PATH = "host/baseline_gate.py"
BASELINE = "tests/baseline/verdicts.json"
REQUIRED = ("checker/check.py", "checker/evidence_in.py", "checker/rules.py", "checker/report.py",
            "checker/thresholds.json", "docs/checker-rules.md", "host/a6_check.py", "host/evidence.py",
            "host/src_stamp.py", "tests/host/sim_replay.c", GATE_PATH)
ROW_KEYS = {"row", "controller", "controller_sha256", "scenario", "fault", "rule", "applies", "verdict"}
COMMIT_RE = re.compile(r"[0-9a-f]{7,40}")
SNAPSHOT, WORKING = "HEAD's snapshot", "the working copy"
TOWARD_PASS, OTHER = 1, 3


class GateError(Exception):
    """A git step of the gate failed; the message says which."""


def git(tree, *args):
    """stdout of `git --no-replace-objects -C tree args...`, without GIT_* variables or system and global config."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    try:
        r = subprocess.run(["git", "--no-replace-objects", "-C", tree] + list(args), capture_output=True, env=env,
                           timeout=600)
    except (OSError, subprocess.SubprocessError) as e:
        raise GateError("git %s could not be run (%s)" % (args[0], type(e).__name__))
    if r.returncode != 0:
        raise GateError("git %s failed: %s" % (args[0], r.stderr.decode("utf-8", "replace").strip()[:200]))
    return r.stdout


def read_bytes(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def sha_file(path):
    data = read_bytes(path)
    return None if data is None else hashlib.sha256(data).hexdigest()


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


def grid(base):
    """Findings unless the baseline has exactly one row for each judged row and each rule K1-K4, and no other row."""
    found = []
    labels = base["rows_judged"]
    if not labels or len(set(labels)) != len(labels):
        found.append((TOWARD_PASS, "the baseline's rows_judged is empty or names a row twice"))
    count = {}
    for row in base["rows"]:
        count[(row["row"], row["rule"])] = count.get((row["row"], row["rule"]), 0) + 1
    for label in labels:
        for rule in RULES:
            if count.get((label, rule), 0) != 1:
                found.append((TOWARD_PASS, "the baseline has %d rows for %s %s (its grid is every judged row x K1-K4, "
                                           "once each)" % (count.get((label, rule), 0), label, rule)))
    for label, rule in sorted(count):
        if label not in labels or rule not in RULES:
            found.append((TOWARD_PASS, "the baseline's row %s %s is outside its grid (rows_judged x K1-K4)" % (
                label, rule)))
    return found


def trusted(base, gate_file):
    """Findings about the named commit's baseline itself: its grid, the files it must guard, and this gate."""
    found = grid(base)
    for path in REQUIRED:
        if path not in base["guarded"]:
            found.append((TOWARD_PASS, "the baseline does not guard %s" % path))
    if sha_file(gate_file) != base["guarded"].get(GATE_PATH):
        found.append((TOWARD_PASS, "the gate being run is not the baseline's gate (run the copy from the baseline's "
                                   "commit)"))
    return found


def files(root, base, where):
    """Findings unless every guarded file and every run file under root are the baseline's, and checker/ holds no
    Python file the baseline does not guard."""
    found = []
    guarded = base["guarded"]
    for path, want in sorted(guarded.items()):
        got = sha_file(os.path.join(root, path))
        if got != want:
            found.append((TOWARD_PASS, "guarded file %s changed or is gone in %s (baseline %s, now %s)" % (
                path, where, str(want)[:12], str(got)[:12])))
    try:
        present = sorted(n for n in os.listdir(os.path.join(root, "checker")) if n.endswith(".py"))
    except OSError:
        present = []
    for name in present:
        if "checker/" + name not in guarded:
            found.append((TOWARD_PASS, "checker/%s in %s is not guarded by the baseline" % (name, where)))
    run_dir = os.path.join(root, base["run"]["path"])
    for name, want in sorted(base["run"]["files"].items()):
        got = sha_file(os.path.join(run_dir, name))
        if got != want:
            found.append((TOWARD_PASS, "run file %s changed or is gone in %s (baseline %s, now %s)" % (
                name, where, str(want)[:12], str(got)[:12])))
    try:
        extra = sorted(set(os.listdir(run_dir)) - set(base["run"]["files"]))
    except OSError:
        extra = []
    for name in extra:
        found.append((TOWARD_PASS, "run file %s in %s is not in the baseline" % (name, where)))
    return found


def state(tree, snap, base, data, head):
    """Findings unless the snapshot and the working copy both hold the baseline's files, the named commit's
    baseline file, and HEAD at the archived commit."""
    found = files(snap, base, SNAPSHOT) + files(tree, base, WORKING)
    for root, where in ((snap, SNAPSHOT), (tree, WORKING)):
        if read_bytes(os.path.join(root, BASELINE)) != data:
            found.append((TOWARD_PASS, "%s in %s is not the baseline commit's" % (BASELINE, where)))
        try:
            now = git(root, "rev-parse", "--verify", "HEAD^{commit}").decode().strip()
        except GateError:
            now = None
        if now != head:
            found.append((TOWARD_PASS, "HEAD of %s is %s, not the archived commit %s" % (where, str(now)[:12],
                                                                                       head[:12])))
    return found


def take_snapshot(tree, head, snap):
    """HEAD's files (git archive) in snap, with snap/.git a bare clone of the tree whose HEAD is the same commit."""
    os.makedirs(snap)
    with tarfile.open(fileobj=io.BytesIO(git(tree, "archive", "--format=tar", head)), mode="r:") as archive:
        archive.extractall(snap, filter="data")
    git(tree, "clone", "-q", "--bare", "--no-local", tree, os.path.join(snap, ".git"))
    git(snap, "update-ref", "--no-deref", "HEAD", head)


def compare(base, now):
    """Findings from the rows: the baseline's against the checker's."""
    found = []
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


def run_checker(snap, base):
    """The snapshot's checker on the snapshot's copy of the run: its result, or None."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        p = subprocess.run([sys.executable, "-I", os.path.join(snap, "checker", "check.py"), "baseline",
                            os.path.join(snap, base["run"]["path"]), "--rows", ",".join(base["rows_judged"])],
                           capture_output=True, text=True, timeout=1800, env=env, cwd=snap)
        now = json.loads(p.stdout, object_pairs_hook=no_duplicates) if p.returncode == 0 else None
    except (OSError, subprocess.SubprocessError, ValueError):
        now = None
    return now if now is not None and well_formed(now) else None


def check(tree, name, gate_file):
    """[(TOWARD_PASS or OTHER, message), ...]; empty when HEAD's checker gives exactly the named commit's baseline."""
    found = []
    if not COMMIT_RE.fullmatch(name):
        found.append((TOWARD_PASS, "--baseline-commit takes a commit hash (7 to 40 hex digits), not %r" % name[:60]))
        return found
    try:
        commit = git(tree, "rev-parse", "--verify", "--quiet", name + "^{commit}").decode().strip()
    except GateError:
        found.append((TOWARD_PASS, "%s is not a commit of the tree" % name))
        return found
    try:
        data = git(tree, "cat-file", "blob", "%s:%s" % (commit, BASELINE))
    except GateError:
        found.append((TOWARD_PASS, "commit %s has no %s" % (commit[:12], BASELINE)))
        return found
    print("baseline gate: the baseline of commit %s" % commit)
    try:
        base = json.loads(data.decode("utf-8"), object_pairs_hook=no_duplicates)
    except ValueError:
        found.append((TOWARD_PASS, "the baseline %s is not strict JSON" % BASELINE))
        return found
    if not well_formed(base):
        found.append((TOWARD_PASS, "the baseline is malformed (format, run, guarded, rows_judged or rows)"))
        return found
    found += trusted(base, gate_file)
    if found:
        return found          # the checker is only run on a whole grid, and by the baseline's gate
    tmp = tempfile.mkdtemp(prefix="baseline-gate-")
    try:
        snap = os.path.join(tmp, "snapshot")
        try:
            head = git(tree, "rev-parse", "--verify", "HEAD^{commit}").decode().strip()
            take_snapshot(tree, head, snap)
        except (GateError, OSError, tarfile.TarError) as e:
            found.append((TOWARD_PASS, "HEAD could not be copied into a snapshot (%s)" % e))
            return found
        print("baseline gate: HEAD %s, run in a snapshot" % head)
        found += state(tree, snap, base, data, head)
        if found:
            return found      # the checker is only run once both copies hold the baseline's files
        now = run_checker(snap, base)
        after = state(tree, snap, base, data, head)
        if after:
            return [(kind, "while the checker ran: " + message) for kind, message in after]
        if now is None:
            found.append((TOWARD_PASS, "the snapshot's checker gave no usable result for the baseline's run"))
            return found
        return compare(base, now)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv):
    # allow_abbrev=False: the removed --baseline FILE must not be taken as a short form of --baseline-commit
    ap = argparse.ArgumentParser(description="The verdict baseline gate (R55, R63). Run a copy from outside the tree.",
                                 allow_abbrev=False)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--baseline-commit", required=True)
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
        found += check(tree, a.baseline_commit, gate_file)
    for kind, message in found:
        print("%s %s" % ("GATE FAIL:" if kind == TOWARD_PASS else "GATE DIFF:", message))
    if any(kind == TOWARD_PASS for kind, _ in found):
        print("baseline gate: FAIL (%d finding(s); the owner regenerates the baseline after review)" % len(found))
        return 1
    if found:
        print("baseline gate: DIFFERS (%d difference(s), none toward PASS)" % len(found))
        return 3
    print("baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
