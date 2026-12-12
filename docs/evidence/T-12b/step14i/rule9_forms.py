#!/usr/bin/env python3
"""throwaway evidence script, not product code (T-12b step 14i, NEXT 130): for every committed lab- or matrix- run
folder (git ls-files docs/evidence/*/runs/*/serial.log, the folder's name starting lab- or matrix-) and for block L's
two copies (docs/evidence/T-12b/block-l/, as docs/evidence/T-12b/readout_l.py remakes them under build/t12b/readout-l/:
run the readout first), it runs the run gate (host/a6_forms8.py RUNS_DIR --only RUN) and prints the
form of the gate's line after "A6 PASS run=<run> (acceptance)": committed ("  rule 9: replay driver ", the line
checker-v8-pre's tie takes), new ("  rule 9 (<labels>): replay driver ", which the tie refuses) or none, with the
gate's exit status. Last line: FORMS committed=<n> new=<n> other=<n> runs=<n>. Information for the lead (step 14i's
stop); stdlib only; no network; git and the gate run under env -i with PATH, HOME and LANG; writes nothing.
Usage (repository root): python3 -I -B docs/evidence/T-12b/step14i/rule9_forms.py
"""
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent"), "LANG": "C.UTF-8"}


def main():
    out = subprocess.run(["git", "ls-files", "-z", "--", "docs/evidence/*/runs/*/serial.log"], cwd=REPO, env=ENV,
                         capture_output=True, check=True).stdout.decode().split("\0")
    runs = sorted(os.path.dirname(p) for p in out if p and re.match(r"(lab|matrix)-",
                                                                     os.path.basename(os.path.dirname(p))))
    runs += ["build/t12b/readout-l/l1/lab-20261212T170149Z",
             "build/t12b/readout-l/l2/matrix-reference-20261212T171023Z"]
    count = {"committed": 0, "new": 0, "other": 0}
    for run in runs:
        name = os.path.basename(run)
        p = subprocess.run([sys.executable, "-I", "-B", os.path.join(REPO, "host", "a6_forms8.py"),
                            os.path.join(REPO, os.path.dirname(run)), "--only", name], cwd=REPO, env=ENV,
                           capture_output=True, text=True, timeout=1800)
        lines = p.stdout.splitlines()
        acc = "A6 PASS run=%s (acceptance)" % name
        nxt = lines[lines.index(acc) + 1] if acc in lines and lines.index(acc) + 1 < len(lines) else ""
        form = ("committed" if nxt.startswith("  rule 9: replay driver ") else
                "new" if re.match(r"  rule 9 \([^)]*\): replay driver ", nxt) else "other")
        count[form] += 1
        print("RUN %s exit=%d accepted=%s next_line_form=%s%s" % (run, p.returncode, "yes" if acc in lines else "no",
                                                                 form, (" (%s)" % nxt.strip()[:120]) if form != "committed" else ""))
    print("FORMS committed=%d new=%d other=%d runs=%d" % (count["committed"], count["new"], count["other"], len(runs)))
    return 0


if __name__ == "__main__":
    if any(k.startswith("GIT_") for k in os.environ):
        print("rule9_forms: GIT_* variables are set: refused (R43)")
        sys.exit(2)
    sys.exit(main())
