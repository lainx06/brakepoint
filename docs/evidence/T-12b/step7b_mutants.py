"""step7b_mutants.py: throwaway (T-12b plan step 7, K6 with the compliance computation, NEXT 117 item 2; plan sections
2.2 and 2.3's mutants): each seeded change of checker8/rules.py or checker8/compliance.py, one at a time, in a clone
(never the working tree), with tests/host/test_t12b_k6.py run there after each. A mutant counts as caught only when
the run fails with the failure tag it names (that test ran and failed; CLAUDE.md, T-04c). Each change is an exact text
replacement that must occur once in its file (as in step7a_mutants.py). The plan names four (k6-expired-counted,
k6-total-ignored, k6-unknown-blamed, gen-off-by-one); k6-type-ignored, cmp-f5-ignored and cmp-monotone-off seed the
parts this step adds beside them (Q-K6a (a)'s type, the F5 line, the monotone rule).
Usage, from docs/evidence/T-12b/step7b_record.sh:
    python3 -I -B docs/evidence/T-12b/step7b_mutants.py <clone> <tmpdir>
Prints one line per mutant and `MUTANTS caught=<n> of <m>`; exit 0 only when every mutant is caught."""

import os
import re
import subprocess
import sys

TEST = "test_t12b_k6.py"
R = "checker8/rules.py"
C = "checker8/compliance.py"
MUTANTS = (   # (name, file, old text, new text, the failure tag that must appear)
    # plan section 2.2: the motor's EXPIRED counted
    ("k6-expired-counted", R, 'K6_COUNTED = {"motor": ("SIZE", "MAGIC", "VERSION", "VELOCITY", "SEQ", "YAW"),',
     'K6_COUNTED = {"motor": ("SIZE", "MAGIC", "VERSION", "VELOCITY", "SEQ", "YAW", "EXPIRED"),', "T12B-K6-host"),
    # plan section 2.2: case 3's reject_total test removed
    ("k6-total-ignored", R, "    if total > len(rej):", "    if False and total > len(rej):", "T12B-K6-dropped"),
    # plan section 2.2: an unknown pid's counted line gives FAIL
    ("k6-unknown-blamed", R, '    mine = [r for r in rej if whose.get(r["pid"]) == "controller"]',
     '    mine = [r for r in rej if whose.get(r["pid"]) != "lab"]', "T12B-K6-host"),
    # plan section 2.3: the generator's first draw skipped
    ("gen-off-by-one", C, "    return mix(stream * 2 ** 32 + seed + i * GAMMA)",
     "    return mix(stream * 2 ** 32 + seed + (i + 1) * GAMMA)", "T12B-K6-gen"),
    # Q-K6a (a)'s type left out: every other pid with a CLIENT line a lab process's
    ("k6-type-ignored", R, '"lab" if ctl_types and not types[p] & ctl_types else "unknown"',
     '"lab" if True else "unknown"', "T12B-K6-type"),
    # the F5 line not compared with the schedule
    ("cmp-f5-ignored", C, '    lines = [f for f in faults if f[1] == "F5"]', "    return None", "T12B-K6-cmp"),
    # the monotone rule left out: each tick's raw age applied
    ("cmp-monotone-off", C, "        out.append(raw if k == 0 else min(raw, out[-1] + 1))", "        out.append(raw)",
     "T12B-K6-gen"),
)
FAILURE = re.compile(r"^(FAIL|ERROR): (test_\S+) \((\S+)\)")
TAG = re.compile(r"T12B-K6-[A-Za-z0-9-]+?(?=[:,\s]|$)")


def main(clone, tmpdir):
    origs = {}
    for f in sorted({m[1] for m in MUTANTS}):
        with open(os.path.join(clone, f), encoding="utf-8") as h:
            origs[f] = h.read()
    bad = [m[0] for m in MUTANTS if origs[m[1]].count(m[2]) != 1]
    if bad:
        print("step7b_mutants: not in one place: %s" % " ".join(bad))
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
