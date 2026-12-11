"""step10b_mutants.py: throwaway (T-12b plan step 10b, R400 item 1, NEXT 120 item 2): each seeded change of
host/a6_forms8.py's perfect-clock comparison (claim(), CLAIM, the committed form's copy A6R and the new forms'
replay_new), one at a time, in a clone (never the working tree), with tests/host/test_t12b_claim.py run there after
each. R400 item 1 names two: one comparing an excluded kind (c-stall-compared) and one dropping a compared kind
(c-fault-dropped). A mutant counts as caught only when the run fails with the failure tag it names (that test ran and
failed; CLAUDE.md, T-04c). Each change is an exact text replacement that must occur once in the file (as in
step10a_mutants.py).
Usage, from docs/evidence/T-12b/step10b_record.sh:
    python3 -I -B docs/evidence/T-12b/step10b_mutants.py <clone> <tmpdir>
Prints one line per mutant and `MUTANTS caught=<n> of <m>`; exit 0 only when every mutant is caught."""

import os
import re
import subprocess
import sys

TEST = "test_t12b_claim.py"
F8 = "host/a6_forms8.py"
CLAIM = "CLAIM = (\"TRACE \", \"CONTACT \", \"FAULT \", \"WRITER \", \"ACCEPT \", \"LOG \")\n"
MUTANTS = (   # (name, file, old text, new text, the failure tag that must appear)
    # R400 item 1's first: an excluded kind compared under the perfect clock
    ("c-stall-compared", F8, CLAIM, CLAIM.replace("\"LOG \")", "\"LOG \", \"STALL \")"), "T12B-C-excluded-STALL"),
    # R400 item 1's second: a compared kind dropped
    ("c-fault-dropped", F8, CLAIM, CLAIM.replace("\"FAULT \", ", ""), "T12B-C-compared-FAULT"),
    # the LOG lines dropped
    ("c-log-dropped", F8, CLAIM, CLAIM.replace(", \"LOG \"", ""), "T12B-C-compared-LOG"),
    # SUMMARY compared (its max_lateness_ns with it)
    ("c-summary-compared", F8, CLAIM, CLAIM.replace("\"LOG \")", "\"LOG \", \"SUMMARY \")"),
     "T12B-C-excluded-max-lateness-ns"),
    # a TRACE line compared whole, wall_ns with it
    ("c-wall-kept", F8,
     "    return [(\" \".join(l.split()[:-1]) if l.startswith(\"TRACE \") else l) for l in lines "
     "if l.startswith(CLAIM)]\n",
     "    return [l for l in lines if l.startswith(CLAIM)]\n", "T12B-C-excluded-wall-ns"),
    # the committed forms keep a6's own perfect comparison (the plant fields)
    ("c-committed-plant", F8, "A6R.plant = claim\n", "", "T12B-C-gate-committed-fault"),
    # the new forms keep a6's plant() as their perfect comparison
    ("c-new-plant", F8, "(r.returncode != 0 or claim(got) != claim(run_lines))",
     "(r.returncode != 0 or A6.plant(got) != A6.plant(run_lines))", "T12B-C-gate-new-fault"),
    # the committed form's line keeps a6's words for the plant fields
    ("c-old-words", F8, "        p += [x.replace(PERFECT_A6, PERFECT_8) for x in A6R.replay_problems(",
     "        p += [x for x in A6R.replay_problems(", "T12B-C-gate-wording"),
)
FAILURE = re.compile(r"^(FAIL|ERROR): (test_\S+) \((\S+)\)")
TAG = re.compile(r"T12B-C-[A-Za-z0-9-]+?(?=[:,\s]|$)")


def main(clone, tmpdir):
    origs = {}
    for f in sorted({m[1] for m in MUTANTS}):
        with open(os.path.join(clone, f), encoding="utf-8") as h:
            origs[f] = h.read()
    bad = [m[0] for m in MUTANTS if origs[m[1]].count(m[2]) != 1]
    if bad:
        print("step10b_mutants: not in one place: %s" % " ".join(bad))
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
