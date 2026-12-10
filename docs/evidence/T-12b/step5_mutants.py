"""step5_mutants.py: throwaway (T-12b plan step 5, NEXT 117 item 2; plan section 2.5's mutants): each seeded change of
checker8/gates.py, one at a time, in a clone (never the working tree), with tests/host/test_t12b_timing.py run there
after each. A mutant counts as caught only when the run fails with the failure tag it names (that test ran and failed;
CLAUDE.md, T-04c). Each change is an exact text replacement that must occur once in gates.py (T-12's
step6_mutants.py form). The plan names four; tg-measure1-trace, measure 1 on a committed form's path, is a fifth.
Usage, from docs/evidence/T-12b/step5_record.sh:
    python3 -I -B docs/evidence/T-12b/step5_mutants.py <clone> <tmpdir>
Prints one line per mutant and `MUTANTS caught=<n> of <m>`; exit 0 only when every mutant is caught."""
import os
import re
import subprocess
import sys

TEST = "test_t12b_timing.py"
MUTANTS = (   # (name, old text, new text, the failure tag that must appear)
    # measure 1 (wall_k - wall_(k-1) - one tick) in place of measure 2 on the CYCLE lines
    ("tg-measure1",
     "        return MEASURE_CYCLE, [(k, wall - deadline, done - deadline) for k, deadline, wall, done, _ in got[1:]]",
     "        return MEASURE_CYCLE, [(k, wall - got[k - 1][2] - tick, done - got[k - 1][2] - tick)\n"
     "                               for k, deadline, wall, done, _ in got[1:]]", "T12B-TG-m2"),
    # measure 1 in place of the rebuilt deadline on a committed form
    ("tg-measure1-trace", "        out.append((k, wall - deadline, None))",
     "        out.append((k, wall - trace[k - 1][WALL] - tick, None))", "T12B-TG-d47"),
    # cycle 0, the arm time, judged
    ("tg-tick0", "for k, deadline, wall, done, _ in got[1:]]", "for k, deadline, wall, done, _ in got]",
     "T12B-TG-tick0"),
    # a FAIL's span is the whole run
    ("tg-fail-span-run", '    if verdict == FAIL and rule in ("K1", "K2", "K7"):\n        return f.get(',
     '    if verdict == FAIL and rule in ("K1", "K2", "K7"):\n        return total or f.get(', "T12B-TG-span-fail"),
    # K3's span past N
    ("tg-k3-span", '    if rule == "K3":\n        return f.get("fault_tick")',
     '    if rule == "K3":\n        return total', "T12B-TG-span-k3"),
)
FAILURE = re.compile(r"^(FAIL|ERROR): (test_\S+) \((\S+)\)")
TAG = re.compile(r"T12B-TG-[A-Za-z0-9-]+?(?=[:,\s]|$)")


def main(clone, tmpdir):
    path = os.path.join(clone, "checker8", "gates.py")
    with open(path, encoding="utf-8") as h:
        orig = h.read()
    bad = [m[0] for m in MUTANTS if orig.count(m[1]) != 1]
    if bad:
        print("step5_mutants: not in one place: %s" % " ".join(bad))
        return 1
    caught = 0
    try:
        for name, old, new, tag in MUTANTS:
            with open(path, "w", encoding="utf-8") as h:
                h.write(orig.replace(old, new))
            p = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest",
                                "discover", "-t", "tests/host", "-s", "tests/host", "-p", TEST, "-v"],
                               cwd=clone, capture_output=True, text=True, timeout=1800,
                               env={"PATH": "/usr/bin:/bin", "TMPDIR": tmpdir})
            with open(path, "w", encoding="utf-8") as h:
                h.write(orig)
            failed = sorted({m.group(3).split(".")[1] + "." + m.group(2)
                             for m in map(FAILURE.match, p.stderr.split("\n")) if m})
            tags = sorted(set(TAG.findall(p.stderr)))
            hit = p.returncode != 0 and tag in tags
            caught += hit
            print("MUTANT %s file=gates.py test=%s exit=%d caught=%s named=%s failed=%s tags=%s" % (
                name, TEST, p.returncode, "YES" if hit else "NO", tag, ",".join(failed) or "-",
                ",".join(tags) or "-"))
    finally:
        with open(path, "w", encoding="utf-8") as h:
            h.write(orig)
    print("MUTANTS caught=%d of %d" % (caught, len(MUTANTS)))
    return 0 if caught == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
