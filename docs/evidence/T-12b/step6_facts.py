#!/usr/bin/env python3
"""step6_facts.py: throwaway, not product code, not a checker (T-12b plan step 6; plan section 2.6; D5.1, D5.2, D5.4):
the doubts over every committed lab and matrix run folder (docs/evidence/*/runs/lab-* and matrix-* with a serial.log,
the folders T-12's A4 reads), from the working tree's files:

    python3 -I -B docs/evidence/T-12b/step6_facts.py      (from the repository root, GIT_* variables removed)

Per run: the run gate's ancestry line (host/a6_forms8.py's ancestry_line, as `--ancestry` prints it), the run's row
in D5.4's table (docs/spec-v1.md) or `-`, whether the two agree, the image's --secpol mode as the manifest records it
(printed `enforcing` for the enforcing mode), and the staged lab policy (its first 12 hex digits and whether
checker8/policies.json lists it). Per row the row gate accepts: the open doubts of checker8/doubts.py with
checker8/gates.py's timing figures, and the rules whose PASS D5.2 withholds or whose FAIL lists a doubt. The rows the
row gate refuses are counted, not judged. Last lines: per doubt the runs and rows it is open in; the cells; the rows
outside D5.4's runs with a row doubt open; `FACTS runs=<n> rows=<n> ancestry_equal=<n>`. Facts only: no verdict of the
step. Exit 0, or 1 when an input is missing or GIT_* variables are set."""

import glob
import importlib.util
import os
import re
import sys

REPO = os.getcwd()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def d54():
    with open(os.path.join(REPO, "docs", "spec-v1.md"), encoding="utf-8") as f:
        text = f.read()
    sec = text[text.index("### D5.4 Grandfathered runs"):]
    sec = sec[:sec.index("\n### ", 10)]
    return {m.group(1): (m.group(2), m.group(3)) for m in re.finditer(
        r"(?m)^\| ((?:lab|matrix)-\S+) \| \S+ \| ([0-9a-f]{7}) \| \S+ \| (yes|no) \|$", sec)}


def main():
    if [k for k in os.environ if k.startswith("GIT_")]:
        print("step6_facts: GIT_* variables are set; run it with them removed (R43)")
        return 1
    if not os.path.isfile(os.path.join(REPO, "checker8", "doubts.py")):
        print("step6_facts: run it from the repository root, with checker8/doubts.py")
        return 1
    sys.path.insert(0, os.path.join(REPO, "host"))
    forms = load("s6_forms", "host/a6_forms8.py")
    v8 = load("s6_evidence_in", "checker8/evidence_in.py")
    sys.path.insert(0, os.path.join(REPO, "checker8"))
    rules = load("s6_rules", "checker8/rules.py")
    sys.path.remove(os.path.join(REPO, "checker8"))
    gates = load("s6_gates", "checker8/gates.py")
    doubts = load("s6_doubts", "checker8/doubts.py")
    th, pol, table = v8.load_thresholds(), v8.load_policies(), d54()
    dirs = sorted(os.path.dirname(p) for p in glob.glob(os.path.join(REPO, "docs", "evidence", "*", "runs", "*",
                                                                     "serial.log"))
                  if re.match(r"(lab|matrix)-", os.path.basename(os.path.dirname(p))))
    print("# D5.4's table: %d rows; run folders: %d; checker8/policies.json: %d blobs" % (len(table), len(dirs),
                                                                                           len(pol)))
    runs_open, rows_open = {d: set() for d in doubts.DOUBTS}, {d: 0 for d in doubts.DOUBTS}
    cells = {"pass_withheld": 0, "fail_kept_with_doubt": 0, "fail_turned": 0}
    n_rows = refused = equal = outside = 0
    for d in dirs:
        run = os.path.basename(d)
        with open(os.path.join(d, "deploy-manifest.txt"), "rb") as f:
            man = f.read().decode("latin-1")
        log, _, _, _ = v8.read_run(d)
        line = forms.ancestry_line(run, man)
        ans = v8.ancestry_answer(["  " + line, "A6 PASS (1 run(s) checked, 0 failed)"], run)
        want = ("no", table[run][1]) if run in table else ("yes", "no")
        agree = (ans.get("descends_from_d5aceed"), ans.get("made_before_e61bfbd")) == want and \
            (run not in table or ans.get("commit", "").startswith(table[run][0]))
        equal += agree
        mi = v8.manifest_identity(man)
        secpol = v8.image_secpol(man)
        mode = "enforcing" if secpol == doubts.ENFORCING_MODE else (secpol or "none")
        blob = mi["policy_blob"]
        print("RUN %s %s | d54=%s agree=%s secpol=%s policy=%s%s" % (
            run, line[len("ancestry: run=") + len(run) + 1:], "%s,root=%s" % table[run] if run in table else "-",
            "yes" if agree else "NO", mode, blob[:12] if blob else "none",
            "" if blob is None else " listed=%s" % ("yes" if blob in pol else "no")))
        for n in sorted(x for x in log.sections if v8.evidence8.is_simd_section(x)):
            label = n[len("simd."):]
            try:
                row = v8.read_row(log, man, label, th)
            except v8.Refused:
                refused += 1
                continue
            n_rows += 1
            results = [fn(row, th["values"]) for _, fn in rules.RULES]
            after, t = gates.timing_gate(row, results, th["values"])
            ds = doubts.doubts(row, ans, pol, t)
            final = doubts.apply(after, ds)
            withheld = [a["rule"] for a, b in zip(after, final) if a["verdict"] == "PASS" and b["verdict"] != "PASS"]
            listed = [a["rule"] for a, b in zip(after, final) if a["verdict"] == "FAIL" and b.get("could_be_wrong")]
            cells["pass_withheld"] += len(withheld)
            cells["fail_kept_with_doubt"] += len(listed)
            cells["fail_turned"] += len([1 for a, b in zip(after, final) if a["verdict"] == "FAIL" and
                                         b["verdict"] != "FAIL"])
            opened = [x["doubt"] for x in ds if x["open"]]
            for o in opened:
                runs_open[o].add(run)
                rows_open[o] += 1
            if run not in table and [o for o in opened if o in doubts.APPLIED]:
                outside += 1
            print("  ROW %s open=%s withheld=%s fail_lists=%s" % (label, ",".join(o.replace(" ", "_") for o in opened)
                                                                 or "-", ",".join(withheld) or "-",
                                                                 ",".join(listed) or "-"))
    for k in doubts.DOUBTS:
        print("OPEN %s runs=%d rows=%d" % (k.replace(" ", "_"), len(runs_open[k]), rows_open[k]))
    print("CELLS pass_withheld=%d fail_kept_with_doubt=%d fail_turned=%d" % (
        cells["pass_withheld"], cells["fail_kept_with_doubt"], cells["fail_turned"]))
    print("OUTSIDE_D54 rows_with_a_row_doubt_open=%d" % outside)
    print("FACTS runs=%d rows=%d refused_rows=%d ancestry_equal=%d" % (len(dirs), n_rows, refused, equal))
    return 0


if __name__ == "__main__":
    sys.exit(main())
