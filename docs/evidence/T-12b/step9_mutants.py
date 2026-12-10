"""step9_mutants.py: throwaway (T-12b plan step 9, the report and the command, NEXT 119 item 2; plan sections 2.7 and 8
step 9; R399 item 1): each seeded change of checker8's step-9 code, one at a time, in a clone (never the working tree),
with the test file it names run there after each. A mutant counts as caught only when the run fails with the failure
tag it names (that test ran and failed; CLAUDE.md, T-04c). Each change is an exact text replacement that must occur
once in the file (as in step8_mutants.py). Plan section 2.7 names no mutant; these seed D2.1's order (each step
removed, the timing gate before the doubts), Q-V2's exit and its forms, R399 item 1's span, the run scope, D5.3's
list and limits, the contract line, the sentences, the assumptions and the controller list.
Usage, from docs/evidence/T-12b/step9_record.sh:
    python3 -I -B docs/evidence/T-12b/step9_mutants.py <clone> <tmpdir>
Prints one line per mutant and `MUTANTS caught=<n> of <m>`; exit 0 only when every mutant is caught."""

import os
import re
import subprocess
import sys

TEST = "test_t12b_pipeline.py"
CHK, REP, EV, GATES, RULES = ("checker8/check.py", "checker8/report.py", "checker8/evidence_in.py", "checker8/gates.py",
                              "checker8/rules.py")
STEPS = ("        results = doubts.apply(results, ds)                    # step 3: an open doubt withholds a PASS\n"
         "        results, t = gates.timing_gate(row, results, values)   # step 4: a late cycle in a rule's span\n")
MUTANTS = (   # (name, file, old text, new text, the failure tag that must appear)
    # D2.1 (a): step 4 before step 3, so a PASS both withhold names the late cycle
    ("p-timing-first", CHK, STEPS,
     "        results, t = gates.timing_gate(row, results, values)   # step 4: a late cycle in a rule's span\n"
     "        results = doubts.apply(results, ds)                    # step 3: an open doubt withholds a PASS\n",
     "T12B-P-step3-4"),
    # D2.1 (a) step 3 left out
    ("p-no-doubts", CHK, "        results = doubts.apply(results, ds)   ", "        results = list(results)   ",
     "T12B-P-step3"),
    # D2.1 (a) step 4 left out
    ("p-no-timing", CHK, "        results, t = gates.timing_gate(row, results, values)   ",
     "        t = t   ", "T12B-P-step4"),
    # D2.1 (a) step 2: the allowance schedule's check (Q-C1 (a)) left out of the row gate
    ("p-no-compliance", CHK, "    if why is not None:\n        raise evidence_in.Refused(why)\n    return row\n",
     "    return row\n", "T12B-P-step2"),
    # Q-V2 (a): an integrity refusal exits 0
    ("p-integrity-exit", CHK, "        code = 3\n    if run[\"errors\"]:", "        code = 0\n    if run[\"errors\"]:",
     "T12B-P-step1"),
    # Q-V2 (a): a line that only contains an integrity form counts (search for fullmatch)
    ("p-integrity-search", EV, "        m = next((r.fullmatch(line.strip()) for r in INTEGRITY_RES if r.fullmatch(",
     "        m = next((r.search(line.strip()) for r in INTEGRITY_RES if r.search(", "T12B-P-integrity"),
    # Q-V2 (a): a claim and a record that agree counted as a mismatch
    ("p-integrity-equal", EV, "        if m is not None and m.group(1) != m.group(2):\n",
     "        if m is not None:\n", "T12B-P-integrity"),
    # R399 item 1: K8's span R_regain alone, as at plan step 5
    ("r399-regain-only", GATES, "        return max(r, k)\n", "        return r\n", "T12B-P-r399"),
    # R399 item 1: K4 from c's FAIL span read from the first tick below task speed whatever its heading
    ("r399-fail-end", RULES,
     '        return f.get("first_below_tick") if f.get("not_held") else f.get("judged_span_last_tick")\n'
     '    return None\n'
     '\n\ndef k8(', '        return f.get("first_below_tick")\n    return None\n\n\ndef k8(', "T12B-P-r399"),
    # D2.1 (a) step 8: the run scope given when no rule FAILs (an INCONCLUSIVE ignored)
    ("p-scope-fail-only", REP, 'r["verdict"] != "PASS"]\n    if judged and not withheld:',
     'r["verdict"] == "FAIL"]\n    if judged and not withheld:', "T12B-P-step8"),
    # D5.3 (b) in place of (a): only the open doubts printed
    ("p-open-doubts-only", REP, "            for d in doubts]\n", "            for d in doubts if d[\"open\"]]\n",
     "T12B-P-report"),
    # D5.3 (a): a stated limit left out
    ("p-limit-missing", REP, '                                "simd\'s own thread."))\n',
     '                                "simd\'s own thread."))[:2]\n', "T12B-P-report"),
    # D6.1 (a): a version-4 controller not reported apart
    ("p-contract-v4-silent", CHK, "    return report.CONTRACT_V4 % row[\"controller\"] if version == 4 else None\n",
     "    return None\n", "T12B-P-contract"),
    # table 3: K6's FAIL sentence with the message's bytes where its seq belongs
    ("p-k6-fail-seq", REP, 'f["first_reason"], f["first_seq"],\n                                f["first_bytes"])',
     'f["first_reason"], f["first_bytes"],\n                                f["first_seq"])', "T12B-P-sentences"),
    # table 3: K8's PASS sentence names R_regain where c belongs
    ("p-k8-pass-c", REP,
     '                   FAULT_WORDS["F8"], f["fault_tick"], f["first_command_tick"], f["r_regain_tick"],\n'
     '                   f["first_command_tick"])',
     '                   FAULT_WORDS["F8"], f["fault_tick"], f["r_regain_tick"], f["r_regain_tick"],\n'
     '                   f["first_command_tick"])', "T12B-P-sentences"),
    # Requirement 4.A: kernel tracing read the other way round
    ("p-traced-inverted", CHK, 'return "on (ktrace.txt ktrace_rows)" if label in assumed["ktrace_rows"] else',
     'return "on (ktrace.txt ktrace_rows)" if label not in assumed["ktrace_rows"] else', "T12B-P-assumed"),
    # Requirement 4.A: a QEMU command without -icount reported as not recorded
    ("p-icount-none", EV, '"none in the command"\n', '"not recorded"\n', "T12B-P-assumed"),
    # Q-K6b (a): a controller listed twice accepted
    ("p-controllers-twice", EV, 'e["contract_version"] > 0 and e["name"] not in out):',
     'e["contract_version"] > 0):', "T12B-P-controllers"),
)
FAILURE = re.compile(r"^(FAIL|ERROR): (test_\S+) \((\S+)\)")
TAG = re.compile(r"T12B-P-[A-Za-z0-9-]+?(?=[:,\s]|$)")


def main(clone, tmpdir):
    origs = {}
    for f in sorted({m[1] for m in MUTANTS}):
        with open(os.path.join(clone, f), encoding="utf-8") as h:
            origs[f] = h.read()
    bad = [m[0] for m in MUTANTS if origs[m[1]].count(m[2]) != 1]
    if bad:
        print("step9_mutants: not in one place: %s" % " ".join(bad))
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
