#!/usr/bin/env python3
"""T-04c (R150; plan.md section 2.3): the one replay command of a run report. It re-runs a recorded run's commands on
the host and compares the plant trace's hash.

    replay.py --report REPORT_JSON          the run and rows a committed run report names, and the hashes it states
    replay.py --run RUN_DIR --rows R1,R2    a run folder's rows (no stated hash to compare)

For each row it takes the row's simd section from the run folder's serial.log, the row's scenario fixture from the
run commit's own tree (`git show <git_commit>:target/tests/fixtures/<file>`, whose SHA-256 must be the SCENARIO
line's), and the section's own accept log: its WRITER, ACCEPT, LOG and FAULT F2/F3 lines, each live WRITER witness
removed, exactly as a6's rule 9 reads them. It builds HEAD's tests/host/sim_replay.c against the run commit's core
headers (a6's own replay_driver: git objects only, never the working tree) and replays the section with a perfect
10 ms clock. The plant trace is the section's TRACE lines without their wall time (host/evidence.py plant_text, what
A2 compares). A row is SAME when the replayed plant trace's SHA-256 equals the recorded one, and, with --report,
equals the hash the report states too; otherwise DIFFERENT (a row it cannot replay is DIFFERENT, with the reason).

It prints one line per row and a last line; exit 0 only if every row is SAME, 1 otherwise, 2 for bad arguments. It
writes only into a temporary folder it removes. It refuses (exit 2) while any GIT_* variable is set (R43), as rule 9
does. Wall time decides nothing here: the plant trace is compared without it."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import a6_check  # noqa: E402  (rule 9's driver build and git)
import evidence  # noqa: E402
import src_stamp  # noqa: E402

REPO = a6_check.REPO


def sha(text):
    return hashlib.sha256(text.encode("latin-1")).hexdigest()


def replay_rows(run_dir, rows):
    """{row: {"recorded", "replayed", "accept_log", "same", "why"}} for the rows of the run folder, and the driver
    line. Raises ValueError for a run folder that cannot be read at all."""
    man = evidence.read_text(os.path.join(run_dir, "deploy-manifest.txt")) or ""
    commit = a6_check.run_commit(man)
    if commit is None:
        raise ValueError("%s/deploy-manifest.txt has no git_commit" % run_dir)
    log = evidence.parse(evidence.read_text(os.path.join(run_dir, "serial.log")) or "", test_owner=evidence.LAB_TEST)
    exe, blob = a6_check.replay_driver(commit)
    out = {}
    with tempfile.TemporaryDirectory() as d:
        for row in rows:
            res = {"recorded": None, "replayed": None, "accept_log": None, "same": False, "why": ""}
            out[row] = res
            sec = log.sections.get("simd." + row)
            if sec is None or not sec["lines"]:
                res["why"] = "no simd.%s section" % row
                continue
            lines = sec["lines"]
            res["recorded"] = sha(evidence.plant_text(lines))
            sc = a6_check.tokens_kv(lines[0]) if lines[0].startswith("SCENARIO ") else {}
            try:
                scen = a6_check.git("show", "%s:target/tests/fixtures/%s" % (commit, sc.get("file", ""))).decode(
                    "latin-1")
            except RuntimeError:
                res["why"] = "no fixture %s at %s" % (sc.get("file"), commit[:12])
                continue
            if evidence.sha_text(scen) != sc.get("sha256"):
                res["why"] = "the SCENARIO line's sha256 is not %s's at %s" % (sc.get("file"), commit[:12])
                continue
            alog = "".join(a6_check.strip_witness(l) + "\n" for l in lines if evidence.is_input_line(l))
            res["accept_log"] = sha(alog)
            fs, fl = os.path.join(d, row + ".scn"), os.path.join(d, row + ".log")
            with open(fs, "w", encoding="latin-1") as f:
                f.write(scen)
            with open(fl, "w", encoding="latin-1") as f:
                f.write(alog)
            r = subprocess.run([exe, fs, fl, "-", row], capture_output=True, text=True, timeout=120)
            got = [l for l in r.stdout.splitlines() if l.startswith(a6_check.REPLAYED)]
            res["replayed"] = sha(evidence.plant_text(got))
            res["same"] = r.returncode == 0 and res["replayed"] == res["recorded"]
            if not res["same"]:
                res["why"] = "replay rc=%d" % r.returncode if r.returncode != 0 else "the plant traces differ"
    return out, "driver %s blob %s (HEAD), core %s:target/include" % (a6_check.DRIVER, blob[:12], commit[:12])


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    ap.add_argument("--report")
    ap.add_argument("--run")
    ap.add_argument("--rows")
    a = ap.parse_args(argv)
    if bool(a.report) == bool(a.run) or (a.run and not a.rows) or (a.report and a.rows):
        print("replay: give --report REPORT_JSON, or --run RUN_DIR --rows R1,R2")
        return 2
    names = src_stamp.git_env_names(os.environ)
    if names:
        print("replay: refused, GIT_* variables are set (%s); run it with them removed (R43)" % " ".join(names))
        return 2
    stated = {}
    if a.report:
        try:
            with open(a.report, encoding="utf-8") as f:
                rep = json.load(f)
            run_dir = os.path.join(REPO, rep["run"]["folder"])
            rows = [r["row"] for r in rep["replay"]["rows"]]
            stated = {r["row"]: r["plant_trace_sha256"] for r in rep["replay"]["rows"]}
        except (OSError, ValueError, KeyError, TypeError) as e:
            print("replay: cannot read the report %s (%s)" % (a.report, e))
            return 2
    else:
        run_dir, rows = a.run, [r for r in a.rows.split(",") if r]
    try:
        res, driver = replay_rows(run_dir, rows)
    except (ValueError, RuntimeError, OSError) as e:
        print("replay: %s" % e)
        return 1
    print("replay %s: %s" % (os.path.basename(os.path.normpath(run_dir)), driver))
    same = 0
    for row in rows:
        r = res[row]
        ok = r["same"] and (row not in stated or stated[row] == r["replayed"])
        same += ok
        print("replay %s: recorded plant trace sha256 %s, replayed %s%s: %s%s" % (
            row, r["recorded"], r["replayed"], ", report %s" % stated[row] if row in stated else "",
            "SAME" if ok else "DIFFERENT", "" if ok else " (%s)" % (r["why"] or "the report states another hash")))
    print("replay: %s (%d of %d rows)" % ("SAME" if same == len(rows) else "DIFFERENT", same, len(rows)))
    return 0 if same == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
