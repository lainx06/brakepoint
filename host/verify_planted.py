#!/usr/bin/env python3
"""verify.sh's planted rows (T-12b R410 items 2-3, R411 item 1; plan section 6): a committed run is copied into
verify.sh's temporary folder, one change is planted in the copy, and the checker must refuse to judge it.

    verify_planted.py plant edit TOP FILE OFFSET OLD NEW   one byte of FILE: at OFFSET (from 0), OLD to NEW (two
                                                           hex digits each); refused unless the byte there is OLD
    verify_planted.py plant cut TOP FILE ROW FROM SUMMARY  simd.ROW's section in FILE ended early: its TRACE line
                                                           numbered FROM and every line after it through its SUMMARY
                                                           line removed (the section's END line kept), as a capture
                                                           interrupted there
    verify_planted.py judge KIND MATRIX_JSON CHECK_TXT CHECK_EXIT A6_RESULT ROWS ID [ROW]

`plant` changes FILE in place and prints one line saying what it changed. FILE must be below TOP, verify.sh's own
temporary folder (where it copied the run), or the change is refused: a planted change is never made in a committed
run. `judge` reads what the checker made of the planted copy and
prints one line, `planted KIND EXPECTED|UNEXPECTED ...`:
- edit (a one-byte edit, R180, Q-V2 (a)): the run gate refuses the run because a record's sha256 does not match its
  claim: a6 FAIL, the checker's exit 3, its line saying so, and every listed row's every rule K1-K8 INCONCLUSIVE.
- cut (an interrupted capture, R411 item 1): the run gate refuses the run, naming the cut section (it needs exactly
  one SUMMARY line, last) and the hash of that row's TEST line, which is no printed section's: a6 FAIL, the checker's
  exit 0, and every listed row's every rule K1-K8 INCONCLUSIVE. So an interrupted capture is never judged PASS.
Exit 0 when the result is the expected one, 1 when not, 2 for bad arguments or inputs. Every text taken from a file is
printed through verify_compare.name() (T-04g R4)."""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from verify_compare import RULES, name  # noqa: E402

HEX2 = re.compile(r"^[0-9a-f]{2}$")
LABEL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,40}$")
REFUSED_EDIT = "because a record's sha256 does not match its claim"


class Bad(Exception):
    pass


def plant(kind, top, path, a, b, c):
    real, below = os.path.realpath(path), os.path.realpath(top)
    if not os.path.isdir(below) or not real.startswith(below + os.sep):
        raise Bad("%s is not below %s: a planted change is made in verify.sh's own copy only" % (name(path), name(top)))
    with open(real, "rb") as f:
        data = f.read()
    if kind == "edit":
        if not (a.isdigit() and HEX2.match(b) and HEX2.match(c) and b != c):
            raise Bad("edit needs OFFSET OLD NEW (a number and two different hex bytes)")
        at, old, new = int(a), bytes.fromhex(b), bytes.fromhex(c)
        if at >= len(data) or data[at:at + 1] != old:
            raise Bad("byte %d of the file is not %s" % (at, b))
        data = data[:at] + new + data[at + 1:]
        said = "byte %d changed from %s to %s" % (at, b, c)
    elif kind == "cut":
        if not (LABEL.match(a) and b.isdigit() and c == "SUMMARY"):
            raise Bad("cut needs ROW FROM SUMMARY (a row label, a TRACE number, the word SUMMARY)")
        lines = data.split(b"\n")
        sec = ("simd.%s" % a).encode()
        beg = [i for i, l in enumerate(lines) if l.rstrip(b"\r").split(b" ")[:4] == [b"===", b"CRASHLAB", b"BEGIN", sec]]
        end = [i for i, l in enumerate(lines) if l.rstrip(b"\r").split(b" ")[:4] == [b"===", b"CRASHLAB", b"END", sec]]
        if len(beg) != 1 or len(end) != 1 or end[0] <= beg[0]:
            raise Bad("simd.%s is not one section of the file" % a)
        first = [i for i in range(beg[0], end[0]) if lines[i].split(b" ")[:2] == [b"TRACE", b.encode()]]
        summ = [i for i in range(beg[0], end[0]) if lines[i].startswith(b"SUMMARY ")]
        if len(first) != 1 or len(summ) != 1 or summ[0] < first[0]:
            raise Bad("simd.%s does not hold TRACE %s once and one SUMMARY line after it" % (a, b))
        data = b"\n".join(lines[:first[0]] + lines[summ[0] + 1:])
        said = "%d lines removed from simd.%s (its TRACE line %s through its SUMMARY line)" % (
            summ[0] + 1 - first[0], a, b)
    else:
        raise Bad("the kind is neither edit nor cut")
    with open(real, "wb") as f:
        f.write(data)
    return said


def judge(kind, matrix_path, check_path, check_exit, a6, rows, run_id, row=None):
    why = []
    try:
        with open(matrix_path, encoding="utf-8") as f:
            m = json.load(f)
        with open(check_path, encoding="utf-8", errors="replace") as f:
            said = f.read()
        got = {(r["row"], k): (v["applies"], v["verdict"]) for r in m["rows"] for k, v in r["rules"].items()}
        gate = [str(x) for x in m["evidence"]["run_gate"]]
        listed = [r["row"] for r in m["rows"]]
    except (OSError, ValueError, KeyError, TypeError) as e:
        return 1, "planted %s UNEXPECTED [the checker's record cannot be read (%s)]" % (kind, name(str(e)[:80]))
    rows = rows.split(",")
    if listed != rows:
        why.append("the checker's rows are %s, not the listed ones" % ",".join(name(r) for r in listed))
    cells = [(r, k) for r in rows for k in RULES]
    inc = [c for c in cells if got.get(c, (None, None))[1] == "INCONCLUSIVE"]
    other = [c for c in cells if c not in inc]
    why += ["%s %s is %s, not INCONCLUSIVE" % (name(r), k, name(got.get((r, k), (None, "none"))[1]))
            for r, k in other[:4]]
    if len(other) > 4:
        why.append("and %d more cells" % (len(other) - 4))
    if m.get("run") != run_id:
        why.append("the checker's record is for run %s" % name(m.get("run")))
    if a6 != "FAIL":
        why.append("the evidence check (a6) did not fail the planted copy")
    if not gate:
        why.append("the run gate named no problem")
    refused = ("the run gate refused run %s %s" % (run_id, REFUSED_EDIT)) in said
    if kind == "edit":
        if check_exit != "3":
            why.append("the checker's exit is %s, not 3" % name(check_exit))
        if not refused:
            why.append("the checker did not say that a record's sha256 does not match its claim")
        what = "refused as an integrity failure (a record's sha256 does not match its claim)"
    elif kind == "cut":
        if check_exit != "0":
            why.append("the checker's exit is %s, not 0" % name(check_exit))
        if refused:
            why.append("the checker called the cut an integrity failure")
        if not any(("simd.%s: needs exactly one SUMMARY line, last" % row) in g for g in gate):
            why.append("the run gate did not name the cut section simd.%s and its missing SUMMARY line" % name(row))
        hashes = [x for g in gate for x in re.findall(
            r"TEST %s trace_sha256=([0-9a-f]{16})[0-9a-f.]* is not the hash of any printed simd section"
            % re.escape(row or ""), g)]
        if not hashes:
            why.append("the run gate did not name TEST %s's hash as no printed section's" % name(row))
        what = "refused whole: simd.%s has no SUMMARY line and TEST %s's hash %s is no printed section's" % (
            name(row), name(row), hashes[0] if hashes else "?")
    else:
        return 2, "planted: the kind is neither edit nor cut"
    return (1 if why else 0), "planted %s %s  a6 %s  checker exit %s  INCONCLUSIVE %d of %d cells  %s%s" % (
        kind, "UNEXPECTED" if why else "EXPECTED", a6 if a6 in ("PASS", "FAIL") else name(a6), name(check_exit),
        len(inc), len(cells), what, "".join(" [%s]" % w for w in why))


def main(argv):
    try:
        if len(argv) == 7 and argv[0] == "plant":
            print("planted %s: %s" % (argv[1], plant(*argv[1:])))
            return 0
        if argv[:1] == ["judge"] and len(argv) in (8, 9) and argv[1] in ("edit", "cut"):
            if (argv[1] == "cut") != (len(argv) == 9):
                raise Bad("judge cut needs the cut ROW; judge edit takes none")
            rc, line = judge(*argv[1:])
            print(line)
            return rc
        raise Bad("usage: see the text at the top of host/verify_planted.py")
    except Bad as e:
        print("planted: bad arguments: %s" % e)
        return 2
    except OSError as e:
        print("planted: cannot read or write (%s)" % name(str(e)[:120]))
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
