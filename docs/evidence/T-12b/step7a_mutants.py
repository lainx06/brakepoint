"""step7a_mutants.py: throwaway (T-12b plan step 7, K5, NEXT 117 item 2; plan section 2.1's mutant): each seeded
change of checker8/rules.py, one at a time, in a clone (never the working tree), with tests/host/test_t12b_k5.py run
there after each. A mutant counts as caught only when the run fails with the failure tag it names (that test ran and
failed; CLAUDE.md, T-04c). Each change is an exact text replacement that must occur once in its file (as in
step6_mutants.py). The plan names one (k5-newform-pass); k5-stub-2d leaves the stub on one new form.
Usage, from docs/evidence/T-12b/step7a_record.sh:
    python3 -I -B docs/evidence/T-12b/step7a_mutants.py <clone> <tmpdir>
Prints one line per mutant and `MUTANTS caught=<n> of <m>`; exit 0 only when every mutant is caught."""

import os
import re
import subprocess
import sys

TEST = "test_t12b_k5.py"
R = "checker8/rules.py"
MUTANTS = (   # (name, file, old text, new text, the failure tag that must appear)
    # plan section 2.1: on a new-form row, a refusal by any result counts as one refused by the security policy
    ("k5-newform-pass", R,
     '    bad = next((d for d in refusals if d["result"] != REFUSED_BY_POLICY), None)',
     '    bad = next((d for d in refusals if d["result"] != REFUSED_BY_POLICY and row["form"] == "committed"), None)',
     "T12B-K5-result"),
    # the stub left on the 2D form: K5 there still `not yet (T-12b: D3.1)`
    ("k5-stub-2d", R, '    out = k5_v7(row, values)\n',
     '    if row["form"] == "2d":\n        return inconclusive("K5", NOT_YET % "D3.1")\n    out = k5_v7(row, values)\n',
     "T12B-K5-pass"),
)
FAILURE = re.compile(r"^(FAIL|ERROR): (test_\S+) \((\S+)\)")
TAG = re.compile(r"T12B-K5-[A-Za-z0-9-]+?(?=[:,\s]|$)")


def main(clone, tmpdir):
    origs = {}
    for f in sorted({m[1] for m in MUTANTS}):
        with open(os.path.join(clone, f), encoding="utf-8") as h:
            origs[f] = h.read()
    bad = [m[0] for m in MUTANTS if origs[m[1]].count(m[2]) != 1]
    if bad:
        print("step7a_mutants: not in one place: %s" % " ".join(bad))
        return 1
    caught = 0
    try:
        for name, f, old, new, tag in MUTANTS:
            path = os.path.join(clone, f)
            with open(path, "w", encoding="utf-8") as h:
                h.write(origs[f].replace(old, new))
            p = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest",
                                "discover", "-t", "tests/host", "-s", "tests/host", "-p", TEST, "-v"],
                               cwd=clone, capture_output=True, text=True, timeout=1800,
                               env={"PATH": "/usr/bin:/bin", "TMPDIR": tmpdir})
            with open(path, "w", encoding="utf-8") as h:
                h.write(origs[f])
            failed = sorted({m.group(3).split(".")[1] + "." + m.group(2)
                             for m in map(FAILURE.match, p.stderr.split("\n")) if m})
            tags = sorted(set(TAG.findall(p.stderr)))
            hit = p.returncode != 0 and tag in tags
            caught += hit
            print("MUTANT %s file=%s test=%s exit=%d caught=%s named=%s failed=%s tags=%s" % (
                name, f, TEST, p.returncode, "YES" if hit else "NO", tag, ",".join(failed) or "-",
                ",".join(tags) or "-"))
    finally:
        for f, text in origs.items():
            with open(os.path.join(clone, f), "w", encoding="utf-8") as h:
                h.write(text)
    print("MUTANTS caught=%d of %d" % (caught, len(MUTANTS)))
    return 0 if caught == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
