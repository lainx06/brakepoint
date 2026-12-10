"""step6_mutants.py: throwaway (T-12b plan step 6, NEXT 117 item 2; plan section 2.6's mutants): each seeded change of
checker8/doubts.py or host/a6_forms8.py, one at a time, in a clone (never the working tree), with
tests/host/test_t12b_doubts.py run there after each. A mutant counts as caught only when the run fails with the failure
tag it names (that test ran and failed; CLAUDE.md, T-04c). Each change is an exact text replacement that must occur once
in its file (step5_mutants.py's form). The plan names three (doubt-fail-withheld, doubt-root-uid, doubt-d5aceed-name);
doubt-d5aceed-name-table is the name shortcut by D5.4's own names, and the other five take out one of the readings
this step makes stricter than the words they come from (each a reading the rules document states).
Usage, from docs/evidence/T-12b/step6_record.sh:
    python3 -I -B docs/evidence/T-12b/step6_mutants.py <clone> <tmpdir>
Prints one line per mutant and `MUTANTS caught=<n> of <m>`; exit 0 only when every mutant is caught."""

import os
import re
import subprocess
import sys

TEST = "test_t12b_doubts.py"
D = "checker8/doubts.py"
F = "host/a6_forms8.py"
MUTANTS = (   # (name, file, old text, new text, the failure tag that must appear)
    # D5.2 (a) broken: an open doubt turns a FAIL INCONCLUSIVE as well
    ("doubt-fail-withheld", D, '        if r["verdict"] == PASS:\n', '        if r["verdict"] in (PASS, FAIL):\n',
     "T12B-DB-apply"),
    # "ran as root" ruled out without the uid
    ("doubt-root-uid", D,
     '    bad = next((c for c in own if (c["uid"], c["gid"], c["type"]) != (LAB_UID, LAB_GID, CTL_TYPE)), None)',
     '    bad = next((c for c in own if (c["gid"], c["type"]) != (LAB_GID, CTL_TYPE)), None)', "T12B-DB-root-uid"),
    # the inherited descriptor answered by the run's name (a6's two name lists) rather than its commit
    ("doubt-d5aceed-name", F, "        answer = [descends(commits[0], c) for c in (D5ACEED, E61BFBD)]",
     '        answer = ["no" if run_name in A6.PRE_R141_I1_RUNS | A6.MATRIX_V4_RUNS else "yes",\n'
     "                  descends(commits[0], E61BFBD)]", "T12B-DB-d54"),
    # the same by the names the spec holds
    ("doubt-d5aceed-name-table", F, "        answer = [descends(commits[0], c) for c in (D5ACEED, E61BFBD)]",
     '        answer = ["no" if run_name in open(os.path.join(A6.REPO, "docs", "spec-v1.md")).read() else "yes",\n'
     "                  descends(commits[0], E61BFBD)]", "T12B-DB-name"),
    # an answer taken for another commit than the manifest's
    ("doubt-answer-commit", D,
     '    if not answers or answers.get("commit") is None or answers.get("commit") != row["manifest"]["git_commit"]:',
     "    if not answers:", "T12B-DB-root-before"),
    # a listed policy taken as in force whatever the image's --secpol mode
    ("doubt-ctl-mode", D, '    if row["secpol"] != ENFORCING_MODE:', '    if row["secpol"] is None:', "T12B-DB-ctl"),
    # the I1 descriptor report not read in a run that holds row I1
    ("doubt-i1-report", D, '    if row["i1_row"]:', "    if False:", "T12B-DB-inherited"),
    # R134 read one way only: a second motor-write CLIENT line at an open's tick passes
    ("doubt-r134-count", D, "        if n_client != n_open:", "        if n_client < n_open:", "T12B-DB-motor"),
    # R397 item 2 not applied: no restarted controller is ever identified
    ("doubt-f8-restart", D, '    if row["sc"].get("f8_at_tick") is None:\n        return None',
     "    if True:\n        return None", "T12B-DB-f8"),
)
FAILURE = re.compile(r"^(FAIL|ERROR): (test_\S+) \((\S+)\)")
TAG = re.compile(r"T12B-DB-[A-Za-z0-9-]+?(?=[:,\s]|$)")


def main(clone, tmpdir):
    origs = {}
    for f in sorted({m[1] for m in MUTANTS}):
        with open(os.path.join(clone, f), encoding="utf-8") as h:
            origs[f] = h.read()
    bad = [m[0] for m in MUTANTS if origs[m[1]].count(m[2]) != 1]
    if bad:
        print("step6_mutants: not in one place: %s" % " ".join(bad))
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
