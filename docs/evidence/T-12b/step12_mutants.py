"""step12_mutants.py: throwaway (T-12b plan step 12, NEXT 122 item 2; plan section 5): each seeded change of the
lab-side reader target/include/sim_trace_read.h's new-form checks, one at a time, in a clone (never the working tree),
with tests/host/test_t12b_trace_read.py run there after each. A mutant counts as caught only when the run fails with
the failure tag it names (that test ran and failed; CLAUDE.md, T-04c). Each change is an exact text replacement that
must occur once in the file (as in step10a_mutants.py), anchored on text only the new code holds (the T-07 lesson).
Usage, from docs/evidence/T-12b/step12_record.sh:
    python3 -I -B docs/evidence/T-12b/step12_mutants.py <clone> <tmpdir>
Prints one line per mutant and `MUTANTS caught=<n> of <m>`; exit 0 only when every mutant is caught."""

import os
import re
import subprocess
import sys

TEST = "test_t12b_trace_read.py"
RD = "target/include/sim_trace_read.h"
MUTANTS = (   # (name, old text, new text, the failure tag that must appear)
    # the line after a TRACE line may be something else; its CYCLE line is taken later
    ("r-cycle-anywhere", "        if (stage == 2 && need_cycle) {",
     "        if (stage == 2 && need_cycle && strncmp(l, \"CYCLE \", 6) == 0) {", "T12B-TR-cycle-missing"),
    ("r-cycle-tick", "l[n] != '\\0' || tk != t->nrows - 1 || w != t->rows[t->nrows - 1].wall ||",
     "l[n] != '\\0' || w != t->rows[t->nrows - 1].wall ||", "T12B-TR-cycle-tick"),
    ("r-cycle-wall", " || w != t->rows[t->nrows - 1].wall ||", " ||", "T12B-TR-cycle-wall"),
    ("r-cycle-tick0", "                (tk == 0 && dl != w)) {", "                0) {", "T12B-TR-cycle-tick0"),
    ("r-cycle-late", "long long late = (long long)(w - dl)", "long long late = (long long)(dn - dl)", "T12B-TR-late"),
    ("r-launch-place", "if (nl != 3 + (size_t)t->replay || strncmp", "if (strncmp", "T12B-TR-launch-late"),
    ("r-launch-prefix", " || strncmp(l, \"LAUNCH prefix=/\", 15) != 0 ||", " ||", "T12B-TR-launch-prefix"),
    ("r-replay-after-launch", "strncmp(l, \"REPLAY \", 7) == 0 && t->nrows == 0 && t->form == 0) {",
     "strncmp(l, \"REPLAY \", 7) == 0 && t->nrows == 0) {", "T12B-TR-replay-late"),
    ("r-launch-contract", "(ct != 4 && ct != 5)", "ct < 0", "T12B-TR-launch-contract"),
    ("r-launch-plant", "            if (strcmp(pl, \"1d\") != 0 ||\n", "            if (0 ||\n",
     "T12B-TR-launch-plant"),
    ("r-launch-scenario", "(trace_scen_has_prefix(t->scenario, \"contract_version=\") && !trace_scen_has(t, cv))",
     "0", "T12B-TR-launch-scenario"),
    ("r-2d-unnamed", "            if (strcmp(pl, \"2d\") == 0) {", "            if (0) {", "T12B-TR-2d"),
    ("r-replay-unrecorded", "            t->replay = 1;\n", "", "T12B-TR-replay"),
    ("r-scenario-bound", "            if (strncmp(l, \"SCENARIO \", 9) != 0) {",
     "            if (strncmp(l, \"SCENARIO \", 9) != 0 || sl >= 799) {", "T12B-TR-scenario"),
    ("r-allow-scenario", "            if (trace_scen_has_prefix(t->scenario, \"lidar_age_min=\")) {",
     "            if (0) {", "T12B-TR-allow"),
    ("r-allow-f5", "} else if (t->form == 1 && sscanf(l, \"FAULT %llu F5 delay_max=%u%n\"",
     "} else if (0 && sscanf(l, \"FAULT %llu F5 delay_max=%u%n\"", "T12B-TR-allow"),
    ("r-none-refused", "    if (strcmp(s, \"none\") == 0) {", "    if (0) {", "T12B-TR-f6"),
    ("r-f6-contract", "} else if (t->contract == 5 && f6_on < 0 &&", "} else if (f6_on < 0 &&", "T12B-TR-old-f6"),
    ("r-f6-once", "} else if (t->contract == 5 && f6_on < 0 &&", "} else if (t->contract == 5 &&",
     "T12B-TR-f6-twice"),
    ("r-f6-end-once", "} else if (f6_on >= 0 && !f6_end &&", "} else if (f6_on >= 0 &&", "T12B-TR-f6-end-twice"),
    ("r-f6-variant", "\"f6_variant=%s\", fv);\n                if (!trace_scen_has(t, kv)) {",
     "\"f6_variant=%s\", fv);\n                if (0) {", "T12B-TR-f6-variant"),
    ("r-f6-end-tick", " && (long long)tk == f6_on + f6_len && fv[0] == f6_var) {", " && fv[0] == f6_var) {",
     "T12B-TR-f6-end-tick"),
    ("r-f6-end-optional", " || (f6_len >= 0 && !f6_end) ||", " ||", "T12B-TR-f6-no-end"),
    ("r-f7-contract", "} else if (t->contract == 5 && !f7_seen &&", "} else if (!f7_seen &&", "T12B-TR-old-f7"),
    ("r-f7-once", "} else if (t->contract == 5 && !f7_seen &&", "} else if (t->contract == 5 &&",
     "T12B-TR-f7-twice"),
    ("r-f7-priority", "\"f7_priority=%s\", fa);\n                if (!trace_scen_has(t, kv)) {",
     "\"f7_priority=%s\", fa);\n                if (0) {", "T12B-TR-f7-priority"),
    ("r-f7-optional", "        trace_scen_has_prefix(t->scenario, \"f7_at_tick=\") != f7_seen) {", "        0) {",
     "T12B-TR-f7-missing"),
    ("r-f8-tick", "\"f8_at_tick=%llu\", tk);\n                if (!trace_scen_has(t, kv)) {",
     "\"f8_at_tick=%llu\", tk);\n                if (0) {", "T12B-TR-f8-tick"),
    ("r-f8-once", "} else if (t->contract == 5 && !f8_seen &&", "} else if (t->contract == 5 &&",
     "T12B-TR-f8-twice"),
    ("r-f8-pgid", "l[n] == '\\0' && pg > 1 && u1 <= 1) {\n                /* T-12b: F8",
     "l[n] == '\\0' && u1 <= 1) {\n                /* T-12b: F8", "T12B-TR-f8-pgid"),
    ("r-f8-contract", "} else if (t->contract == 5 && !f8_seen &&", "} else if (!f8_seen &&", "T12B-TR-f8-contract4"),
    ("r-f8-with-f2",
     " || ((fl.kind == 2 || fl.kind == 3) && f8_seen) ||\n                (fl.kind == 8 && f23_seen)) {", ") {",
     "T12B-TR-f8-with-f2"),
    ("r-f8-not-input", "                input = 1;\n                f8_seen = 1;\n", "                f8_seen = 1;\n",
     "T12B-TR-f8"),
    ("r-reject-replay", "            if (t->form != 1 || t->replay ||", "            if (t->form != 1 ||",
     "T12B-TR-reject-replay"),
    ("r-reject-old-form", "            if (t->form != 1 || t->replay ||", "            if (t->replay ||",
     "T12B-TR-old-reject"),
    ("r-reject-pairs", " || !trace_reject_ok(dv, rs, (unsigned)sq) ||", " ||", "T12B-TR-reject-scan"),
    ("r-reject-seq", "return (strcmp(rs, \"SIZE\") != 0 && strcmp(rs, \"EXPIRED\") != 0) || seq == 0;",
     "return 1;", "T12B-TR-reject-seq"),
    ("r-reject-reason", "        return 0;\n    }\n    if (seq != 0) {",
     "        return 1;\n    }\n    if (seq != 0) {", "T12B-TR-reject-reason"),
    ("r-reject-u32", " || by > 4294967295ULL ||", " ||", "T12B-TR-reject-bytes"),
    ("r-reject-cap", "                t->nrejects >= SIM_TR_REJECT_KEPT) {", "                0) {", "T12B-TR-buffer"),
    ("r-reject-total",
     "         t->nrejects != (size_t)(s_reject < SIM_TR_REJECT_KEPT ? s_reject : SIM_TR_REJECT_KEPT)) ||",
     "         0) ||", "T12B-TR-reject-total"),
    ("r-reject-no-total", "(s_reject < 0 ? t->nrejects != 0 :", "(s_reject < 0 ? 0 :", "T12B-TR-summary"),
    ("r-summary-negative", " && l[n] == '\\0' && rt >= 0) {", " && l[n] == '\\0') {",
     "T12B-TR-summary-negative"),
    ("r-summary-old-form", "        if (stage == 2 && t->form == 1 &&\n", "        if (stage == 2 &&\n",
     "T12B-TR-old-summary"),
)
FAILURE = re.compile(r"^(FAIL|ERROR): (test_\S+) \((\S+)\)")
TAG = re.compile(r"T12B-TR-[A-Za-z0-9-]+?(?=[:,\s]|$)")


def main(clone, tmpdir):
    path = os.path.join(clone, RD)
    with open(path, encoding="utf-8") as h:
        orig = h.read()
    bad = [m[0] for m in MUTANTS if orig.count(m[1]) != 1]
    if bad:
        print("step12_mutants: not in one place: %s" % " ".join(bad))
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
            print("MUTANT %s file=%s test=%s exit=%d caught=%s named=%s failed=%s tags=%s" % (
                name, RD, TEST, p.returncode, "YES" if hit else "NO", tag, ",".join(failed) or "-",
                ",".join(tags) or "-"))
    finally:
        with open(path, "w", encoding="utf-8") as h:
            h.write(orig)
    print("MUTANTS caught=%d of %d" % (caught, len(MUTANTS)))
    return 0 if caught == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
