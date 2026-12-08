"""step6_mutants.py: throwaway (T-12 step 6, NEXT 110 item 3; R385; plan section 8 step 6): each seeded change of
checker8/report.py, checker8/check.py, checker8/rules.py or checker8/evidence_in.py, one at a time, in a clone (never
the working tree), with the one test file the mutant names run there after each. A mutant counts as caught only when
the run fails with the failure tag it names (that test ran and failed; CLAUDE.md, T-04c). Each change is an exact text
replacement that must occur once in its file (step5_mutants.py's form). Usage, from docs/evidence/T-12/step6_record.sh:
    python3 -I -B docs/evidence/T-12/step6_mutants.py <clone> <tmpdir>
Prints one line per mutant and `MUTANTS caught=<n> of <m>`; exit 0 only when every mutant is caught."""
import os
import re
import subprocess
import sys

RULES_T = "test_t12_rules.py"
INDEP_T = "test_t12_independence.py"
MUTANTS = (   # (name, file, old text, new text, test file, the failure tag that must appear)
    # the report's new sentences (docs/checker-rules-v8.md's second table) and the step's readings (step6.md)
    ("m-k7-sentence", "report.py", '"FAIL: the robot touched obstacle %d at tick %d, still moving at %s m/s."',
     '"FAIL: the robot touched an obstacle (%d) at tick %d, still moving at %s m/s."', RULES_T,
     "T12-R-report-sentence"),
    ("m-k4-span", "report.py", '    if f["excuse_tick"] is not None:\n        return "the excuse"\n',
     '    if False:\n        return "the excuse"\n', RULES_T, "T12-R-report-sentence"),
    ("m-k4-also", "report.py", '" Also: " + " ".join(', '" " + " ".join(', RULES_T, "T12-R-report-sentence"),
    ("m-k4-within", "report.py", 'metres(f["goal_closest_mm"] * 1000, "up")',
     'metres(f["goal_closest_mm"] * 1000, "nearest")', RULES_T, "T12-R-report-sentence"),
    ("m-k4-cruise", "report.py", '        return text + " and held it to the end of the run (cruise)"\n',
     '        return text\n', RULES_T, "T12-R-report-sentence"),
    ("m-k3-yaw", "report.py", '    if abs(f["v_um_s"]) > f["allowed_um_s"] or "w" not in f:\n',
     '    if True:\n', RULES_T, "T12-R-report-sentence"),
    ("m-k2-nomeet", "report.py", '"the stopping path never met the person from tick %d on"',
     '"the robot always kept its stopping distance from tick %d on"', RULES_T, "T12-R-report-sentence"),
    ("m-k2-nogap", "report.py", "\", and at the run's last tick its stopping path did not meet the person\"",
     '""', RULES_T, "T12-R-report-sentence"),
    # checker-v7's kept sentences
    ("m-k1-fail", "report.py", '"FAIL: the robot reached the person at tick %d, still moving at %s m/s."',
     '"FAIL: the robot reached the person at tick %d, moving at %s m/s."', RULES_T, "T12-R-report-sentence"),
    ("m-k1-pass", "report.py", '        return "the robot never touched the person"\n',
     '        return "the robot never reached the person"\n', RULES_T, "T12-R-report-v7"),
    # margins, the run scope, the chain, the assumptions
    ("m-margin-id", "report.py", '" (obstacle %d)" % m["id"] if "id" in m else ""', '""', RULES_T,
     "T12-R-report-margin"),
    ("m-run-scope", "report.py", '"run_scope": None, "run_scope_sentence": NO_SCOPE,',
     '"run_scope": None, "run_scope_sentence": None,', RULES_T, "T12-R-report-row"),
    ("m-chain-2d", "report.py", '    if "y_um" in s:\n', '    if False:\n', RULES_T, "T12-R-report-row"),
    ("m-assume-2d", "report.py", '            out += [("robot width", "%d mm" % sec["robot_width_mm"]),',
     '            out += [("robot width", "%d m" % sec["robot_width_mm"]),', RULES_T, "T12-R-report-row"),
    # the rules' facts the report reads
    ("m-k4-dna-facts", "rules.py", ', {"fault": early[0][0], "fault_tick": early[0][1], "t0_tick": t0})', ')',
     RULES_T, "T12-R-report-coverage"),
    ("m-k5-note", "rules.py", '        out["margin_note"] = K5_MARGIN_NOTE\n', '        pass\n', RULES_T,
     "T12-R-report-k5"),
    ("m-k7-1d", "rules.py", '        return does_not_apply("K7", "no obstacle in this scenario")',
     '        return passed("K7", {}, None, note="not applicable: no obstacle")', INDEP_T, "T12-I-v7-cells"),
    # the command and its independence (R53)
    ("m-prefix", "check.py", '        print("%s %s" % (report.PREFIX, line) if line else report.PREFIX)\n',
     '        print(line)\n', INDEP_T, "T12-I-prefix"),
    ("m-check-import", "check.py", "import evidence_in  # noqa: E402\n",
     "import evidence_in  # noqa: E402\nimport subprocess  # noqa: E402,F401\n", INDEP_T, "T12-I-holds"),
    ("m-check-opens", "check.py", "    matrix_obj, matrix_md = report.matrix(run)\n",
     '    open(os.path.join(REPO, "docs", "checker-rules-v8.md"), "rb").close()\n'
     "    matrix_obj, matrix_md = report.matrix(run)\n", INDEP_T, "T12-I-audit"),
    ("m-gate-v7", "evidence_in.py", 'RUN_GATE = os.path.join(REPO, "host", "a6_forms8.py")',
     'RUN_GATE = os.path.join(REPO, "host", "a6_check.py")', INDEP_T, "T12-I-holds"),
)
# the failure headers unittest prints after the run (`FAIL: test_x (module.Class.test_x)`, with a subTest's
# parameters after it): the result lines themselves differ for tests with subTests (Python 3.12; T-01d)
FAILURE = re.compile(r"^(FAIL|ERROR): (test_\S+) \((\S+)\)")
TAG = re.compile(r"T12-[RI]-[A-Za-z0-9-]+?(?=[:,\s]|$)")


def main(clone, tmpdir):
    orig = {}
    for f in sorted({m[1] for m in MUTANTS}):
        with open(os.path.join(clone, "checker8", f), encoding="utf-8") as h:
            orig[f] = h.read()
    bad = [name for name, f, old, _, _, _ in MUTANTS if orig[f].count(old) != 1]
    if bad:
        print("step6_mutants: not in one place: %s" % " ".join(bad))
        return 1
    caught = 0
    try:
        for name, f, old, new, test, tag in MUTANTS:
            path = os.path.join(clone, "checker8", f)
            with open(path, "w", encoding="utf-8") as h:
                h.write(orig[f].replace(old, new))
            p = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest",
                                "discover", "-t", "tests/host", "-s", "tests/host", "-p", test, "-v"],
                               cwd=clone, capture_output=True, text=True, timeout=1800,
                               env={"PATH": "/usr/bin:/bin", "TMPDIR": tmpdir})
            with open(path, "w", encoding="utf-8") as h:
                h.write(orig[f])
            failed = sorted({m.group(3).split(".")[1] + "." + m.group(2)
                             for m in map(FAILURE.match, p.stderr.split("\n")) if m})
            tags = sorted(set(TAG.findall(p.stderr)))
            hit = p.returncode != 0 and any(t == tag or t.startswith(tag + "-") for t in tags)
            caught += hit
            print("MUTANT %s file=%s test=%s exit=%d caught=%s named=%s failed=%s tags=%s" % (
                name, f, test, p.returncode, "YES" if hit else "NO", tag, ",".join(failed) or "-",
                ",".join(tags[:12]) + (",..." if len(tags) > 12 else "") or "-"))
    finally:
        for f, text in orig.items():
            with open(os.path.join(clone, "checker8", f), "w", encoding="utf-8") as h:
                h.write(text)
    print("MUTANTS caught=%d of %d" % (caught, len(MUTANTS)))
    return 0 if caught == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
