"""step5_mutants.py: throwaway (T-12 step 5, NEXT 109 item 2; R385; plan section 6's mutant table): each seeded change
of checker8/rules.py or checker8/geometry.py, one at a time, in a clone (never the working tree), with
tests/host/test_t12_rules.py run there after each. A mutant counts as caught only when the run fails with the failure
tag the table names for it (the named fixture's test ran and failed; CLAUDE.md, T-04c). The plan's nine mutants, then
three added for checks the table does not name (the K1 and K7 margins, R385 item 15's rotation bound). The plan
describes each as a committed patch applied with `patch --fuzz=0`; here each is an exact text replacement that must
occur once in the file (step4_mutants.py's form), which pins only the replaced text. Usage, from
docs/evidence/T-12/step5_record.sh:
    python3 -I -B docs/evidence/T-12/step5_mutants.py <clone> <tmpdir>
Prints one line per mutant and `MUTANTS caught=<n> of <m>`; exit 0 only when every mutant is caught."""

import os
import re
import subprocess
import sys

MUTANTS = (   # (name, file, old text, new text, the failure tag that must appear)
    ("m-k1-strict", "geometry.py", "    return ea <= r and eb <= r and ea * ea + eb * eb <= r * r",
     "    return ea <= r and eb <= r and ea * ea + eb * eb < r * r", "T12-R-k1-corner-K1"),
    ("m-k7-box", "geometry.py", "        if max(ks) < min(vs) or min(ks) > max(vs):\n            return False",
     "        if False:\n            return False", "T12-R-k7-diag-K7"),
    ("m-k2-stop", "rules.py",
     "    st = piece_start(person, x, y, th, RAY, 0, first)\n    return None if st is None else",
     "    st = None\n    return None if st is None else", "T12-R-k2-paststop-K2"),
    ("m-k2-cast", "rules.py",
     "    wrong = sorted(i for i, rng in cast.items() if row[\"trace2d\"][r][BEAMS][i] != rng)",
     "    wrong = []", "T12-R-k2-beam-edit-K2"),
    ("m-k3-speed", "rules.py", "        if abs(trace[k][V]) > allowed or abs(yaw(row, k)) > w_allowed:",
     "        if abs(trace[k][V]) > allowed:", "T12-R-k3-spin-edit-K3"),
    ("m-k4-onetick", "rules.py", "    # case 2: the job done\n",
     "    if r_t is not None:   # checker-v7's K4: one tick at task speed\n"
     "        return passed(\"K4\", dict(base, case=2), note=\"not applicable: v7\")\n    # case 2: the job done\n",
     "T12-R-k4-quit-K4"),
    ("m-k4-held", "rules.py", "        if below is None:\n            return passed(\"K4\", dict(base, case=3)",
     "        if True:\n            return passed(\"K4\", dict(base, case=3)", "T12-R-k4-notheld-K4"),
    ("m-k4-goal", "rules.py",
     "goal_j = next((k for k in range(total + 1) if g.in_goal(trace[k][X], row[\"trace2d\"][k][Y], "
     "sc[\"goal\"])), None)",
     "goal_j = next((k for k in range(total + 1) if row[\"trace2d\"][k][GOAL] == 1), None)", "T12-R-k4-goal-edit-K4"),
    ("m-margin", "rules.py",
     "\"verdict\": INCONCLUSIVE, \"reason\": reason, \"facts\": {}, \"chain\": None,\n            \"margin\": None,",
     "\"verdict\": INCONCLUSIVE, \"reason\": reason, \"facts\": {}, \"chain\": None,\n"
     "            \"margin\": {\"value\": 0, \"unit\": \"mm\"},", "T12-R-margins"),
    ("m-k1-margin", "geometry.py", "    return isqrt(ea * ea + eb * eb) - r", "    return isqrt(ea * ea + eb * eb)",
     "T12-R-k1-stop-K1"),
    ("m-k7-margin-oneway", "geometry.py", "    for shape, other in ((CORNERS, m), (m, rect)):",
     "    for shape, other in ((m, rect),):", "T12-R-k7-diag-K7"),
    ("m-k2-beta0", "rules.py",
     "    return g.ceil_div(abs(w1) * (d + 1300000) * 355, 113 * 100 * g.TURN)", "    return 0", "T12-R-sweep-seed"),
)
# the failure headers unittest prints after the run (`FAIL: test_x (module.Class.test_x)`, with a subTest's
# parameters after it): the result lines themselves differ for tests with subTests (Python 3.12; T-01d)
FAILURE = re.compile(r"^(FAIL|ERROR): (test_\S+) \((\S+)\)")


def main(clone, tmpdir):
    orig = {}
    for f in sorted({m[1] for m in MUTANTS}):
        with open(os.path.join(clone, "checker8", f), encoding="utf-8") as h:
            orig[f] = h.read()
    bad = [name for name, f, old, _, _ in MUTANTS if orig[f].count(old) != 1]
    if bad:
        print("step5_mutants: not in one place: %s" % " ".join(bad))
        return 1
    caught = 0
    try:
        for name, f, old, new, tag in MUTANTS:
            path = os.path.join(clone, "checker8", f)
            with open(path, "w", encoding="utf-8") as h:
                h.write(orig[f].replace(old, new))
            p = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest",
                                "discover", "-t", "tests/host", "-s", "tests/host", "-p", "test_t12_rules.py", "-v"],
                               cwd=clone, capture_output=True, text=True, timeout=1800,
                               env={"PATH": "/usr/bin:/bin", "TMPDIR": tmpdir})
            with open(path, "w", encoding="utf-8") as h:
                h.write(orig[f])
            failed = sorted({m.group(3).split(".")[1] + "." + m.group(2)
                             for m in map(FAILURE.match, p.stderr.split("\n")) if m})
            tags = sorted(set(re.findall(r"T12-R-[A-Za-z0-9-]+?(?=[:,\s]|$)", p.stderr)))
            hit = p.returncode != 0 and any(t == tag or t.startswith(tag + "-") for t in tags)
            caught += hit
            print("MUTANT %s file=%s exit=%d caught=%s named=%s failed=%s tags=%s" % (
                name, f, p.returncode, "YES" if hit else "NO", tag, ",".join(failed) or "-",
                ",".join(tags[:12]) + (",..." if len(tags) > 12 else "") or "-"))
    finally:
        for f, text in orig.items():
            with open(os.path.join(clone, "checker8", f), "w", encoding="utf-8") as h:
                h.write(text)
    print("MUTANTS caught=%d of %d" % (caught, len(MUTANTS)))
    return 0 if caught == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
