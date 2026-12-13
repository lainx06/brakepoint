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
  3. in the snapshot and in the working copy: hashes every guarded file, every file of the recorded run (every file
     below its folder, subfolders included: T-03b, R101) and the checker folder's Python files, compares
     tests/baseline/verdicts.json with the named commit's, and checks that HEAD is the archived commit;
  4. runs the snapshot's checker on the snapshot's copy of the run (nothing of the working copy is run);
  5. does all of 3 again once the checker has exited.
Anything found in 1 or 3 stops the gate before the checker starts.

T-03b (checker-v2, R88, R100): the grid is every judged row x K1-K5. And --previous COMMIT:PATH (repeatable) names a
verdict record that an earlier checker version made and that is committed: a baseline (tests/baseline/verdicts.json)
or a checker matrix.json. It is read from COMMIT's objects, never from the working copy; its run is the baseline's run
path, or for a matrix the one folder docs/evidence/*/runs/<run> whose serial.log and deploy-manifest.txt hash to the
record's; those files must be unchanged before and after the checker runs. The snapshot's checker is run on that run
and the record's rows, and the same comparison as above is made for every cell the record has (a rule the record does
not have, such as K5 against a checker-v1 record, is listed and not compared). The record's guarded files are not
required: they are what the new version changed, and they are listed. This is how a new checker version shows every
verdict it shares with an earlier one unchanged. A record that cannot be read, or whose grid is not whole, stops the
gate before the checker starts.

T-12b (checker-v8, plan section 6, R392 item 4; 2026-12-12): the grid is every judged row x K1-K8, and the baseline
must guard every file of the checker folder that checker-v8 reads: its ten Python files and controllers.json,
policies.json and thresholds.json. Against a record of an earlier version, K6, K7 and K8 are listed and not compared,
as K5 is against a checker-v1 record.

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

Usage: baseline_gate.py --repo TREE --baseline-commit COMMIT [--previous COMMIT:PATH ...]
"""

import argparse
import glob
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
RULES = ("K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8")   # T-03b (R88): K5 added; T-12b (plan section 6): K6, K7, K8
GATE_PATH = "host/baseline_gate.py"
BASELINE = "tests/baseline/verdicts.json"
# T-12b (plan section 6, R392 item 4): every file of checker-v8's folder, its Python files and then its three lists
REQUIRED = ("checker/check.py", "checker/compliance.py", "checker/doubts.py", "checker/evidence_in.py",
            "checker/gates.py", "checker/geometry.py", "checker/plant.py", "checker/report.py", "checker/rules.py",
            "checker/witness.py", "checker/controllers.json", "checker/policies.json", "checker/thresholds.json",
            "docs/checker-rules.md", "host/a6_check.py", "host/evidence.py",
            "host/src_stamp.py", "tests/host/sim_replay.c", GATE_PATH,
            "target/include/lab_judge.h")   # T-03c R128 #1: a6 reads row I1's table from it (R113)
ROW_KEYS = {"row", "controller", "controller_sha256", "scenario", "fault", "rule", "applies", "verdict"}
COMMIT_RE = re.compile(r"[0-9a-f]{7,40}")
RECORD_PATH_RE = re.compile(r"(?:[A-Za-z0-9_-][A-Za-z0-9._-]*/)+matrix\.json")   # no "." or ".." part, no absolute path
RUN_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*(?:\.[A-Za-z0-9_-]+)*")
MATRIX_RUN_FILES = ("serial.log", "deploy-manifest.txt")
MATRIX_EVIDENCE = {"serial.log": "serial_log_sha256", "deploy-manifest.txt": "manifest_sha256"}
SPEC_HELP = "--previous takes COMMIT:PATH (a commit hash, and the repository path of a committed verdict record: " \
            "%s or a .../matrix.json), not %%r" % BASELINE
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


def grid(base, rules=RULES):
    """Findings unless the baseline has exactly one row for each judged row and each of `rules` (K1-K8 for the baseline,
    an earlier record's own rules for --previous), and no other row."""
    found = []
    span = "%s-%s" % (rules[0], rules[-1])
    labels = base["rows_judged"]
    if not labels or len(set(labels)) != len(labels):
        found.append((TOWARD_PASS, "the baseline's rows_judged is empty or names a row twice"))
    count = {}
    for row in base["rows"]:
        count[(row["row"], row["rule"])] = count.get((row["row"], row["rule"]), 0) + 1
    for label in labels:
        for rule in rules:
            if count.get((label, rule), 0) != 1:
                found.append((TOWARD_PASS, "the baseline has %d rows for %s %s (its grid is every judged row x %s, "
                                           "once each)" % (count.get((label, rule), 0), label, rule, span)))
    for label, rule in sorted(count):
        if label not in labels or rule not in rules:
            found.append((TOWARD_PASS, "the baseline's row %s %s is outside its grid (rows_judged x %s)" % (
                label, rule, span)))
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


def run_listing(run_dir):
    """Every file below run_dir, subfolders included (T-03b, R101), relative to it with "/", sorted; [] if there is
    none or it cannot be read."""
    out = []
    for top, dirs, names in os.walk(run_dir):
        out += [os.path.relpath(os.path.join(top, n), run_dir).replace(os.sep, "/") for n in names]
    return sorted(out)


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
    extra = sorted(set(run_listing(run_dir)) - set(base["run"]["files"]))      # a file below a subfolder too (R101)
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


def run_checker(snap, run_path, labels):
    """The snapshot's checker on the snapshot's copy of a run (its path below the tree) and rows: its result, or None."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        p = subprocess.run([sys.executable, "-I", os.path.join(snap, "checker", "check.py"), "baseline",
                            os.path.join(snap, run_path), "--rows", ",".join(labels)],
                           capture_output=True, text=True, timeout=1800, env=env, cwd=snap)
        now = json.loads(p.stdout, object_pairs_hook=no_duplicates) if p.returncode == 0 else None
    except (OSError, subprocess.SubprocessError, ValueError):
        now = None
    return now if now is not None and well_formed(now) else None


# --- --previous: a verdict record of an earlier checker version (T-03b, R100 Q-M3-5) -------------------------------

def rule_order(rule):
    return (RULES.index(rule) if rule in RULES else len(RULES), rule)


def matrix_record(obj):
    """A checker matrix.json read as a record ({rows_judged, rows, run_name, run_hashes, guarded}), or None."""
    try:
        if obj["format"] != 1 or not isinstance(obj["run"], str) or not RUN_NAME_RE.fullmatch(obj["run"]):
            return None
        hashes = {n: obj["evidence"][MATRIX_EVIDENCE[n]] for n in MATRIX_RUN_FILES}
        if not all(isinstance(h, str) and re.fullmatch(r"[0-9a-f]{64}", h) for h in hashes.values()):
            return None
        guarded = obj.get("checker_sha256", {})
        labels, cells = [], []
        for r in obj["rows"]:
            labels.append(r["row"])
            for rule, cell in r["rules"].items():
                cells.append({"row": r["row"], "controller": r["controller"], "controller_sha256": r["controller_sha256"],
                              "scenario": r["scenario"], "fault": r["fault"], "rule": rule, "applies": cell["applies"],
                              "verdict": cell["verdict"]})
    except (KeyError, TypeError, AttributeError):
        return None
    if not isinstance(guarded, dict):
        return None
    return {"rows_judged": labels, "rows": cells, "run_name": obj["run"], "run_hashes": hashes, "guarded": guarded}


def load_record(tree, spec):
    """(the record, findings) of one --previous COMMIT:PATH, read from the commit's objects, never the working copy."""
    commit_name, sep, path = spec.partition(":")
    if not sep or not COMMIT_RE.fullmatch(commit_name) or not (path == BASELINE or RECORD_PATH_RE.fullmatch(path)):
        return None, [(TOWARD_PASS, SPEC_HELP % spec)]
    where = "previous %s: " % spec
    try:
        commit = git(tree, "rev-parse", "--verify", "--quiet", commit_name + "^{commit}").decode().strip()
    except GateError:
        return None, [(TOWARD_PASS, where + "%s is not a commit of the tree" % commit_name)]
    try:
        data = git(tree, "cat-file", "blob", "%s:%s" % (commit, path))
    except GateError:
        return None, [(TOWARD_PASS, where + "commit %s has no such file" % commit[:12])]
    try:
        obj = json.loads(data.decode("utf-8"), object_pairs_hook=no_duplicates)
    except ValueError:
        return None, [(TOWARD_PASS, where + "is not strict JSON")]
    not_record = [(TOWARD_PASS, where + "is not a verdict record (a baseline, or a checker matrix.json)")]
    if path == BASELINE:
        if not well_formed(obj):
            return None, not_record
        rec = {"kind": "baseline", "rows_judged": obj["rows_judged"], "rows": obj["rows"], "guarded": obj["guarded"],
               "run_path": obj["run"]["path"], "run_files": obj["run"]["files"]}
    else:
        rec = matrix_record(obj)
        shell = None if rec is None else {"format": 1, "run": {"path": "", "files": {}}, "guarded": {},
                                          "rows": rec["rows"], "rows_judged": rec["rows_judged"]}
        if rec is None or not well_formed(shell):
            return None, not_record
        rec.update(kind="matrix", run_path=None)
    rules = sorted({r["rule"] for r in rec["rows"]}, key=rule_order)
    if tuple(rules) != RULES[:len(rules)]:
        return None, [(TOWARD_PASS, where + "its rules %s are not K1 to Kn" % " ".join(rules))]
    found = [(kind, where + "its grid is not whole: " + m) for kind, m in grid(rec, tuple(rules))]
    rec.update(spec=spec, rules=tuple(rules), commit=commit)
    return (None if found else rec), found


def committed_folder(tree, commit, rel):
    """T-03c (R122): {path below rel: sha256} of every file of folder rel in commit's own tree (git objects, never the
    working copy), subfolders included; None if the commit has no such folder."""
    try:
        names = [n for n in git(tree, "ls-tree", "-r", "-z", "--name-only", commit, "--", rel + "/").decode(
            "utf-8", "surrogateescape").split("\0") if n]
        if not names:
            return None
        return {n[len(rel) + 1:]: hashlib.sha256(git(tree, "cat-file", "blob", "%s:%s" % (commit, n))).hexdigest()
                for n in names}
    except GateError:
        return None


def record_state(tree, snap, records):
    """Findings unless each record's run is there, unchanged, in the snapshot and in the working copy. A matrix's run
    is the one folder docs/evidence/*/runs/<run>; found in the snapshot, it must be the same folder in the copy."""
    found = []
    for rec in records:
        where = "previous %s: " % rec["spec"]
        for root, place in ((snap, SNAPSHOT), (tree, WORKING)):
            if rec["kind"] == "baseline":
                run_dir = os.path.join(root, rec["run_path"])
                for name, want in sorted(rec["run_files"].items()):
                    got = sha_file(os.path.join(run_dir, name))
                    if got != want:
                        found.append((TOWARD_PASS, where + "run file %s changed or is gone in %s (record %s, now %s)" % (
                            name, place, str(want)[:12], str(got)[:12])))
                extra = sorted(set(run_listing(run_dir)) - set(rec["run_files"]))
                found += [(TOWARD_PASS, where + "run file %s in %s is not in the record" % (n, place)) for n in extra]
                continue
            hits = sorted(h for h in glob.glob(os.path.join(glob.escape(root), "docs", "evidence", "*", "runs",
                                                            rec["run_name"])) if os.path.isdir(h))
            if len(hits) != 1:
                found.append((TOWARD_PASS, where + "no single run folder docs/evidence/*/runs/%s in %s (%d found)" % (
                    rec["run_name"], place, len(hits))))
                continue
            rel = os.path.relpath(hits[0], root).replace(os.sep, "/")
            if root == snap:
                rec["run_path"] = rel
            elif rel != rec["run_path"]:
                found.append((TOWARD_PASS, where + "its run folder in %s is %s, not HEAD's %s" % (
                    place, rel, rec["run_path"])))
                continue
            for name in MATRIX_RUN_FILES:
                want, got = rec["run_hashes"][name], sha_file(os.path.join(hits[0], name))
                if got != want:
                    found.append((TOWARD_PASS, where + "%s/%s does not hash to the record's in %s (record %s, now %s)"
                                  % (rel, name, place, want[:12], str(got)[:12])))
            # T-03c, R122 (Codex C1): the whole run folder, every file, is the folder in the record's own commit
            if "run_folder" not in rec:
                rec["run_folder"] = committed_folder(tree, rec["commit"], rel)
            then = rec["run_folder"]
            if then is None:
                found.append((TOWARD_PASS, where + "the record's commit %s has no run folder %s" % (rec["commit"][:12],
                                                                                                 rel)))
                continue
            now = run_listing(hits[0])
            for name in sorted(set(then) - set(now)):
                found.append((TOWARD_PASS, where + "run file %s/%s of the record's commit %s is gone in %s" % (
                    rel, name, rec["commit"][:12], place)))
            for name in sorted(set(now) - set(then)):
                found.append((TOWARD_PASS, where + "run file %s/%s in %s is not in the record's commit %s" % (
                    rel, name, place, rec["commit"][:12])))
            for name in sorted(set(then) & set(now)):
                got = sha_file(os.path.join(hits[0], name))
                if got != then[name]:
                    found.append((TOWARD_PASS, where + "run file %s/%s changed since the record's commit %s in %s "
                                  "(then %s, now %s)" % (rel, name, rec["commit"][:12], place, then[name][:12],
                                                         str(got)[:12])))
    return found


def compare_record(snap, rec, now):
    """Findings from one record's cells against the checker's, for the rules the record has; the other rules' cells
    and the guarded files that changed since the record are printed, not compared."""
    where = "previous %s: " % rec["spec"]
    if now is None:
        return [(TOWARD_PASS, where + "the snapshot's checker gave no usable result for its run")]
    shared = [r for r in now["rows"] if r["rule"] in rec["rules"]]
    found = [(kind, where + m) for kind, m in compare({"rows": rec["rows"]}, {"rows": shared})]
    current = {key_of(r): r for r in shared}
    equal = sum(1 for r in rec["rows"] if key_of(r) in current and all(
        current[key_of(r)][k] == r[k] for k in ("controller_sha256", "applies", "verdict")))
    if rec["kind"] == "matrix":
        print("baseline gate: %sits run is %s" % (where, rec["run_path"]))
    print("baseline gate: %s%d of %d cells equal" % (where, equal, len(rec["rows"])))
    new = {}
    for r in now["rows"]:
        if r["rule"] not in rec["rules"]:
            new[r["rule"]] = new.get(r["rule"], 0) + 1
    for rule in sorted(new, key=rule_order):
        print("baseline gate: %srule %s is new (%d cells, not compared)" % (where, rule, new[rule]))
    for path, want in sorted(rec["guarded"].items()):
        got = sha_file(os.path.join(snap, path))
        if got != want:
            print("baseline gate: %sguarded file %s changed since that record (%s, now %s)" % (
                where, path, str(want)[:12], str(got)[:12]))
    return found


def check(tree, name, gate_file, previous=()):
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
    records = []
    for spec in previous:     # T-03b: each earlier record must be readable and whole before anything runs
        rec, problems = load_record(tree, spec)
        found += problems
        records += [rec] if rec is not None else []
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
        found += state(tree, snap, base, data, head) + record_state(tree, snap, records)
        if found:
            return found      # the checker is only run once both copies hold the baseline's files
        now = run_checker(snap, base["run"]["path"], base["rows_judged"])
        earlier = [run_checker(snap, rec["run_path"], rec["rows_judged"]) for rec in records]
        after = state(tree, snap, base, data, head) + record_state(tree, snap, records)
        if after:
            return [(kind, "while the checker ran: " + message) for kind, message in after]
        if now is None:
            found.append((TOWARD_PASS, "the snapshot's checker gave no usable result for the baseline's run"))
            return found
        found = compare(base, now)
        for rec, got in zip(records, earlier):
            found += compare_record(snap, rec, got)
        return found
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv):
    # allow_abbrev=False: the removed --baseline FILE must not be taken as a short form of --baseline-commit
    ap = argparse.ArgumentParser(description="The verdict baseline gate (R55, R63). Run a copy from outside the tree.",
                                 allow_abbrev=False)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--baseline-commit", required=True)
    ap.add_argument("--previous", action="append", default=[])     # T-03b: COMMIT:PATH of an earlier verdict record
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
        found += check(tree, a.baseline_commit, gate_file, a.previous)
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
