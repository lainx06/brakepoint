"""T-07b NEXT 82 step 2: the data beside the readout (no verdict): M1-M5's lab_test TEST lines (expected
INCONCLUSIVE, R329 Q-L1), the policy decision printed once per boot (R346 Q-D5), and the refusal rows (f8x2, f8v4;
R346 Q-D7) with the runner's lines before each ROW line. Throwaway, not product code; stdlib only. It reads only the
committed excerpts docs/evidence/T-07b/stop3/run/excerpt-t07bn.txt and excerpt-t07bt.txt, refuses one whose first line
does not name its boot's serial sha256 (NEXT 82's) or whose last line is not "# excerpt=OK ...", and prints each line
it uses with its serial line number.
Usage (repository root): python3 -I -B docs/evidence/T-07b/stop3/run/data.py > docs/evidence/T-07b/stop3/run/data.txt
Exit 0 when every section it reads is found once and whole; 1 otherwise."""

import re
import sys

D = "docs/evidence/T-07b/stop3/run/"
SERIAL = {"t07bn": "81c6c0baf7e38933b66e7f8c657a8b9b2d25d4881926e04af23820b6b4a7f5a4",
          "t07bt": "0682894cc08797ea072d14e41adac27b7c7ff8ae2a0b80c07f50105e7709212b"}
bad = []


def read(b):
    lines = open(D + "excerpt-%s.txt" % b, encoding="latin-1").read().split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if not lines or ("sha256=%s " % SERIAL[b]) not in lines[0] or not lines[-1].startswith("# excerpt=OK "):
        print("data.py: REFUSED excerpt-%s.txt (first or last line)" % b)
        sys.exit(1)
    out = []
    for l in lines[1:-1]:
        m = re.match(r"^\s*(\d+) \| (.*)$", l)
        if m:
            out.append((int(m.group(1)), m.group(2)))
    return out


def section(rows, name):
    """The (number, text) lines of the one section `name`, with its BEGIN and END lines; None unless once and whole."""
    b = [i for i, (_, t) in enumerate(rows) if t == "=== CRASHLAB BEGIN %s" % name]
    e = [i for i, (_, t) in enumerate(rows) if re.fullmatch(r"=== CRASHLAB END %s rc=-?\d+" % re.escape(name), t)]
    if len(b) != 1 or len(e) != 1 or e[0] < b[0]:
        bad.append("section %s: %d BEGIN, %d END lines" % (name, len(b), len(e)))
        return None
    return rows[b[0]:e[0] + 1]


def show(b, what, lines):
    for n, t in lines:
        print("%s %s %6d | %s" % (b, what, n, t))


def main():
    for b in ("t07bn", "t07bt"):
        rows = read(b)
        print("# %s: excerpt-%s.txt, serial sha256=%s" % (b, b, SERIAL[b]))
        f8 = section(rows, "f8_rows")
        if f8 is not None:
            pol = [r for r in f8 if r[1].startswith("F8POLICY ")]
            print("%s policy_decision_lines=%d (R346 Q-D5: once per boot)" % (b, len(pol)))
            show(b, "policy", pol + [r for r in f8 if r[1].startswith("POLICY ")])
            if len(pol) != 1:
                bad.append("%s: %d F8POLICY lines" % (b, len(pol)))
            for i, (n, t) in enumerate(f8):
                m = re.match(r"^ROW (\S+) ", t)
                if m and m.group(1) in ("f8x2", "f8v4"):
                    j = i
                    while j > 0 and f8[j - 1][1].startswith(("runner: ", "usage: runner ")):
                        j -= 1
                    print("%s refusal_row %s" % (b, m.group(1)))
                    show(b, "refusal", f8[j:i + 1])
        lt = [r for r in rows if r[1] == "=== CRASHLAB BEGIN lab_test"]
        if b == "t07bn":
            sec = section(rows, "lab_test")
            if sec is not None:
                tests = [r for r in sec if r[1].startswith(("TEST ", "TESTS "))]
                print("%s lab_test end=[%s] test_lines=%d (M1-M5 expected INCONCLUSIVE, R329 Q-L1)" % (
                    b, sec[-1][1], sum(r[1].startswith("TEST ") for r in tests)))
                show(b, "lab_test", tests)
        else:
            print("%s lab_test sections=%d (the traced boot runs no lab_test: f8/run-matrix is no)" % (b, len(lt)))
            if lt:
                bad.append("t07bt: a lab_test section")
    print("data=%s%s" % ("OK" if not bad else "INCOMPLETE ", "; ".join(bad)))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
