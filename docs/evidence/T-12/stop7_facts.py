"""stop7_facts.py: throwaway (T-12 stop 7, NEXT 110 item 4): the facts stop-7.md states about A4's record run 1, read
from its committed records (docs/evidence/T-12/step7/a4-*.txt) and from the row files both checkers wrote under
build/t12/a4/green/ (not committed: remade by docs/evidence/T-12/step7_a4_record.sh), and the two `blocked`
functions' source lines. Usage (repository root):
    python3 -I -B docs/evidence/T-12/stop7_facts.py
stdlib only; writes nothing."""
import glob
import hashlib
import json
import os
import re

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
STEP7 = os.path.join(REPO, "docs", "evidence", "T-12", "step7")
GREEN = os.path.join(REPO, "build", "t12", "a4", "green")


def lines(path):
    with open(path, encoding="utf-8") as f:
        return f.read().split("\n")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    print("# T-12 stop 7 facts (stop7_facts.py, sha256 %s)" % sha(os.path.realpath(__file__)))
    green = os.path.join(STEP7, "a4-green.txt")
    print("# %s sha256 %s" % (os.path.relpath(green, REPO), sha(green)))
    d7 = [l for l in lines(green) if l.startswith("DIFF_V7 ")]
    form = re.compile(r"^DIFF_V7 \S+ \S+ K[1-5]: v8 applies=yes verdict=INCONCLUSIVE, v7 applies=no "
                      r"verdict=INCONCLUSIVE$")
    k7 = re.compile(r"^DIFF_V7 \S+ \S+ K7: v8 applies=yes verdict=INCONCLUSIVE on a 1D row, expected applies=no "
                    r"verdict=none$")
    print("DIFF_V7 lines %d; rows %d; runs %d; K1-K5 lines of the INCONCLUSIVE applies form %d; K7 lines of the "
          "INCONCLUSIVE form %d; other lines %d" % (
              len(d7), len({tuple(l.split()[1:3]) for l in d7}), len({l.split()[1] for l in d7}),
              sum(1 for l in d7 if form.match(l)), sum(1 for l in d7 if k7.match(l)),
              sum(1 for l in d7 if not form.match(l) and not k7.match(l))))
    blocked = same = judged = equal = 0
    reasons = {}
    for p in sorted(glob.glob(os.path.join(GREEN, "v7", "*", "*.json"))):
        if os.path.basename(p) == "matrix.json":
            continue
        with open(p, encoding="utf-8") as f:
            r7 = {x["rule"]: x for x in json.load(f)["rules"]}
        with open(p.replace(os.sep + "v7" + os.sep, os.sep + "v8" + os.sep), encoding="utf-8") as f:
            r8 = {x["rule"]: x for x in json.load(f)["rules"]}
        if any(x["applies"] is None for x in r7.values()):
            blocked += 1
            same += all((r8[k]["verdict"], r8[k]["reason"], r8[k]["applies"]) ==
                        (r7[k]["verdict"], r7[k]["reason"], True) for k in r7) and \
                (r8["K7"]["verdict"], r8["K7"]["reason"], r8["K7"]["applies"]) == \
                (r7["K1"]["verdict"], r7["K1"]["reason"], True)
            reason = re.sub(r"(lab|matrix)-[0-9A-Za-z-]+Z", "<run>", r7["K1"]["reason"].split(";")[0])
            reasons[reason] = reasons.get(reason, 0) + 1
        else:
            judged += 1
            equal += all((r8[k]["applies"], r8[k]["verdict"]) == (r7[k]["applies"], r7[k]["verdict"]) for k in r7) \
                and (r8["K7"]["applies"], r8["K7"]["verdict"]) == (False, None)
    print("unrecorded rows: checker-v7 gives applies=None on every rule (a refused row) on %d; on all of them "
          "checker-v8-pre gives the same verdict and reason with applies=True, on every rule and on K7: %d" % (
              blocked, same))
    for reason, n in sorted(reasons.items()):
        print("  refused rows %d: %s" % (n, reason))
    print("unrecorded rows judged by both: %d; equal on K1-K5 with K7 not applying: %d" % (judged, equal))
    for name, path in (("checker8/check.py", os.path.join(REPO, "checker8", "check.py")),
                       ("checker/check.py", os.path.join(REPO, "checker", "check.py"))):
        src = lines(path)
        start = next(i for i, l in enumerate(src) if l.startswith("def blocked("))
        end = next(i for i in range(start + 1, len(src)) if src[i] and not src[i].startswith(" "))
        while not src[end - 1]:
            end -= 1
        print("%s:%d-%d (sha256 %s)" % (name, start + 1, end, sha(path)))
        for i in range(start, end):
            print("  %s" % src[i])
    for f in ("a4-red-plan.txt", "a4-info-start.txt"):
        path = os.path.join(STEP7, f)
        got = lines(path)
        diffs = [l for l in got if l.startswith("DIFF ")]
        print("%s (sha256 %s): %s; DIFF lines %d, all K4 FAIL against a recorded PASS: %s; rows %s" % (
            f, sha(path), " ".join(l for l in got if l.startswith(("CELLS", "DIFF=", "exit="))), len(diffs),
            "-" if not diffs else "yes" if all(
                " K4: v8 applies=yes verdict=FAIL, record applies=yes verdict=PASS (" in l for l in diffs) else "no",
            ",".join(sorted({"%s:%s" % tuple(l.split()[1:3]) for l in diffs})) or "-"))


if __name__ == "__main__":
    main()
