"""step8_mutants.py: throwaway (T-12b plan step 8, the feasibility witness, NEXT 119 item 2; plan section 3's mutants):
each seeded change of checker8/witness.py or checker8/plant.py, one at a time, in a clone (never the working tree),
with tests/host/test_t12b_witness.py run there after each. A mutant counts as caught only when the run fails with the
failure tag it names (that test ran and failed; CLAUDE.md, T-04c). Each change is an exact text replacement that must
occur once in the file (as in step7c_mutants.py). The plan names three (w-first-report, w-no-delay,
w-true-position); the others seed the parts this step adds beside them: the model check, the fault rows (the declared
fault and F6 by its key), an INCONCLUSIVE rule of the witness's own run, the straight-drive check, the 2D reported
points, the 2D yaw command and the plant copy; the last changes the test's own loader (record run 3: suite run 1 had
failed there), giving witness.py a second load of rules.py, so that T12B-W-modules is seen to fail on the module alone.
Usage, from docs/evidence/T-12b/step8_record.sh:
    python3 -I -B docs/evidence/T-12b/step8_mutants.py <clone> <tmpdir>
Prints one line per mutant and `MUTANTS caught=<n> of <m>`; exit 0 only when every mutant is caught."""

import os
import re
import subprocess
import sys

TEST = "test_t12b_witness.py"
W = "checker8/witness.py"
DECIDE = '                if slack_breaks(row, values, state["points"], x1, y1, r.theta, v1):\n'
MUTANTS = (   # (name, file, old text, new text, the failure tag that must appear)
    # plan section 3: D2.9 (b), it brakes at the first report
    ("w-first-report", W, DECIDE, "                if True:\n", "T12B-W-latest"),
    # plan section 3: its commands act in the same tick (judged on the state it is in, not the next one)
    ("w-no-delay", W, DECIDE,
     '                if slack_breaks(row, values, state["points"], r.x, r.y, r.theta, r.v):\n', "T12B-W-latest"),
    # plan section 3: it reads the person's true position, not the reported one
    ("w-true-position", W, '        return [(row["trace"][m][X] + t[RANGE_REP] * 1000 - 1000, 0, 0)]\n',
     '        return [(row["sc"]["person_x_mm"] * 1000, 0, 0)]\n', "T12B-W-reported"),
    # D2.9 (a)'s fifth bullet: the model check skipped
    ("w-model-check-skipped", W, "    what = disagreement(row)\n", "    what = None\n", "T12B-W-disagrees"),
    # D2.9 (a): a row with F2, F3, F6, F7 or F8 judged by the witness
    ("w-fault-ignored", W, "    if faulted(row):\n", "    if False:\n", "T12B-W-fault"),
    # D2.9 (a): F6 known by the scenario's key only (no FAULT line yet) not seen
    ("w-f6-key-ignored", W, 'sc["f6"] is not None or sc["f7"]', 'sc["f7"]', "T12B-W-fault"),
    # an INCONCLUSIVE rule of the witness's own run taken as met
    ("w-inconclusive-met", W, '        if own[k]["verdict"] == rules.INCONCLUSIVE:\n', "        if False:\n",
     "T12B-W-unsure"),
    # D2.9 (a): a 2D goal off the straight line not checked
    ("w-goal-unchecked", W,
     '    if two and row["sc"]["goal"] is not None and not reaches_goal_straight(row, values):\n',
     "    if False:\n", "T12B-W-h-w-offline"),
    # Q-W1 (a): one beam's point only
    ("w-2d-one-point", W, "    return out or None\n", "    return out[:1] or None\n", "T12B-W-2d"),
    # D2.9 (a): in 2D yaw 0, heading held
    ("w-2d-yaw", W, '("accept", state["seq"], v, 0) if two', '("accept", state["seq"], v, 400) if two', "T12B-W-2d"),
    # R394 item 10: the copy drifts from the host model
    ("plant-copy-drift", "checker8/plant.py", "LEASE_TICKS = 10\n", "LEASE_TICKS = 11\n", "T12B-W-copy"),
    # the test's loader: witness.py given another module as `rules` (a second load of the same file)
    ("test-second-rules", "tests/host/" + TEST, '"rules": M["r8"]})',
     '"rules": load_as("t12b_w_rules8b", os.path.join(CHECKER8, "rules.py"), {"geometry": M["geo"]})})',
     "T12B-W-modules"),
)
FAILURE = re.compile(r"^(FAIL|ERROR): (test_\S+) \((\S+)\)")
TAG = re.compile(r"T12B-W-[A-Za-z0-9-]+?(?=[:,\s]|$)")


def main(clone, tmpdir):
    origs = {}
    for f in sorted({m[1] for m in MUTANTS}):
        with open(os.path.join(clone, f), encoding="utf-8") as h:
            origs[f] = h.read()
    bad = [m[0] for m in MUTANTS if origs[m[1]].count(m[2]) != 1]
    if bad:
        print("step8_mutants: not in one place: %s" % " ".join(bad))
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
