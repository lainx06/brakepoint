#!/usr/bin/env python3
"""compare_f2.py: throwaway evidence script, not product code, not a checker option (T-12c NEXT 138, the stop's
record for Q-138-1). The card's scope item 3 asks, after the owner's baseline, for `host/matrix_compare.py` on the
fresh matrix run; T-12b's R414 item 4 meant that run to give the tool "its first test against a checker-v8 baseline".
The tool reads K1-K5 only (its RULES, T-04b) and refuses checker-v8's K1-K8 record. This script shows, without
changing the tool or any checker file:
  1. checker-v8 (this checkout's checker/, the tag's) makes f2's matrix.json: `checker/check.py matrix` on the
     committed copy of the run, rows M1-M5, into build/t12c/compare-f2/;
  2. the tool as committed, `host/matrix_compare.py baseline tests/baseline/verdicts.json <that matrix.json>`: its
     output and exit (wanted here: the refusal, exit 1);
  3. option (b) of the stop record: the same tool, unchanged, on a copy of that matrix.json holding only K1-K5 (every
     other field as it is): its output and exit;
  4. what option (a) would compare: the tool's own compare_baseline() and map (M1->C1, M2->C2, M3->C4, M4->C5,
     M5->C8 for `reference`), imported from host/matrix_compare.py with its RULES set to K1-K8 in this process only
     (the file is not changed): every CHECK line, the count, and the cells that differ.
Last line: COMPARE_F2 K1_K5_tool=<exit> K1_K5_projection=<n> checked <d> differ, K1_K8_tool_code=<n> checked <d>
differ. Exit 0 when step 1 gives an accepted matrix and steps 3 and 4 run; 1 otherwise (a difference is printed,
never fixed). stdlib only; no network; writes only under build/t12c/compare-f2/ (removed first).
Usage (repository root):  python3 -I -B docs/evidence/T-12c/compare_f2.py > docs/evidence/T-12c/step4/compare-f2.txt
"""
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
RUN_ID = "matrix-reference-20261213T230949Z"
RUN = os.path.join(REPO, "docs", "evidence", "T-12c", "runs", RUN_ID)
BASE = os.path.join(REPO, "tests", "baseline", "verdicts.json")
TOOL = os.path.join(REPO, "host", "matrix_compare.py")
WORK = os.path.join(REPO, "build", "t12c", "compare-f2")
ROWS = ["M1", "M2", "M3", "M4", "M5"]
K5 = ("K1", "K2", "K3", "K4", "K5")
K8 = ("K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8")


def say(s):
    sys.stdout.write(s + "\n")


def rel(p):
    return os.path.relpath(p, REPO)


def sha_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def env():
    return {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent"), "LANG": "C.UTF-8"}


def run(cmd):
    p = subprocess.run(cmd, cwd=REPO, env=env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       stdin=subprocess.DEVNULL)
    return p.returncode, p.stdout.decode("utf-8", "replace").rstrip("\n").split("\n")


def main(argv):
    if argv:
        say("usage: compare_f2.py")
        return 2
    for p in (os.path.join(RUN, "serial.log"), BASE, TOOL):
        if not os.path.isfile(p) or os.path.getsize(p) == 0:
            say("compare_f2: %s is missing or empty" % rel(p))
            return 2
        say("# input %s sha256 %s" % (rel(p), sha_file(p)))
    p = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD", "checker-v8^{commit}"], env=env(),
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    heads = p.stdout.decode().split()
    say("# HEAD %s; tag checker-v8 on %s" % tuple((heads + ["none", "none"])[:2]))
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)
    ok = True

    # 1. checker-v8's matrix.json of f2
    out = os.path.join(WORK, "f2")
    rc, text = run([sys.executable, "-I", "-B", os.path.join(REPO, "checker", "check.py"), "matrix", RUN,
                    "--rows", ",".join(ROWS), "--out", out])
    mpath = os.path.join(out, "matrix.json")
    say("STEP1 checker/check.py matrix %s --rows %s --out %s: exit %d" % (rel(RUN), ",".join(ROWS), rel(out), rc))
    try:
        with open(mpath, encoding="utf-8") as f:
            m = json.load(f)
    except (OSError, ValueError):
        say("STEP1 no matrix.json")
        return 1
    gate = m.get("evidence", {}).get("run_gate", None)
    say("STEP1 matrix.json sha256 %s rows %s run_gate %s" % (
        sha_file(mpath), ",".join(r.get("row", "?") for r in m.get("rows", [])),
        "accepted" if gate == [] else "refused: %s" % gate))
    if rc != 0 or gate != []:
        ok = False

    # 2. the tool as committed
    rc2, text = run([sys.executable, "-I", "-B", TOOL, "baseline", rel(BASE), rel(mpath)])
    say("STEP2 host/matrix_compare.py baseline %s %s: exit %d" % (rel(BASE), rel(mpath), rc2))
    for l in text:
        say("  | " + l)

    # 3. option (b): the unchanged tool on a K1-K5 copy
    proj = json.loads(json.dumps(m))
    for r in proj.get("rows", []):
        r["rules"] = {k: v for k, v in r.get("rules", {}).items() if k in K5}
    ppath = os.path.join(WORK, "f2-k1-k5", "matrix.json")
    os.makedirs(os.path.dirname(ppath))
    with open(ppath, "w", encoding="utf-8") as f:
        json.dump(proj, f, indent=2, sort_keys=True)
        f.write("\n")
    rc3, text = run([sys.executable, "-I", "-B", TOOL, "baseline", rel(BASE), rel(ppath)])
    n3 = sum(1 for l in text if l.startswith("CHECK "))
    d3 = sum(1 for l in text if l.startswith("CHECK FAIL "))
    say("STEP3 host/matrix_compare.py baseline %s %s (the K1-K5 copy): exit %d" % (rel(BASE), rel(ppath), rc3))
    for l in text:
        say("  | " + l)

    # 4. the tool's own code with K1-K8, in this process only
    spec = importlib.util.spec_from_file_location("matrix_compare_k8", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if tuple(mod.RULES) != K5:
        say("STEP4 the tool's RULES are %s, not K1-K5: this script no longer describes it" % (mod.RULES,))
        return 1
    mod.RULES = K8
    try:
        lines, n4, d4 = mod.compare_baseline(BASE, mpath)
    except mod.Bad as e:
        say("STEP4 refusing: %s" % e)
        return 1
    say("STEP4 host/matrix_compare.py's compare_baseline() with RULES K1-K8 (set in this process; the file unchanged)")
    for l in lines:
        say("  | " + l)
    with open(TOOL, "rb") as f:
        same = hashlib.sha256(f.read()).hexdigest()
    say("STEP4 %d cell(s) compared, %d differ; host/matrix_compare.py sha256 after: %s" % (n4, d4, same))
    for l in lines:
        if l.startswith("CHECK FAIL "):
            say("DIFFERS " + l[len("CHECK FAIL "):])
    shutil.rmtree(WORK, ignore_errors=True)
    say("COMPARE_F2 K1_K5_tool=exit_%d K1_K5_projection=exit_%d,%d_checked,%d_differ K1_K8_tool_code=%d_checked,"
        "%d_differ" % (rc2, rc3, n3, d3, n4, d4))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
