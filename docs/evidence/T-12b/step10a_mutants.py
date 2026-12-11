"""step10a_mutants.py: throwaway (T-12b plan step 10a, R386 item 2, NEXT 120 item 2; R400 item 2): each seeded change
of host/a6_forms8.py's committed-form SUMMARY recompute (committed_summary_problems()), one at a time, in a clone (never
the working tree), with tests/host/test_t12b_summary.py run there after each. A mutant counts as caught only when the
run fails with the failure tag it names (that test ran and failed; CLAUDE.md, T-04c). Each change is an exact text
replacement that must occur once in the file (as in step9_mutants.py); the recompute's lines that repeat the new
forms' are anchored on text only the new function holds (the T-07 lesson).
Usage, from docs/evidence/T-12b/step10a_record.sh:
    python3 -I -B docs/evidence/T-12b/step10a_mutants.py <clone> <tmpdir>
Prints one line per mutant and `MUTANTS caught=<n> of <m>`; exit 0 only when every mutant is caught."""

import os
import re
import subprocess
import sys

TEST = "test_t12b_summary.py"
F8 = "host/a6_forms8.py"
GUARD = "    if len(summary) != 1 or not A6.format_problems(name, summary) or A6.format_problems(name, lines):\n"
MUTANTS = (   # (name, file, old text, new text, the failure tag that must appear)
    # F-S2-a kept: the committed form's rule 10 is a6's own alone, as in checker-v7's run gate
    ("s-skip-kept", F8,
     "        return A6.stall_summary_problems(name, lines) + committed_summary_problems(name, lines)\n",
     "        return A6.stall_summary_problems(name, lines)\n", "T12B-S-lateness"),
    # the recompute also where a6's own ran (a T-02-form section): reported twice
    ("s-lone-line", F8, GUARD, "    if len(summary) != 1 or A6.format_problems(name, lines):\n", "T12B-S-once"),
    # the section's form not checked whole first: a malformed value is read
    ("s-whole-unchecked", F8, GUARD, "    if len(summary) != 1 or not A6.format_problems(name, summary):\n",
     "T12B-S-form"),
    # the lateness without the 10 ms tick taken off
    ("s-no-tick", F8, "    late = max(g - A6.TICK_NS for g in gaps.values()) if gaps else None\n",
     "    late = max(gaps.values()) if gaps else None\n", "T12B-S-hold"),
    # contact not compared (anchored on the 13-field line only the new function holds)
    ("s-no-contact", F8, "    first = next((int(f[1]) for f in traces if len(f) == 13 and f[11] == \"1\"), None)\n"
     "    if s[\"contact\"] != (",
     "    first = next((int(f[1]) for f in traces if len(f) == 13 and f[11] == \"1\"), None)\n"
     "    if False and s[\"contact\"] != (", "T12B-S-contact"),
    # the CONTACT lines not compared
    ("s-no-contact-lines", F8, "    if contacts != ([] if first is None else [str(first)]):\n", "    if False:\n",
     "T12B-S-contact-lines"),
    # the gate's own copy keeps a6's rule 10: the change is not reached from the command line
    ("s-gate-own-rule10", F8, "    mod.stall_summary_problems = stall_summary_problems\n", "", "T12B-S-gate"),
)
FAILURE = re.compile(r"^(FAIL|ERROR): (test_\S+) \((\S+)\)")
TAG = re.compile(r"T12B-S-[A-Za-z0-9-]+?(?=[:,\s]|$)")


def main(clone, tmpdir):
    origs = {}
    for f in sorted({m[1] for m in MUTANTS}):
        with open(os.path.join(clone, f), encoding="utf-8") as h:
            origs[f] = h.read()
    bad = [m[0] for m in MUTANTS if origs[m[1]].count(m[2]) != 1]
    if bad:
        print("step10a_mutants: not in one place: %s" % " ".join(bad))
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
