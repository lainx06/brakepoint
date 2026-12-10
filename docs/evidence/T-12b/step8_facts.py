"""step8_facts.py: throwaway (T-12b plan step 8, the feasibility witness, NEXT 119 item 2): the counts and lines the
step's record shows, from tests/host/test_t12b_witness.py's own walks and rows (loaded as a module, its setUpModule
run):
1. the plant model on every committed lab- and matrix- run row checker8's row gate reads (committed_rows()): rows
   read, rows the gate refuses, rows reproduced, and each row not reproduced with its field and tick;
2. the same on every simd section of the committed excerpt files (excerpt_sections()): sections read, the others with
   their reasons, sections reproduced, and each one not reproduced;
3. the calibration list's three W rows beside their expected results, and the test's two other host rows: the row's
   own K1, K2, K4 and K7, the witness's kind, its line and the tick it braked;
4. information: the witness on every committed run row of (1) with a K1, K2, K4 or K7 FAIL: each row's kind and line,
   and the count of each kind.
Usage (repository root; TMPDIR a scratch folder under build/):
    python3 -B -W ignore::ResourceWarning docs/evidence/T-12b/step8_facts.py"""

import collections
import importlib.util
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))


def main():
    spec = importlib.util.spec_from_file_location("t12b_w_facts", os.path.join(REPO, "tests", "host",
                                                                                "test_t12b_witness.py"))
    T = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(T)
    T.setUpModule()
    try:
        w, v8, th = T.M["w"], T.M["v8"], T.M["th"]
        rows, refused = T.committed_rows(v8, th)
        bad = [(f, l, w.disagreement(r)) for f, l, r in rows]
        bad = [b for b in bad if b[2] is not None]
        print("RUNS rows_read=%d refused_by_the_gates=%d reproduced=%d not_reproduced=%d" % (
            len(rows), len(refused), len(rows) - len(bad), len(bad)))
        for f, l, d in bad:
            print("RUNS NOT_REPRODUCED %s %s %s at tick %d; listed: %s" % (
                f, l, d[0], d[1], T.KNOWN.get((f, l), (None, "NOT LISTED"))[1]))
        ex, other = T.excerpt_sections(v8, T.M["e8"], th)
        xbad = [(p, n, w.disagreement(r)) for p, n, r in ex]
        xbad = [b for b in xbad if b[2] is not None]
        print("EXCERPTS files=%d sections_read=%d other=%d reproduced=%d not_reproduced=%d" % (
            len({p for p, _, _ in ex} | {p for p, _, _ in other}), len(ex), len(other), len(ex) - len(xbad),
            len(xbad)))
        for p, n, why in other:
            print("EXCERPTS OTHER %s %s %s" % (p, n, why))
        for p, n, d in xbad:
            print("EXCERPTS NOT_REPRODUCED %s %s %s at tick %d" % (p, n, d[0], d[1]))
        for rid, row in (("lb-m5", T.lb_m5()), ("h-w-nostop", T.cached("w-nostop")),
                         ("h-w-offline", T.cached("w-offline", v=500)), ("(test row) w-attr", T.cached("w-attr")),
                         ("(test row) w-2d", T.cached("w-2d"))):
            v = T.verdicts(row)
            got = T.witness(row)
            want = T.expected(rid) if not rid.startswith("(") else "-"
            print("ROW %s expected=%s witness=%s own=%s brake_tick=%s" % (
                rid, want, got["kind"], ",".join("%s:%s" % (k, r["verdict"]) for k, r in v.items()),
                got["facts"].get("brake_tick")))
            print("ROW %s line: %s" % (rid, got["line"]))
        kinds = collections.Counter()
        for f, l, row in rows:
            got = T.witness(row)
            if got is None:
                continue
            kinds[got["kind"]] += 1
            print("FAILROW %s %s fails=%s kind=%s line=%s" % (f, l, ",".join(got["facts"]["fails"]), got["kind"],
                                                            got["line"]))
        print("FAILROWS " + " ".join("%s=%d" % kv for kv in sorted(kinds.items())))
    finally:
        T.tearDownModule()
    return 0


if __name__ == "__main__":
    sys.exit(main())
