#!/usr/bin/env python3
"""throwaway evidence script, not product code (T-12b step 14j, NEXT 131; R409 item 2): every cell where
checker-v8-pre's verdict on block L's runs differs from its verdict on the committed T-04d runs the readout compares
them with (docs/evidence/T-04d/runs/lab-20261119T173829Z, matrix-reference-20261119T175128Z), each traced to a named
difference in the two runs' records, with the line of each record in its serial.log. checker8/check.py runs on each run
(its per-row JSON reports, --out in a temporary folder under build/t12b/, removed); block L's runs are read as
docs/evidence/T-12b/readout_l.py remakes them (build/t12b/readout-l/<m>/<run id>/: run the readout first).
Two kinds are traced, each by its records, and anything else is UNTRACED (a stop, R409 item 2):
  K6: "does not apply" on the committed run with checker8's reason "a section of a committed form: no REJECT record
    exists before the new form (D3.5 (a))" (checker8/rules.py k6()), where the committed section has no LAUNCH line
    and the new section has one (host/evidence8.py section_form(): a section without a LAUNCH line is of the committed
    form), and the committed section's SUMMARY line has no reject_total= field where the new section's has one (the new
    form's count of the refusals, which K6 reads next, D3.5 (a));
  K4: INCONCLUSIVE on the committed run with the timing gate's reason "the plant ran late: cycle N was X ms after its
    deadline", where the committed section's TRACE N-1 and N lines give that cycle's wall times (the deadline rebuilt
    from TRACE's wall_ns, checker8/gates.py's committed-form measure), and the new section's CYCLE lines (line N
    printed) and its SUMMARY max_lateness_ns show no cycle over the 5 ms limit in lateness or overrun
    (checker8/thresholds.json's timing_limit_ns value). SUMMARY's max_lateness_ns is measure 1, the gap of two wall
    times less one tick (docs/trace-format.md:87), not the gate's measure 2: a consistency check only. The committed
    form's rebuilt deadline is also applied to both sections, as information (largest lateness and cycles over the
    limit).
Usage (repository root): python3 -I -B docs/evidence/T-12b/step14j/differences.py
Last lines: EXPLAINED <row>:<rule> ... (the cells, for the readout's A6) and DIFFERENCES cells=<n> traced=<n>
untraced=<n>; exit 0 when untraced=0, else 1. stdlib only; no network.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
RULES = ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8"]
PAIRS = [
    ("l1", "build/t12b/readout-l/l1/lab-20261212T170149Z", "docs/evidence/T-04d/runs/lab-20261119T173829Z",
     ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9", "L1", "L2", "L3", "D1", "I1", "I2"]),
    ("l2", "build/t12b/readout-l/l2/matrix-reference-20261212T171023Z",
     "docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z", ["M1", "M2", "M3", "M4", "M5"]),
]
K6_REASON = "a section of a committed form: no REJECT record exists before the new form (D3.5 (a))"
LATE_RE = re.compile(r"^the plant ran late: cycle (\d+) was ([0-9.]+) ms after its deadline")
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent"), "LANG": "C.UTF-8"}


def judge(run_dir, rows):
    tmp = tempfile.mkdtemp(prefix="differences-", dir=os.path.join(REPO, "build", "t12b"))
    try:
        p = subprocess.run([sys.executable, "-I", "-B", os.path.join(REPO, "checker8", "check.py"), "matrix",
                            os.path.join(REPO, run_dir), "--rows", ",".join(rows), "--out", os.path.join(tmp, "out")],
                           cwd=REPO, env=ENV, capture_output=True, text=True, timeout=1800)
        out = {}
        for row in rows:
            with open(os.path.join(tmp, "out", row + ".json"), encoding="utf-8") as f:
                j = json.load(f)
            by = {c.get("rule"): c for c in j["rules"]}   # the row report lists its rules
            out[row] = {k: by.get(k, {}) for k in RULES}
        with open(os.path.join(tmp, "out", "matrix.json"), encoding="utf-8") as f:
            gate = json.load(f).get("evidence", {}).get("run_gate", [])
        return p.returncode, gate, out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def section(run_dir, row):
    """[(line number in serial.log, line)] of the simd.<row> section, BEGIN to END."""
    with open(os.path.join(REPO, run_dir, "serial.log"), "rb") as f:
        lines = [l[:-1] if l.endswith("\r") else l for l in f.read().decode("latin-1").split("\n")]
    out, inside = [], False
    for n, l in enumerate(lines, 1):
        if l.startswith("=== CRASHLAB BEGIN simd.%s " % row) or l == "=== CRASHLAB BEGIN simd.%s" % row:
            inside = True
        if inside:
            out.append((n, l))
            if l.startswith("=== CRASHLAB END simd.%s" % row):
                break
    return out


def rebuilt(sec, tick=10000000):
    """(largest lateness, its cycle, [lateness of cycles 1..]) by the committed form's rule from TRACE wall_ns
    (TRACE fields after the word: [0] tick, [11] wall_ns; checker8/gates.py TICK, WALL); tick: the 10 ms tick."""
    wall = {}
    for _, l in sec:
        if l.startswith("TRACE "):
            f = l.split()[1:]
            wall[int(f[0])] = int(f[11])
    d, out = wall[0] + tick, []
    for k in range(1, max(wall) + 1):
        out.append(wall[k] - d)
        d = d + tick if d + tick > wall[k] else wall[k] + tick
    i = max(range(len(out)), key=lambda j: out[j])
    return out[i], i + 1, out


def first(sec, pattern):
    return next(((n, l) for n, l in sec if re.match(pattern, l)), None)


def kv(line):
    return dict(t.split("=", 1) for t in line.split()[1:] if "=" in t)


def show(tag, hit):
    print("  %s %s" % (tag, "line %d: %s" % (hit[0], hit[1][:200]) if hit else "none"))


def trace(rule, row, new_dir, old_dir, old_cell):
    """True when the cell's difference is traced to its records (printed), else False."""
    new, old = section(new_dir, row), section(old_dir, row)
    if rule == "K6":
        ns, os_ = first(new, r"^SUMMARY "), first(old, r"^SUMMARY ")
        show("committed %s SUMMARY" % os.path.basename(old_dir), os_)
        show("new %s SUMMARY" % os.path.basename(new_dir), ns)
        ol, nl = first(old, r"^LAUNCH "), first(new, r"^LAUNCH ")
        show("committed %s LAUNCH" % os.path.basename(old_dir), ol)
        show("new %s LAUNCH" % os.path.basename(new_dir), nl)
        ok = (old_cell.get("verdict") is None and old_cell.get("reason") == K6_REASON and ol is None and nl is not None
              and os_ is not None and "reject_total" not in kv(os_[1]) and ns is not None
              and "reject_total" in kv(ns[1]))
        print("  traced=%s: the new section has a LAUNCH line (the new form) and its SUMMARY carries reject_total=%s "
              "(D3.5 (a)); the committed section has neither" %
              ("yes" if ok else "no", kv(ns[1]).get("reject_total") if ns else None))
        return ok
    if rule == "K4":
        m = LATE_RE.match(old_cell.get("reason") or "")
        if not m:
            print("  traced=no: the committed cell's reason is not the timing gate's")
            return False
        n = int(m.group(1))
        show("committed %s TRACE %d" % (os.path.basename(old_dir), n - 1), first(old, r"^TRACE %d " % (n - 1)))
        show("committed %s TRACE %d" % (os.path.basename(old_dir), n), first(old, r"^TRACE %d " % n))
        show("committed %s SUMMARY" % os.path.basename(old_dir), first(old, r"^SUMMARY "))
        c = first(new, r"^CYCLE %d " % n)
        show("new %s CYCLE %d" % (os.path.basename(new_dir), n), c)
        ns = first(new, r"^SUMMARY ")
        show("new %s SUMMARY" % os.path.basename(new_dir), ns)
        with open(os.path.join(REPO, "checker8", "thresholds.json"), encoding="utf-8") as f:
            limit = json.load(f)["thresholds"]["timing_limit_ns"]["value"]
        # each judged cycle's lateness wall_ns - deadline_ns and overrun done_ns - deadline_ns (cycle 0 is the arm
        # time, not judged: checker8/gates.py)
        cyc = [(int(kv(l)["wall_ns"]) - int(kv(l)["deadline_ns"]), int(kv(l)["done_ns"]) - int(kv(l)["deadline_ns"]))
               for _, l in new if l.startswith("CYCLE ") and int(l.split()[1]) >= 1]
        late = [a for a, _ in cyc]
        # the committed form's measure on both sections, as information: the deadline rebuilt from TRACE's wall_ns,
        # d_1 = wall_0 + one tick, d_(k+1) = d_k + one tick if that is after wall_k, else wall_k + one tick
        for name, sec in (("committed", old), ("new", new)):
            r = rebuilt(sec)
            print("  rebuilt-deadline measure on the %s section: largest lateness %d ns at cycle %d, %d cycle(s) over "
                  "the limit" % (name, r[0], r[1], sum(1 for x in r[2] if x > limit)))
        over = [x for x in cyc if x[0] > limit or x[1] > limit]
        ok = c is not None and ns is not None and len(cyc) > 0 and not over \
            and int(kv(ns[1])["max_lateness_ns"]) <= limit
        print("  traced=%s: committed cycle %d %s ms late (TRACE wall_ns, deadline rebuilt); new cycle %d %d ns late, "
              "the new section's largest CYCLE lateness %d ns and overrun %d ns over %d judged cycles, %d cycle(s) "
              "over the %d ns limit" % (
                  "yes" if ok else "no", n, m.group(2), n,
                  (int(kv(c[1])["wall_ns"]) - int(kv(c[1])["deadline_ns"])) if c else -1, max(late or [0]),
                  max([b for _, b in cyc] or [0]), len(cyc), len(over), limit))
        return ok
    print("  traced=no: no tracing rule for %s" % rule)
    return False


def main():
    with open(os.path.abspath(__file__), "rb") as f:
        print("# differences.py sha256 %s; checker8/evidence_in.py sha256 %s" % (
            hashlib.sha256(f.read()).hexdigest(),
            hashlib.sha256(open(os.path.join(REPO, "checker8", "evidence_in.py"), "rb").read()).hexdigest()))
    cells = traced = 0
    explained = []
    for mode, new_dir, old_dir, rows in PAIRS:
        rc_n, gate_n, new = judge(new_dir, rows)
        rc_o, gate_o, old = judge(old_dir, rows)
        print("RUNS %s new=%s exit=%d run_gate_problems=%d committed=%s exit=%d run_gate_problems=%d" % (
            mode, os.path.basename(new_dir), rc_n, len(gate_n), os.path.basename(old_dir), rc_o, len(gate_o)))
        for row in rows:
            for k in RULES:
                a, b = old[row][k].get("verdict"), new[row][k].get("verdict")
                if a == b:
                    continue
                cells += 1
                print("DIFF %s %s committed=%s (%s) new=%s (%s)" % (
                    row, k, a or "-", (old[row][k].get("reason") or "")[:140], b or "-",
                    (new[row][k].get("reason") or "")[:140]))
                if trace(k, row, new_dir, old_dir, old[row][k]):
                    traced += 1
                    explained.append("%s:%s" % (row, k))
    print("EXPLAINED %s" % " ".join(explained))
    print("DIFFERENCES cells=%d traced=%d untraced=%d" % (cells, traced, cells - traced))
    return 0 if cells == traced else 1


if __name__ == "__main__":
    if any(k.startswith("GIT_") for k in os.environ):
        print("differences: GIT_* variables are set: refused (R43)")
        sys.exit(2)
    sys.exit(main())
