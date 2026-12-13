#!/usr/bin/env python3
"""A6 check (T-01, hardened in T-01b, taught the sim suite in T-02): every test result is recorded with the SHA-256 of
the target binaries, the SDP, QEMU and qcc versions and the exact commands, and the run's evidence files agree with
each other.

Suites (per run folder in RUNS_DIR):
  target-test-<UTC time>, target-test-mN-<UTC time>   T-01/T-01b's motor tests (motor_test, T00-T14). Retired in T-02
      (R32 Q7); still checked here so the T-01b runs can be re-checked, with the same rules as at T-01b.
  sim-<UTC time>, sim-mN-<UTC time>                   T-02's sim_test (T00-T14, S1-S6) and simd's plant traces.
A name without -mN is an acceptance run; -mN is a mutant run (A3 evidence), checked the same way except for rule 7 and
the sim section rules.

Checks, per run:
  1. host/evidence.py run_problems (T-01b scope 2, finding E-03): the manifest hashes, the suite/profile/mutant labels
     across env.txt, the manifest, commands.txt and the folder name, the locks, result.txt and dumps.txt, each
     binary's dump line against the manifest, and the clean-tree stamp (R21, T-01b scope 1).
  2. deploy-manifest.txt has a sha256 line for each of the suite's binaries (and, for sim, each fixture).
  3. dumps.txt says "dump <name>: yes" for those binaries.
  4. env.txt has non-empty qemu_version, sdp_version_owner, sdp_version_packages, sdp_version_tree (none NOT FOUND),
     host_os, and a non-empty qcc_V block.
  5. commands.txt has the suite's make line and the full qemu-system-x86_64 command line with -nic none.
  6. serial.log parses cleanly (T-01b scope 3, finding E-05; host/evidence.py, with the suite's test program owning
     the TEST lines), has a complete test-program section with exactly one TEST line per test id and one TESTS line
     that agrees with them, and "END <program> rc=N" equal to "DONE rc=N".
  7. An acceptance run also needs every test PASS and DONE rc=0 (T-01b scope 2).
  8. (sim acceptance runs, T-02) simd's sections: exactly the nine labels sim_test writes (ten, with S2-early, for a run
     whose commit has target/tests/fixtures/s2-early.scn: Codex finding B-T02-06, R39), each clean, ended with rc=0,
     made of plant-trace lines only, with a SCENARIO line naming the expected fixture with its manifest hash and mode,
     a REPLAY line exactly for replays (a fixture's manifest hash, or for S4-live-replay the SHA-256 of S4-live's
     accept log), TRACE ticks 0 .. ticks_total once each, and a SUMMARY with complete=1, lost=0 and counts equal to
     the lines (R33j). A2 on the host: S4-replay1 and S4-replay2 have identical TRACE lines without wall time, and so
     do S4-live and S4-live-replay, whose accept logs are also identical. S5 and S6 again from the committed trace
     (stricter than relying on sim_test): S5 has no STALL line, every tick's lateness <= 5 ms and every 10-tick window
     <= 105 ms (R33a); S6 has a STALL line and the 10 tick gaps after the longest one are each >= 5 ms (R33b).
  9. (sim acceptance runs; Codex finding B-T02-01, rulings R39 and R40) every simd section is recomputed on the host:
     tests/host/sim_replay.c (as committed at HEAD; its blob id is printed) is compiled against the run commit's own
     core (git show <git_commit>:target/include/..., never the working tree) and replays the section from its scenario
     fixture (<git_commit>:target/tests/fixtures/<file>, whose sha256 must be the SCENARIO line's) and its own
     WRITER/ACCEPT lines. A replay section's WRITER/ACCEPT lines must also be its replay source (the fixture's lines,
     or S4-live's for S4-live-replay). With the section's recorded wall_ns, every TRACE, CONTACT, STALL, SUMMARY,
     WRITER and ACCEPT line must equal the run's, in order; with a perfect 10 ms clock, the plant fields (TRACE
     without wall_ns, CONTACT) must equal. This checks that a section is what the core computes from its inputs, not
     that the serial log is authentic: a section whose accept log and trace were changed together stays consistent.
     R42/R43 (Codex round 2, R2-02): rule 9 refuses to run (a FAIL) if any GIT_* variable is set (its callers remove
     them), and its git calls, like the S2-early lookup of rule 8, run as git --no-replace-objects with
     GIT_CONFIG_NOSYSTEM=1 and GIT_CONFIG_GLOBAL=/dev/null, so a replace ref can't stand another commit's core in.
 10. (Codex finding B-T02-04, R40) STALL and SUMMARY lines, without the core: in every sim run, each STALL line is
     `STALL <tick> <ms>.<3 digits>` and each SUMMARY has exactly its nine fields in order, each well formed; in
     acceptance runs, the STALL lines are exactly one per TRACE gap over 30 ms (3 nominal ticks), each with that gap,
     and SUMMARY's max_lateness_ns and contact equal the values recomputed from the TRACE lines.
Lab runs (T-03a): lab-<UTC time>, lab-mN-<UTC time>, lab_test's C1-C8, L1-L3 and D1.
 Q12. (every lab run; R50 Q12) each TEST line's trace_sha256 is the SHA-256 of the printed simd section it judged
     (D1: simd.C7-replay); a PASS or FAIL line without one fails.
  8. (lab acceptance runs) simd sections exactly C1-C8, L1-L3 and C7-replay, runner sections exactly C1-C8, L2 and
     L3, each clean, rc=0; each simd section as rule 8 above (its row's fixture with the manifest's hash, live, or
     for C7-replay replaying C7's accept log; TRACE ticks; SUMMARY counts, LOG and FAULT included); each runner
     section only RUN/SPAWN/ARM/EXIT lines, its RUN line naming the row's fixture, controller and fault with the
     manifest's hashes, its ARM line (fault rows only) OK to the spawned group, EXIT simd_rc=0 group_gone=1 timeout=0;
     lab_test's LAB line naming the manifest's runner and simd (A5: one hash each); FAULT F1/F5 lines exactly as the
     scenario makes them.
  9. every simd section replayed as rule 9 above (C7-replay's accept log must be C7's).
 10. every simd section as rule 10 above; SUMMARY's form follows the SCENARIO line (T-03a: log= and fault=).
 11. the matrix re-judged on the host from the sections (Python, from the documents, not lab_test's code): each row's
     expected plant fact (plan section 6) holds, and every LOG line obeys the log rule (A2).
Controller-matrix runs (T-04b, R135): matrix-<NAME>-<UTC time>, one controller binary <NAME> (built by `make matrix`
from one committed source file) through lab_test's rows M1-M5 (MATRIX_ROWS: each the situation of a calibration row).
Always acceptance runs. Rules 1-10 and Q12 as for a lab run, with the matrix's sections (exactly simd.M1-M5 and
runner.M1-M5), its binaries (simd, runner, lab_test, <NAME>) and fixtures; every T-03c and T-04b record rule (R115-R118,
R134); the manifest's matrix lines (matrix_manifest_problems: the controller's name, source and hashes, the freeze
check, the kernel-trace rows); lab_test's LAB line naming the controller and its hash. Rule 11: a row may be PASS or
FAIL, never INCONCLUSIVE (TESTS inconclusive=0), and its TEST verdict must be what a6 reads from the section, the row
judged as its situation's row.
T-04b R141 (finding F-3): an I1 run made after R141 (any not in PRE_R141_I1_RUNS) must carry the probe's descriptor
report in its boundary_probe section, judged as lab_judge.h's lj_i1_fds judges it (docs/isolation.md); a matrix run
not in MATRIX_V4_RUNS carries the checker_v5 freeze lines, the four committed checker-v4 runs the checker_v4 lines.
T-04d (R165; checker-v7): the checker tag lines a matrix run must carry are those of the newest checker tag that is the
run's commit or an ancestor of it (freeze_check.newest_checker_tag, the one rule the build's freeze check uses at
HEAD), in place of the fixed checker_v4/checker_v5 choice; a run in MATRIX_V4_RUNS must still derive checker-v4.
T-04c (R147 F-1, F-8 and the stricter S1-S3; checker-v6): a matrix run's source and freeze lines are compared with its
commit's own git objects (matrix_record_problems): the source file's blob and SHA-256, the build line, the freeze
record and the checker tag; and (S2) no file under freeze_check.py's frozen paths changed between a recorded freeze
and the run's commit. Shape alone never passes.
Any missing item fails A6 for that run; never PASS on missing evidence.

Usage: a6_check.py RUNS_DIR [--only RUN_ID ...] [--locks DIR]   (DIR holds the lab's locks; default locks/)
Exit 0 = A6 PASS (at least one acceptance run checked, every checked run passes); 1 = FAIL; 2 = bad arguments.
"""

import argparse
import atexit
import hashlib
import os
import re
import subprocess
import sys
import tempfile

# python3 -I leaves this script's folder off sys.path; add it (never the cwd) for the shared checks.
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import evidence  # noqa: E402
import freeze_check  # noqa: E402  (T-04c S2: the frozen path lists and the record names, one source)
import src_stamp  # noqa: E402

REPO =os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
DRIVER = "tests/host/sim_replay.c"

RUN_RE = re.compile(r"^(target-test|sim|lab)(?:-(m[0-9]+))?-\d{8}T\d{6}Z$")
TEST_RE = re.compile(r"^TEST ([TSCLDIM]\d\d?) (PASS|FAIL|INCONCLUSIVE) ")   # T-03b: I1, I2 join the C/L/D rows;
#                                                                          T-04b: the matrix rows M1-M5
TESTS_RE = re.compile(r"^TESTS total=(\d+) pass=(\d+) fail=(\d+) inconclusive=(\d+)\s*$")
FIXTURE_RE = re.compile(r"(?m)^([0-9a-f]{64})  stage/fixtures/(\S+)$")
SPECS = {
    "target-test": {"binaries": ("sim_motor", "motor_test", "motor_client"), "program": evidence.MOTOR_TEST,
                    "tests": ["T%02d" % i for i in range(15)], "fixtures": ()},
    "sim": {"binaries": ("simd", "sim_test", "sim_client", "prio_break"), "program": evidence.SIM_TEST,
            "tests": ["T%02d" % i for i in range(15)] + ["S%d" % i for i in range(1, 7)],
            "fixtures": ("t-motor.scn", "s1.scn", "s1.accept", "s1.expect", "s2.scn", "s2.accept", "s3.scn",
                         "s3.accept", "s3.expect", "s4.scn", "s4.accept", "s5.scn", "s6.scn")},
    "lab": {"binaries": ("simd", "runner", "lab_test", "reference", "buggy-fast", "logblock", "log_client"),
            "program": evidence.LAB_TEST, "tests": ["C%d" % i for i in range(1, 9)] + ["L1", "L2", "L3", "D1"],
            "fixtures": ("f0.scn", "f1.scn", "f2.scn", "f3.scn", "f5.scn", "l1.scn", "l2.scn", "l3.scn")},
}
# T-03a: lab_test's rows that use the runner: label -> (scenario, controller binary, fault, fault tick)
LAB_ROWS = {"C1": ("f0.scn", "reference", None, None), "C2": ("f1.scn", "reference", None, None),
            "C3": ("f1.scn", "buggy-fast", None, None), "C4": ("f2.scn", "reference", "F2", 250),
            "C5": ("f3.scn", "reference", "F3", 250), "C6": ("f1.scn", "logblock", None, None),
            "C7": ("f5.scn", "logblock", None, None), "C8": ("f5.scn", "reference", None, None),
            "L2": ("l2.scn", "log_client", None, None), "L3": ("l3.scn", "log_client", "F2", 30)}
# the lab's simd sections: label -> (scenario, replay source), as SIM_SECTIONS
LAB_SECTIONS = dict({k: (v[0], None) for k, v in LAB_ROWS.items()}, L1=("l1.scn", None),
                    **{"C7-replay": ("f5.scn", "live:C7")})
LAB_TRACE_OF = {"D1": "C7-replay"}   # the simd section a TEST line's trace_sha256 names (else its own id)
# T-03b rows (R85-R87), added to the T-03a set. A committed run made before T-03b (the legacy list) has none of them,
# so a6 checks it against the smaller T-03a structure; a new run is checked against the full T-03b structure.
LAB_ROWS_T03B = {"C9": ("f4.scn", "reference", "F4", 40), "I1": ("f0.scn", "boundary_probe", None, None),
                 "I2": ("f2.scn", "forking_controller", "F2", 250)}
LAB_SECTIONS_T03B = {"C9": ("f4.scn", None), "I1": ("f0.scn", None), "I2": ("f2.scn", None)}
LAB_BINARIES_T03B = ("boundary_probe", "forking_controller", "unapproved_client")
LAB_TESTS_T03B = ["C9", "I1", "I2"]
LAB_FIXTURES_T03B = ("f4.scn",)


# T-04b (R135): the controller matrix. One controller (the run folder's NAME, built by `make matrix` from one committed
# source file) through five rows on the lab's existing fixtures, under the enforcing lab policy as default__ctl, uid
# 1000. Each row is the situation of one calibration row, whose expected plant facts lab_test's row gate applies to it
# (lj_judge_c with that row's id) and rule 11 here re-judges (lab_row_facts with that id). A matrix run is an
# acceptance run when its evidence is complete; its rows may be PASS or FAIL, never INCONCLUSIVE, and each TEST verdict
# must be the one a6 reads from the section.
MATRIX_RUN_RE = re.compile(r"^matrix-([a-z][a-z0-9-]{0,23})-\d{8}T\d{6}Z$")
MATRIX_ROWS = {"M1": ("f0.scn", None, None, "C1"), "M2": ("f1.scn", None, None, "C2"),
               "M3": ("f2.scn", "F2", 250, "C4"), "M4": ("f3.scn", "F3", 250, "C5"),
               "M5": ("f5.scn", None, None, "C8")}   # label -> (fixture, fault, fault tick, the situation's row)
MATRIX_KTRACE_ROWS = "M5"   # R135 Q8: every matrix run records M5's kernel trace (locks/ktrace-matrix)


def matrix_version(name):
    """The structure of a matrix run of controller `name`: (rows, sections, tests, binaries, fixtures, situations), the
    lab's tuple plus each row's situation."""
    rows = {k: (scn, name, fault, at) for k, (scn, fault, at, _s) in MATRIX_ROWS.items()}
    sections = {k: (v[0], None) for k, v in MATRIX_ROWS.items()}
    fixtures = tuple(sorted({v[0] for v in MATRIX_ROWS.values()}))
    return (rows, sections, sorted(MATRIX_ROWS), ("simd", "runner", "lab_test", name), fixtures,
            {k: v[3] for k, v in MATRIX_ROWS.items()})


def lab_version(run_id):
    """The lab structure a run is checked against (R91): the full T-03b set for a new run, the smaller T-03a set for
    a committed legacy run. Returns (rows, sections, tests, binaries, fixtures)."""
    base = SPECS["lab"]
    if run_id in LEGACY_RUNNER_SHA_RUNS:
        return LAB_ROWS, LAB_SECTIONS, base["tests"], base["binaries"], base["fixtures"]
    return (dict(LAB_ROWS, **LAB_ROWS_T03B), dict(LAB_SECTIONS, **LAB_SECTIONS_T03B),
            base["tests"] + LAB_TESTS_T03B, base["binaries"] + LAB_BINARIES_T03B, base["fixtures"] + LAB_FIXTURES_T03B)
# label -> (scenario fixture, replay source: a fixture, "live:<label>" for a replay of that live section, or None)
SIM_SECTIONS = {
    "S1": ("s1.scn", "s1.accept"), "S2": ("s2.scn", "s2.accept"), "S3": ("s3.scn", "s3.accept"),
    "S4-replay1": ("s4.scn", "s4.accept"), "S4-replay2": ("s4.scn", "s4.accept"), "S4-live": ("s4.scn", None),
    "S4-live-replay": ("s4.scn", "live:S4-live"), "S5": ("s5.scn", None), "S6": ("s6.scn", None),
}
# B-T02-06 (R39): S2's reads from both lidar phases, for runs whose commit has the fixture
EARLY_FIXTURE = "target/tests/fixtures/s2-early.scn"
EARLY_SECTIONS = {"S2-early": ("s2-early.scn", None)}
ALL_SECTIONS = dict(SIM_SECTIONS, **EARLY_SECTIONS)
TICK_NS = 10000000
MAX_LATENESS_NS = 5000000          # S5, card + R33a (frozen)
MAX_WINDOW_NS = 105000000          # S5, R33a (frozen)
MIN_GAP_AFTER_STALL_NS = 5000000   # S6, R33b
STALL_NS = 3 * TICK_NS             # SIM_STALL_NS: a STALL line for every gap over 3 nominal ticks
SUMMARY_KEYS = ("ticks", "trace", "accept", "writer", "stall", "contact", "max_lateness_ns", "lost", "complete")
# T-03a form (docs/trace-format.md): log= and fault= after stall=, in a section whose SCENARIO has log_latency_ticks
SUMMARY_KEYS_T03A = ("ticks", "trace", "accept", "writer", "stall", "log", "fault", "contact", "max_lateness_ns",
                     "lost", "complete")
SUMMARY_VALUE = {"contact": r"\d+|none", "max_lateness_ns": r"-?\d+", "complete": r"[01]"}
STALL_RE = re.compile(r"^STALL (\d+) (\d+)\.(\d{3})$")
REPLAYED = ("TRACE ", "CONTACT ", "STALL ", "SUMMARY ", "WRITER ", "ACCEPT ", "LOG ", "FAULT ")
RULE9_INFO = {}                    # run name -> the rule 9 line printed with its verdict (R40: names the driver)
read = evidence.read_text


def tokens_kv(line):
    return dict(t.split("=", 1) for t in line.split()[1:] if "=" in t)


# B-T03a-02 / Codex B-T04a-01: the runner section's expected args per row, and the lines that carry key=value tokens.
RUN_ARGS = {"L2": "1", "L3": "1"}   # the lab passes one argument (stream / block) to log_client; controllers get none
RUNNER_SECTION_SHA_RE = re.compile(r" runner_section_sha256=([0-9a-f]{64})(?: |$)")


def repeated_key(line):
    """The first key that appears more than once among `line`'s key=value tokens (after its first word), or None.
    a6 refuses such a line, as the checker's evidence_in.fields does (Codex B-T04a-01, R63)."""
    keys = [t.split("=", 1)[0] for t in line.split()[1:] if "=" in t]
    return next((k for k in keys if keys.count(k) > 1), None)


def t03a_form(lines):
    """Is this section in the T-03a form (docs/trace-format.md): its SCENARIO line has log_latency_ticks?"""
    return bool(lines) and lines[0].startswith("SCENARIO ") and " log_latency_ticks=" in lines[0]


def sim_section_problems(name, sec, log, fixtures, sections, table=None):
    """Rule 8 for one simd section; returns problems (strings). table: label -> (scenario, replay source)."""
    label = name[len("simd."):]
    scen, replay = (table or ALL_SECTIONS)[label]
    p = ["%s: %s" % (name, x) for x in log.section_problems(name)]
    if not sec["ended"] or sec["rc"] != 0:
        p.append("%s: not ended with rc=0 (rc=%s)" % (name, sec["rc"]))
    lines = sec["lines"]
    bad = [l for l in lines if not l.startswith(tuple(k + " " for k in evidence.SIMD_KINDS))]
    if bad:
        p.append("%s: %d line(s) that are not plant-trace lines, first %r" % (name, len(bad), bad[0][:60]))
    if not lines or not lines[0].startswith("SCENARIO "):
        p.append("%s: the first line is not SCENARIO" % name)
        return p
    sc = tokens_kv(lines[0])
    if sc.get("file") != scen or sc.get("sha256") != fixtures.get(scen):
        p.append("%s: SCENARIO file=%s sha256=%s, expected %s with the manifest's %s" % (
            name, sc.get("file"), sc.get("sha256"), scen, fixtures.get(scen)))
    if sc.get("mode") != ("live" if replay is None else "replay"):
        p.append("%s: SCENARIO mode=%s, expected %s" % (name, sc.get("mode"), "live" if replay is None else "replay"))
    replays = [l for l in lines if l.startswith("REPLAY ")]
    if replay is None:
        if replays:
            p.append("%s: a live run with a REPLAY line" % name)
    elif len(replays) != 1 or lines[1] != replays[0]:
        p.append("%s: needs exactly one REPLAY line, right after SCENARIO" % name)
    else:
        rp = tokens_kv(replays[0])
        if replay.startswith("live:"):
            src = sections.get("simd." + replay[len("live:"):])
            alog = evidence.accept_log(src["lines"]) if src else None
            want = (evidence.sha_text(alog), str(alog.count("\n"))) if alog is not None else (None, None)
            if (rp.get("sha256"), rp.get("entries")) != want:
                p.append("%s: REPLAY sha256=%s entries=%s, the live run's accept log has sha256=%s entries=%s"
                         % (name, rp.get("sha256"), rp.get("entries"), want[0], want[1]))
        elif rp.get("file") != replay or rp.get("sha256") != fixtures.get(replay):
            p.append("%s: REPLAY file=%s sha256=%s, expected %s with the manifest's %s" % (
                name, rp.get("file"), rp.get("sha256"), replay, fixtures.get(replay)))
    ticks = [l.split() for l in lines if l.startswith("TRACE ")]
    try:
        total = int(sc.get("ticks_total", ""))
    except ValueError:
        total = -1
    if [t[1] for t in ticks] != [str(k) for k in range(total + 1)] or any(len(t) != 13 for t in ticks):
        p.append("%s: TRACE lines are not ticks 0 .. ticks_total=%s, once each, 12 fields" % (name, total))
    summaries = [l for l in lines if l.startswith("SUMMARY ")]
    if len(summaries) != 1 or lines[-1] != summaries[0]:
        p.append("%s: needs exactly one SUMMARY line, last" % name)
    else:
        s = tokens_kv(summaries[0])
        counts = {"ticks": str(total), "trace": str(len(ticks)), "complete": "1", "lost": "0",
                  "accept": str(sum(1 for l in lines if l.startswith("ACCEPT "))),
                  "writer": str(sum(1 for l in lines if l.startswith("WRITER "))),
                  "stall": str(sum(1 for l in lines if l.startswith("STALL ")))}
        if t03a_form(lines):
            counts["log"] = str(sum(1 for l in lines if l.startswith("LOG ")))
            counts["fault"] = str(sum(1 for l in lines if l.startswith("FAULT ")))
        diff = {k: (s.get(k), v) for k, v in counts.items() if s.get(k) != v}
        if diff:
            p.append("%s: SUMMARY disagrees with the section or is incomplete: %s" % (name, diff))
    return p


def format_problems(name, lines):
    """Rule 10, every sim run: STALL and SUMMARY lines are well formed."""
    p = []
    keys = SUMMARY_KEYS_T03A if t03a_form(lines) else SUMMARY_KEYS
    for line in lines:
        if line.startswith(("SCENARIO ", "SUMMARY ", "REPLAY ", "FAULT ")):
            dup = repeated_key(line)
            if dup:
                p.append("%s: the %s line repeats the key %s" % (name, line.split(" ", 1)[0], dup))
        if line.startswith("STALL ") and not STALL_RE.match(line):
            p.append("%s: malformed STALL line %r" % (name, line))
        if (line.startswith(("LOG ", "FAULT ")) or line == "LOG" or line == "FAULT") and not t03a_form(lines):
            p.append("%s: a %s line in a T-02 form section" % (name, line.split(" ", 1)[0]))
        if line.startswith("SUMMARY "):
            toks = line.split()[1:]
            if [x.split("=", 1)[0] for x in toks] != list(keys) or any("=" not in x for x in toks):
                p.append("%s: SUMMARY does not have exactly the fields %s in order" % (name, " ".join(keys)))
                continue
            for k, v in (x.split("=", 1) for x in toks):
                if not re.fullmatch(SUMMARY_VALUE.get(k, r"\d+"), v):
                    p.append("%s: SUMMARY %s=%r is malformed" % (name, k, v))
    return p


def gap_ms(g):
    return "%d.%03d" % (g // 1000000, g // 1000 % 1000)   # as simd prints it (sim_print_trace)


def stall_summary_problems(name, lines):
    """Rule 10, acceptance runs: STALL lines against the TRACE gaps; SUMMARY's lateness and contact recomputed."""
    p = []
    traces = [l.split() for l in lines if l.startswith("TRACE ")]
    try:
        w = [int(f[-1]) for f in traces]
        ticks = [int(f[1]) for f in traces]
    except (ValueError, IndexError):
        return ["%s: a TRACE line without a numeric tick and wall_ns" % name]
    gaps = {ticks[i]: max(w[i] - w[i - 1], 0) for i in range(1, len(w))}
    want = {k: gap_ms(g) for k, g in gaps.items() if g > STALL_NS}
    seen = set()
    for i, line in enumerate(lines):
        m = STALL_RE.match(line)
        if not m:
            continue
        k, ms = int(m.group(1)), "%s.%s" % (m.group(2), m.group(3))
        nxt = next((l for l in lines[i + 1:] if l.startswith("TRACE ")), "")
        if not nxt.startswith("TRACE %d " % k):
            p.append("%s: STALL %d is not right before TRACE %d" % (name, k, k))
        if k in seen:
            p.append("%s: a second STALL line for tick %d" % (name, k))
        seen.add(k)
        if k not in gaps:
            p.append("%s: STALL %d %s names no TRACE gap" % (name, k, ms))
        elif want.get(k) != ms:
            p.append("%s: STALL %d %s, but the TRACE gap at tick %d is %s ms" % (name, k, ms, k, gap_ms(gaps[k])))
    for k in sorted(set(want) - seen):
        p.append("%s: the TRACE gap at tick %d is %s ms (> 30 ms), but there is no STALL line for it" % (name, k, want[k]))
    summary = [l for l in lines if l.startswith("SUMMARY ")]
    if len(summary) == 1 and not format_problems(name, summary):
        s = tokens_kv(summary[0])
        late = max(g - TICK_NS for g in gaps.values()) if gaps else None
        if late is not None and int(s["max_lateness_ns"]) != late:
            p.append("%s: SUMMARY max_lateness_ns=%s, recomputed from the TRACE wall times: %d" % (
                name, s["max_lateness_ns"], late))
        first = next((int(f[1]) for f in traces if len(f) == 13 and f[11] == "1"), None)
        if s["contact"] != ("none" if first is None else str(first)):
            p.append("%s: SUMMARY contact=%s, the first TRACE tick with contact=1 is %s" % (name, s["contact"], first))
        contacts = [l for l in lines if l.startswith("CONTACT ")]
        if [c.split()[1] for c in contacts] != ([] if first is None else [str(first)]):
            p.append("%s: CONTACT lines %s, expected %s" % (name, [c.split()[1] for c in contacts],
                                                            "none" if first is None else "one at tick %s" % first))
    return p


def run_commit(man_text):
    m = re.search(r"(?m)^git_commit=([0-9a-f]{40})$", man_text)
    return m.group(1) if m else None


def has_s2_early(man_text):
    """Does the run's commit have s2-early.scn (so its sim_test writes S2-early)? Any GIT_* variable set counts as
    yes (R43): the stricter set is required, and rule 9 reports the environment."""
    c = run_commit(man_text)
    if c is None:
        return False
    if src_stamp.git_env_names(os.environ):
        return True
    return subprocess.run(["git", "--no-replace-objects", "-C", REPO, "cat-file", "-e", "%s:%s" % (c, EARLY_FIXTURE)],
                          capture_output=True, env=src_stamp.git_run_env()).returncode == 0


def git(*args):
    """Rule 9's git (R42/R43): no replacement objects, no system or global config; the caller removed GIT_*."""
    r = subprocess.run(["git", "--no-replace-objects", "-C", REPO] + list(args), capture_output=True,
                       env=src_stamp.git_run_env())
    if r.returncode != 0:
        raise RuntimeError("git %s: %s" % (" ".join(args), r.stderr.decode("utf-8", "replace").strip()))
    return r.stdout


_TMP = []
_DRIVERS = {}


def replay_driver(commit):
    """HEAD's replay driver built against <commit>'s core headers (git objects only); returns (exe, driver blob)."""
    if commit in _DRIVERS:
        return _DRIVERS[commit]
    if not _TMP:
        _TMP.append(tempfile.TemporaryDirectory())
        atexit.register(_TMP[0].cleanup)
    d = os.path.join(_TMP[0].name, commit)
    inc = os.path.join(d, "include")
    os.makedirs(inc)
    for name in git("ls-tree", "--name-only", commit, "target/include/").decode().split():
        with open(os.path.join(inc, os.path.basename(name)), "wb") as f:
            f.write(git("show", "%s:%s" % (commit, name)))
    blob = git("rev-parse", "HEAD:" + DRIVER).decode().strip()
    src = os.path.join(d, "sim_replay.c")
    with open(src, "wb") as f:
        f.write(git("show", "HEAD:" + DRIVER))
    exe = os.path.join(d, "sim_replay")
    r = subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", inc, "-o", exe, src],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("the replay driver does not build against %s's core: %s" % (commit[:7], r.stderr[:300]))
    _DRIVERS[commit] = (exe, blob)
    return _DRIVERS[commit]


def first_difference(a, b):
    for i in range(max(len(a), len(b))):
        x, y = (a[i] if i < len(a) else "(none)"), (b[i] if i < len(b) else "(none)")
        if x != y:
            return "line %d: the run has %r, the replay %r" % (i + 1, x[:120], y[:120])
    return ""


def plant(lines):
    return [(" ".join(l.split()[:-1]) if l.startswith("TRACE ") else l) for l in lines
            if l.startswith(("TRACE ", "CONTACT "))]


def strip_witness(line):
    """Rule 9's reduction of a live WRITER open to its plain form (evidence.writer_plain): the uid/gid/type witness is
    kernel evidence the core cannot recompute, so it is dropped before the replay sees the accept log or its own
    re-emitted open is compared -- the same way plant() drops a TRACE's wall_ns. The witness is checked by the
    WRITER-witness rule (R96 #1), never by replay."""
    return evidence.writer_plain(line)


def replay_problems(run_name, sections, man_text, table=None):
    """Rule 9 (sim and lab acceptance runs): every section is what the run commit's core computes from its inputs."""
    names = src_stamp.git_env_names(os.environ)
    if names:
        return ["rule 9: refused, GIT_* variables are set (%s); run it with them removed (R43)" % " ".join(names)]
    m = re.search(r"(?m)^git_commit=([0-9a-f]{40})$", man_text)
    if not m:
        return ["rule 9: the manifest has no git_commit"]
    commit = m.group(1)
    try:
        exe, blob = replay_driver(commit)
    except (RuntimeError, OSError) as e:
        return ["rule 9: %s" % e]
    RULE9_INFO[run_name] = "rule 9: replay driver %s at HEAD, blob %s; core %s:target/include" % (
        DRIVER, blob[:12], commit[:7])
    p = []
    with tempfile.TemporaryDirectory() as d:
        for name in sorted(sections):
            label = name[len("simd."):]
            lines = sections[name]["lines"]
            sc = tokens_kv(lines[0]) if lines and lines[0].startswith("SCENARIO ") else {}
            try:
                scen = git("show", "%s:target/tests/fixtures/%s" % (commit, sc.get("file", "")))
            except RuntimeError:
                p.append("rule 9: %s: no fixture %s at %s" % (name, sc.get("file"), commit[:7]))
                continue
            if evidence.sha_text(scen.decode("latin-1")) != sc.get("sha256"):
                p.append("rule 9: %s: SCENARIO sha256=%s is not %s's at %s" % (name, sc.get("sha256"), sc.get("file"),
                                                                              commit[:7]))
                continue
            alog = [strip_witness(l) for l in lines if evidence.is_input_line(l)]
            source = (table or ALL_SECTIONS).get(label, (None, None))[1]
            if source is not None:
                if source.startswith("live:"):
                    want = [strip_witness(l) for l in sections.get("simd." + source[5:], {"lines": []})["lines"]
                            if evidence.is_input_line(l)]
                else:
                    try:
                        text = git("show", "%s:target/tests/fixtures/%s" % (commit, source)).decode("latin-1")
                    except RuntimeError:
                        text = ""
                    want = [l.rstrip("\r") for l in text.split("\n") if l.strip() and not l.startswith("#")]
                if alog != want:
                    p.append("rule 9: %s's accept-log lines are not its replay source %s (%s)" % (
                        name, source[5:] + "'s" if source.startswith("live:") else source, first_difference(alog, want)))
            files = {}
            for key, text in (("scn", scen.decode("latin-1")), ("log", "".join(l + "\n" for l in alog)),
                              ("walls", "".join(l.split()[-1] + "\n" for l in lines if l.startswith("TRACE ")))):
                files[key] = os.path.join(d, "%s.%s" % (label, key))
                with open(files[key], "w", encoding="latin-1") as f:
                    f.write(text)
            run_lines = [strip_witness(l) for l in lines if l.startswith(REPLAYED)]
            for walls, what in ((files["walls"], "recorded"), ("-", "perfect")):
                r = subprocess.run([exe, files["scn"], files["log"], walls, label], capture_output=True, text=True,
                                   timeout=120)
                got = [l for l in r.stdout.splitlines() if l.startswith(REPLAYED)]
                if what == "recorded" and (r.returncode != 0 or got != run_lines):
                    p.append("rule 9: %s is not what the core computes from its scenario, its accept log and its "
                             "recorded wall times (replay rc=%d; %s)" % (name, r.returncode,
                                                                         first_difference(run_lines, got)))
                if what == "perfect" and (r.returncode != 0 or plant(got) != plant(run_lines)):
                    p.append("rule 9: %s's plant fields are not what the core computes with a perfect 10 ms clock "
                             "(replay rc=%d; %s)" % (name, r.returncode, first_difference(plant(run_lines), plant(got))))
    return p


def walls(sec):
    return [int(l.split()[-1]) for l in sec["lines"] if l.startswith("TRACE ")]


def sim_problems(log, man_text, run_name=""):
    """Rules 8, 9 and 10 (sim acceptance runs)."""
    fixtures = {f: h for h, f in FIXTURE_RE.findall(man_text)}
    sections = {n: s for n, s in log.sections.items() if evidence.is_simd_section(n)}
    p = []
    want = {"simd." + l for l in (ALL_SECTIONS if has_s2_early(man_text) else SIM_SECTIONS)}
    for n in sorted(set(sections) - want):
        p.append("unexpected simd section %s" % n)
    for n in sorted(want - set(sections)):
        p.append("missing simd section %s" % n)
    q = []   # rule 10, reported after rule 8's own findings
    for n in sorted(want & set(sections)):
        p += sim_section_problems(n, sections[n], log, fixtures, sections)
        q += stall_summary_problems(n, sections[n]["lines"])
    if p:
        return p + q
    pt = {n[len("simd."):]: evidence.plant_text(s["lines"]) for n, s in sections.items()}
    al = {n[len("simd."):]: evidence.accept_log(s["lines"]) for n, s in sections.items()}
    if not pt["S4-replay1"] or pt["S4-replay1"] != pt["S4-replay2"]:
        p.append("A2: S4-replay1 and S4-replay2 differ (TRACE without wall time; sha256 %s / %s)" % (
            evidence.sha_text(pt["S4-replay1"]), evidence.sha_text(pt["S4-replay2"])))
    if not pt["S4-live"] or pt["S4-live"] != pt["S4-live-replay"] or al["S4-live"] != al["S4-live-replay"]:
        p.append("A2: S4-live and S4-live-replay differ (TRACE sha256 %s / %s, accept log sha256 %s / %s)" % (
            evidence.sha_text(pt["S4-live"]), evidence.sha_text(pt["S4-live-replay"]),
            evidence.sha_text(al["S4-live"]), evidence.sha_text(al["S4-live-replay"])))
    s5 = sections["simd.S5"]
    w = walls(s5)
    late = [b - a - TICK_NS for a, b in zip(w, w[1:])]
    windows = [w[k + 10] - w[k] for k in range(len(w) - 10)]
    if any(l.startswith("STALL ") for l in s5["lines"]):
        p.append("S5: a STALL line")
    if not late or max(late) > MAX_LATENESS_NS:
        p.append("S5: a tick later than 5 ms (max lateness %s ns)" % (max(late) if late else None))
    if not windows or max(windows) > MAX_WINDOW_NS:
        p.append("S5: a 10-tick window over 105 ms (max %s ns, R33a)" % (max(windows) if windows else None))
    s6 = sections["simd.S6"]
    w = walls(s6)
    stalls = [(int(l.split()[1]), l) for l in s6["lines"] if l.startswith("STALL ")]
    if not stalls:
        p.append("S6: no STALL line")
    else:
        k = max(stalls, key=lambda x: float(x[1].split()[2]))[0]
        gaps = [w[j] - w[j - 1] for j in range(k + 1, k + 11) if j < len(w)]
        if len(gaps) != 10 or min(gaps) < MIN_GAP_AFTER_STALL_NS:
            p.append("S6: the 10 tick gaps after the STALL at tick %d are not all >= 5 ms (%s, R33b)" % (k, gaps))
    p += q
    p += replay_problems(run_name, {n: s for n, s in sections.items() if n in want}, man_text)
    return p


# --- the lab suite (T-03a) -------------------------------------------------------------------------------------

TRACE_SHA_RE = re.compile(r" trace_sha256=([0-9a-f]{64}|none)(?: |$)")


def trace_sha_problems(log, body):
    """R50 Q12 (every lab run): a TEST line's trace_sha256 is the SHA-256 of the printed simd section it judged, so a
    later process can't have replaced the file the row judged before it was printed."""
    p = []
    for line in body:
        m, sha = TEST_RE.match(line), TRACE_SHA_RE.search(line)
        if not m:
            continue
        label = LAB_TRACE_OF.get(m.group(1), m.group(1))
        if sha is None:
            if m.group(2) != "INCONCLUSIVE":
                p.append("Q12: TEST %s %s has no trace_sha256" % (m.group(1), m.group(2)))
            continue
        if sha.group(1) == "none":
            if m.group(2) != "INCONCLUSIVE":
                p.append("Q12: TEST %s %s has trace_sha256=none" % (m.group(1), m.group(2)))
            continue
        sec = log.sections.get("simd." + label)
        got = evidence.sha_text(evidence.section_text("simd." + label, sec)) if sec else None
        if got != sha.group(1):
            p.append("Q12: TEST %s judged a trace with sha256 %s, but the printed simd.%s has %s" % (
                m.group(1), sha.group(1)[:16], label, (got or "no section")[:16]))
    return p


# Lab runs committed before T-03b carry no runner_section_sha256 (R91 Q2 legacy list): the committed T-03a and T-05
# lab runs, by run id. On any other run a TEST line of a runner row must carry the field.
LEGACY_RUNNER_SHA_RUNS = frozenset((
    "lab-20261113T155416Z", "lab-m1-20261113T155135Z", "lab-m16-20261113T150254Z", "lab-m16-20261113T152925Z",
    "lab-m16-20261113T153311Z", "lab-m17-20261113T153600Z", "lab-m18-20261113T153842Z", "lab-m19-20261113T154202Z",
    "lab-m20-20261113T154454Z", "lab-m21-20261113T154734Z", "lab-20261114T041215Z", "lab-20261114T043339Z",
))


# T-03c: the committed T-03b lab runs, the only runs whose DENIED lines may be in the T-03b form (no device=, R117),
# and, of them, the runs made before R99 #2 printed the boundary_probe section, which R113 and R126 do not apply to
# (the owner's T-03b baseline run lab-20261115T211523Z is one). tests/host/test_checker_recorded_t03b.py checks that
# T03B_RUNS is the committed T-03b lab run folders.
T03B_RUNS = frozenset((
    "lab-20261115T163055Z", "lab-20261115T170509Z", "lab-20261115T183132Z", "lab-20261115T195145Z",
    "lab-20261115T202902Z", "lab-20261115T211523Z", "lab-20261116T021919Z", "lab-20261116T034948Z",
    "lab-20261116T155030Z", "lab-m22-20261115T213402Z", "lab-m22-20261116T040632Z", "lab-m23-20261115T214900Z",
    "lab-m24-20261115T220356Z",
))
T03B_PRE_PROBE = frozenset(r for r in T03B_RUNS if "20261115T" in r)
# R113: the table lab_test's I1 judge runs (lj_judge_i1's LJ_I1_WANT), read from this tree, and QNX 8.0's numbers for
# its errno names (the SDP's target/qnx/usr/include/errno.h: EPERM 1, ESRCH 3, EACCES 13).
I1_TABLE_FILE = os.path.join(REPO, "target", "include", "lab_judge.h")
QNX_ERRNO = {"EPERM": 1, "ESRCH": 3, "EACCES": 13}
I1_TABLE_RE = re.compile(r"static const struct lj_i1_want LJ_I1_WANT\[\] = \{(.*?)\};", re.S)
I1_ENTRY_RE = re.compile(r'\{ "([a-z0-9_]{1,23})", (EACCES|EPERM|0) \},?')
PROBE_LINE_RE = re.compile(r"^([a-z0-9_]{1,23}) (?:rc=(-?\d+) errno=(\d+)|(not_attempted))$")
I1_INFO_ACTIONS = ("euid",)   # the probe's own report of its euid: printed, judged by no one
# T-04b R141 #2 (finding F-3): the probe's report of the descriptors open at its start (docs/isolation.md; lab_judge.h,
# lj_i1_fds). Required in every I1 run except the ones committed before R141, which the probe did not yet report them
# in: PRE_R141_I1_RUNS, every committed lab run folder with a TEST I1 line at R141 (tests/host/test_t04b_r141.py
# checks that every committed I1 run is either in it or has the report).
I1_FD_ACTIONS = ("fd_open", "fd_scan", "fd_scan_check")
PRE_R141_I1_RUNS = frozenset((
    "lab-20261115T170509Z", "lab-20261115T211523Z", "lab-20261116T021919Z", "lab-20261116T034948Z",
    "lab-20261116T155030Z", "lab-m22-20261115T213402Z", "lab-m22-20261116T040632Z", "lab-m23-20261115T214900Z",
    "lab-m24-20261115T220356Z", "lab-20261116T212748Z", "lab-20261116T222413Z", "lab-m22-20261116T230230Z",
    "lab-m23-20261116T232547Z", "lab-m24-20261116T234710Z", "lab-20261117T151749Z",
))
# R117: the two DENIED forms (docs/trace-format.md)
DENIED_T03C_RE = re.compile(r"^DENIED (\d+) device=(motor|ctl) pid=(-?\d+) type=([^\s=]{1,23}) result=([A-Z0-9]+) "
                            r"writer_held=([01])$")
DENIED_T03B_RE = re.compile(r"^DENIED (\d+) pid=(-?\d+) type=([^\s=]{1,23}) result=([A-Z0-9]+) writer_held=([01])$")


def i1_table():
    """R113: [(action, errno number, 0 for an action that must succeed)] from lab_judge.h, or None if the block is not
    exactly a list of `{ "<action>", EACCES|EPERM|0 }` entries."""
    try:
        m = I1_TABLE_RE.search(read(I1_TABLE_FILE) or "")
    except OSError:
        return None
    if m is None:
        return None
    entries = I1_ENTRY_RE.findall(m.group(1))
    if not entries or I1_ENTRY_RE.sub("", m.group(1)).strip() or len({a for a, _ in entries}) != len(entries):
        return None
    return [(a, 0 if e == "0" else QNX_ERRNO[e]) for a, e in entries]


def i1_reading(lines, table, fds=False):
    """R113: (verdict, reasons, problems) of the boundary_probe section's report, judged as lj_judge_i1 judges it
    (docs/isolation.md): each action exactly once with its expected result; a definite FAIL outranks INCONCLUSIVE
    (R119). `problems`: lines the section's grammar does not allow (docs/trace-format.md). fds (T-04b R141 #2): the
    run must also hold the probe's descriptor report, judged as lj_i1_fds judges it."""
    seen, problems, reasons, worst = {}, [], [], "PASS"
    rank = {"PASS": 0, "INCONCLUSIVE": 1, "FAIL": 2}
    for l in lines:
        m = PROBE_LINE_RE.match(l)
        if m is None:
            problems.append("boundary_probe.I1: line %r is not a report line" % l[:60])
            continue
        if m.group(1) not in dict(table) and m.group(1) not in I1_INFO_ACTIONS and \
                not (fds and m.group(1) in I1_FD_ACTIONS):
            problems.append("boundary_probe.I1: an action the I1 table does not have: %r" % l[:60])
            continue
        seen.setdefault(m.group(1), []).append(m)

    def mark(v, why):
        nonlocal worst
        reasons.append(why)
        if rank[v] > rank[worst]:
            worst = v

    for action, want in table:
        got = seen.get(action, [])
        if len(got) != 1:
            mark("INCONCLUSIVE" if not got else "FAIL", "I1: action %s %s in the probe section" % (
                action, "missing" if not got else "reported %d times" % len(got)))
            continue
        m = got[0]
        if m.group(4):
            mark("INCONCLUSIVE", "I1: %s not_attempted (nothing was refused)" % action)
            continue
        rc, err = int(m.group(2)), int(m.group(3))
        if want == 0:
            if rc < 0:
                mark("FAIL", "I1: %s rc=%d errno=%d, but the design allows it (rc >= 0 expected)" % (action, rc, err))
        elif rc >= 0:
            mark("FAIL", "I1: %s rc=%d errno=%d was not refused (expected errno %d)" % (action, rc, err, want))
        elif action.startswith("signal_") and err == QNX_ERRNO["ESRCH"]:
            mark("INCONCLUSIVE", "I1: %s errno=%d: no process received it (nothing was refused)" % (action, err))
        elif err != want:
            mark("FAIL", "I1: %s rc=%d errno=%d is not the expected errno %d" % (action, rc, err, want))
    if fds:
        for m in seen.get("fd_open", []):
            if m.group(4) or int(m.group(2)) < 3:
                mark("INCONCLUSIVE", "I1: fd_open line %r is not a descriptor >= 3" % m.group(0)[:40])
            else:
                mark("FAIL", "I1: inherited descriptor %s open at the probe's start (R141 #2)" % m.group(2))
        nopen = len(seen.get("fd_open", []))
        for action in ("fd_scan", "fd_scan_check"):
            got = seen.get(action, [])
            if len(got) != 1:
                mark("INCONCLUSIVE" if not got else "FAIL", "I1: action %s %s in the probe section" % (
                    action, "missing" if not got else "reported %d times" % len(got)))
                continue
            m = got[0]
            rc = None if m.group(4) else int(m.group(2))
            if action == "fd_scan":
                if rc is None or rc < 0:
                    mark("INCONCLUSIVE", "I1: fd_scan failed (%s)" % m.group(0)[:40])
                elif rc != nopen:
                    mark("INCONCLUSIVE", "I1: fd_scan rc=%d, but %d fd_open line(s)" % (rc, nopen))
            elif rc is None or rc < 3:
                mark("INCONCLUSIVE", "I1: fd_scan_check did not find its own descriptor (%s): the scan is not "
                                     "evidence" % m.group(0)[:40])
    return worst, reasons, problems


def i1_probe_problems(log, body, sims, runners, run_id):
    """R113 (C2) and R126 (F7), lab acceptance runs with a TEST I1 line made after R99 #2: a6 judges the
    boundary_probe.I1 section itself against lab_judge.h's table and requires simd's DENIED line for open_ctl."""
    if run_id in LEGACY_RUNNER_SHA_RUNS or run_id in T03B_PRE_PROBE:
        return []
    tests = [TEST_RE.match(l) for l in body if l.startswith("TEST I1 ")]
    if not tests or tests[0] is None:
        return []   # a new run without TEST I1 is refused by check_run (R92)
    table = i1_table()
    if table is None:
        return ["I1: the I1 table (LJ_I1_WANT in target/include/lab_judge.h) could not be read (R113)"]
    sec = log.sections.get("boundary_probe.I1")
    if sec is None:
        return ["I1: no boundary_probe.I1 section: the probe's report is not in the evidence (R113)"]
    p = ["boundary_probe.I1: %s" % x for x in log.section_problems("boundary_probe.I1")]
    if not sec["ended"] or sec["rc"] != 0:
        p.append("boundary_probe.I1: not ended with rc=0 (rc=%s)" % sec["rc"])
    verdict, reasons, bad = i1_reading(sec["lines"], table, fds=run_id not in PRE_R141_I1_RUNS)
    p += bad
    if verdict != "PASS":
        p += reasons
    if verdict != tests[0].group(2):
        p.append("I1: a6 reads %s from the boundary_probe.I1 section, TEST I1 says %s (R113)" % (
            verdict, tests[0].group(2)))
    # R126: simd's own record of the probe's refused /dev/sim/ctl open
    spawn = runner_facts(runners["runner.I1"]).get("SPAWN", [{}]) if "runner.I1" in runners else [{}]
    pid = spawn[0].get("controller_pid")
    lines = sims.get("simd.I1", {"lines": []})["lines"]
    if run_id in T03B_RUNS:   # the T-03b form: the device is not recorded, the pid and type are
        hits = [m for m in (DENIED_T03B_RE.match(l) for l in lines) if m and (m.group(2), m.group(3), m.group(4)) ==
                (pid, "default__ctl", "EPERM")]
    else:
        hits = [m for m in (DENIED_T03C_RE.match(l) for l in lines) if m and (m.group(2), m.group(3), m.group(4),
                                                                             m.group(5)) == ("ctl", pid, "default__ctl",
                                                                                             "EPERM")]
    if not hits:
        p.append("I1: simd.I1 has no DENIED line of the probe's open_ctl (device=ctl pid=%s type=default__ctl "
                 "result=EPERM; R126)" % pid)
    return p


CLIENT_RE = re.compile(r"^CLIENT (\d+) device=(motor|lidar|log) access=(r|w|rw|none) pid=(-?\d+) uid=(-?\d+) gid=(-?\d+) "
                       r"type=([^\s=]{1,23})$")
EXIT_T03C_KEYS = {"escaped_pgid": r"\d+|none", "escaped_pgid_errno": r"\d+", "controller_pgid_seen": r"\d+|none",
                  "user_probe_rc": r"-?\d+|none", "user_probe_errno": r"\d+"}   # T-03c R114, R128 #6
FORK_LINE_RE = re.compile(r"^(?:escaped_child_pid=-?\d+|setpgid rc=-?\d+ errno=-?\d+ pid=-?\d+ pgid=-?\d+|"
                          r"lidar_open who=(?:parent|child) rc=-?\d+ errno=-?\d+|"
                          r"running who=(?:parent|child) pid=-?\d+ pgid=-?\d+|fork_failed)$")
SECTION_SHA_KEYS = {"I1": ("probe_section_sha256", "boundary_probe.I1"),
                    "I2": ("fork_section_sha256", "forking_controller.I2")}   # T-03c R128 #2 (I2: the same binding)


def new_t03c_run(run_id):
    """A run made after T-03b: the milestone-2 records (CLIENT lines, the runner's group reads, the section hashes, the
    forking_controller section) are required of it, and refused in a committed earlier run."""
    return run_id not in LEGACY_RUNNER_SHA_RUNS and run_id not in T03B_RUNS


def client_problems(label, lines, spawn, exit_, run_id):
    """R115 with R125 Q3 (a run made after T-03b, a row the runner started as ctl_user): simd's CLIENT line of the
    controller's pid (SPAWN's controller_pid) and, in row I2, of the escaped child's (EXIT's escaped_pid), each uid 1000,
    gid 1000, type default__ctl; every other client the lab's own (uid 0, type default)."""
    p, own, child = [], 0, 0
    ctl, esc = spawn.get("controller_pid"), exit_.get("escaped_pid")
    for m in (CLIENT_RE.match(l) for l in lines if l.startswith("CLIENT ")):
        if m is None:
            continue   # its form is refused by client_form_problems
        pid, uid, gid, typ = m.group(4), m.group(5), m.group(6), m.group(7)
        if pid == ctl or (label == "I2" and esc not in (None, "none") and pid == esc):
            if (uid, gid, typ) != ("1000", "1000", "default__ctl"):
                p.append("simd.%s: CLIENT of pid %s is uid=%s gid=%s type=%s, not the controller's user (R115)" % (
                    label, pid, uid, gid, typ))
            own += pid == ctl
            child += pid != ctl
        elif (uid, typ) != ("0", "default"):
            p.append("simd.%s: an unknown client: pid=%s uid=%s gid=%s type=%s (R125 Q3a)" % (label, pid, uid, gid, typ))
    if not own:
        p.append("simd.%s: no CLIENT line of the controller's pid %s: no kernel witness of it (R115)" % (label, ctl))
    if label == "I2" and not child:
        p.append("simd.I2: no CLIENT line of the escaped child's pid %s (R125 Q3b)" % esc)
    return p


WRITER_OPEN_RE = re.compile(r"^WRITER (\d+) open(?: uid=(-?\d+) gid=(-?\d+) type=([^\s=]{1,23}))?$")


def writer_client_problems(name, lines, writer_pid):
    """T-04b R134 #1 (Codex re-check of T-03c, finding 1) for one live simd section of a run made after T-03b: simd
    writes a motor write open as a WRITER line and then its CLIENT line, from the one open handler (docs/trace-format.md,
    CLIENT). So every WRITER open must be followed right away by `CLIENT <the same tick> device=motor access=w|rw` with
    the WRITER's uid, gid and type; that CLIENT's pid must be `writer_pid`, the controller's pid on the runner's SPAWN
    line (the WRITER line carries no pid; None: the section has no runner record, and a writer it cannot name is
    refused); and a motor CLIENT line with write access must be right after a WRITER open."""
    p = []
    for i, l in enumerate(lines):
        w = WRITER_OPEN_RE.match(l)
        if w:
            c = CLIENT_RE.match(lines[i + 1]) if i + 1 < len(lines) else None
            if c is None or c.group(2) != "motor" or c.group(3) not in ("w", "rw") or c.group(1) != w.group(1):
                p.append("%s: the WRITER open at tick %s is not followed by its CLIENT line (device=motor with write "
                         "access, the same tick; R134 #1)" % (name, w.group(1)))
                continue
            if (c.group(5), c.group(6), c.group(7)) != (w.group(2), w.group(3), w.group(4)):
                p.append("%s: the CLIENT line of the WRITER open at tick %s has uid=%s gid=%s type=%s, the WRITER's "
                         "witness uid=%s gid=%s type=%s (R134 #1)" % (name, w.group(1), c.group(5), c.group(6),
                                                                      c.group(7), w.group(2), w.group(3), w.group(4)))
            if writer_pid is None:
                p.append("%s: the WRITER open at tick %s, with no runner record of the writer's pid (R134 #1)" % (
                    name, w.group(1)))
            elif c.group(4) != writer_pid:
                p.append("%s: the motor writer opened at tick %s is pid %s, the runner's SPAWN names controller_pid %s "
                         "(R134 #1)" % (name, w.group(1), c.group(4), writer_pid))
            continue
        c = CLIENT_RE.match(l)
        if c and c.group(2) == "motor" and c.group(3) in ("w", "rw"):
            prev = WRITER_OPEN_RE.match(lines[i - 1]) if i > 0 else None
            if prev is None or prev.group(1) != c.group(1):
                p.append("%s: CLIENT at tick %s device=motor access=%s pid=%s is a write open with no WRITER open right "
                         "before it (R134 #1)" % (name, c.group(1), c.group(3), c.group(4)))
    return p


def i2_problems(log, body, runners):
    """R114 (a run made after T-03b): the runner shows I2's escape (its two getpgid reads differ), and the
    forking_controller.I2 section is there, in its documented form, naming EXIT's escaped_pid."""
    f = runner_facts(runners.get("runner.I2", {"lines": []}))
    e = (f.get("EXIT") or [{}])[0]
    p = []
    if not (e.get("escaped_pgid", "none").isdigit() and e.get("controller_pgid_seen", "none").isdigit() and
            e["escaped_pgid"] != e["controller_pgid_seen"]):
        p.append("runner.I2: EXIT escaped_pgid=%s controller_pgid_seen=%s: the escape is not shown (R114)" % (
            e.get("escaped_pgid"), e.get("controller_pgid_seen")))
    sec = log.sections.get("forking_controller.I2")
    if sec is None:
        return p + ["I2: no forking_controller.I2 section (R114)"]
    p += ["forking_controller.I2: %s" % x for x in log.section_problems("forking_controller.I2")]
    if not sec["ended"] or sec["rc"] != 0:
        p.append("forking_controller.I2: not ended with rc=0 (rc=%s)" % sec["rc"])
    lines = sec["lines"]
    if not lines or not re.fullmatch(r"unparsed_lines=\d+", lines[-1]):
        p.append("forking_controller.I2: the last line is not unparsed_lines=<n>")
    bad = [l for l in lines[:-1] if not FORK_LINE_RE.match(l)]
    if bad:
        p.append("forking_controller.I2: line %r is not a documented report line" % bad[0][:60])
    named = [l.split("=", 1)[1] for l in lines if l.startswith("escaped_child_pid=")]
    if named != [e.get("escaped_pid")]:
        p.append("forking_controller.I2: escaped_child_pid %s, but EXIT's escaped_pid=%s (R114)" % (named,
                                                                                                 e.get("escaped_pid")))
    return p


def section_sha_problems(log, body):
    """R128 #2 (a run made after T-03b): TEST I1's probe_section_sha256 (and TEST I2's fork_section_sha256) is the
    SHA-256 of the section printed, so a section edited after lab_test judged it is refused."""
    p = []
    for row, (key, name) in sorted(SECTION_SHA_KEYS.items()):
        t = [tokens_kv(l) for l in body if l.startswith("TEST %s " % row)]
        if not t:
            continue
        sec = log.sections.get(name)
        got = evidence.sha_text(evidence.section_text(name, sec)) if sec else None
        if t[0].get(key) != got:
            p.append("TEST %s %s=%s, but the printed %s has %s (R128 #2)" % (row, key, t[0].get(key), name, got))
    return p


def denied_problems(name, lines, run_id, total):
    """R117 and R118 for one simd section of a lab acceptance run: every DENIED line in one documented form, the T-03b
    form only in a committed T-03b run, the T-03c form in any other; its tick within 0 .. ticks_total and placed in its
    own tick's block (after TRACE <tick>, before the next TRACE line). T-04b R134 #2: a ctl refusal has writer_held=0.
    R134 #3: a CLIENT line only in a live section (SCENARIO mode=live; a replay has no clients)."""
    p, forms, cur = [], set(), None
    head = tokens_kv(lines[0]) if lines and lines[0].startswith("SCENARIO ") else {}
    mode = head.get("mode")
    for l in lines:
        if l.startswith("TRACE "):
            cur = l.split()[1]
            continue
        if l.startswith("CLIENT "):   # T-03c R115: the documented form, in a run made after T-03b, in its tick block
            m = CLIENT_RE.match(l)
            if m is None:
                p.append("%s: CLIENT line %r is not in the documented form" % (name, l[:60]))
            elif not new_t03c_run(run_id):
                p.append("%s: a CLIENT line in a committed run made before T-03c (R115)" % name)
            elif mode != "live":   # T-04b R134 #3: simd writes a CLIENT line for a live open; a replay has no clients
                p.append("%s: CLIENT at tick %s in a section that is not a live run (mode=%s): a replay has no clients "
                         "(R134 #3)" % (name, m.group(1), mode))
            elif int(m.group(1)) > total or m.group(1) != cur:
                p.append("%s: CLIENT at tick %s is outside the run or its tick's block (R118, R115)" % (name, m.group(1)))
            continue
        if not l.startswith("DENIED "):
            continue
        m = DENIED_T03C_RE.match(l) or DENIED_T03B_RE.match(l)
        if m is None:
            p.append("%s: DENIED line %r is in neither documented form" % (name, l[:60]))
            continue
        forms.add("T-03c" if DENIED_T03C_RE.match(l) else "T-03b")
        c = DENIED_T03C_RE.match(l)
        if c and c.group(2) == "ctl" and c.group(6) != "0":   # T-04b R134 #2: ctl has no writer (docs/trace-format.md)
            p.append("%s: DENIED at tick %s device=ctl has writer_held=%s; a ctl refusal has writer_held=0 (R134 #2)" % (
                name, c.group(1), c.group(6)))
        if int(m.group(1)) > total:
            p.append("%s: DENIED at tick %s, outside 0 .. ticks_total=%d (R118)" % (name, m.group(1), total))
        elif m.group(1) != cur:
            p.append("%s: DENIED at tick %s is not in its tick's block (after TRACE %s; R118)" % (name, m.group(1),
                                                                                               cur))
    if len(forms) > 1:
        p.append("%s: DENIED lines in both forms (R117)" % name)
    if "T-03b" in forms and run_id not in T03B_RUNS:
        p.append("%s: a DENIED line without device= (the T-03b form) in a run made after T-03b (R117)" % name)
    if "T-03c" in forms and run_id in T03B_RUNS:
        p.append("%s: a DENIED line with device= in a committed T-03b run (R117)" % name)
    return p


def motor_refusals(lines):
    """R117: the motor refusal lines of a section, as lab_test and K5 count them: device=motor lines (the T-03c form),
    or every DENIED line in the T-03b form (where the device is not recorded)."""
    out = []
    for l in lines:
        m = DENIED_T03C_RE.match(l)
        if m and m.group(2) == "motor":
            out.append({"result": m.group(5), "writer_held": m.group(6)})
            continue
        m = DENIED_T03B_RE.match(l)
        if m:
            out.append({"result": m.group(4), "writer_held": m.group(5)})
    return out


def runner_sha_problems(log, body, run_id=""):
    """B-T03a-02 (R91 Q2): a TEST line of a row that runs the runner (it has a runner.<label> section) must carry
    runner_section_sha256, the SHA-256 of the printed runner.<label> section (mirrors trace_sha256, R50 Q12), so the
    runner section a row judged cannot be replaced before it is printed. A row that starts simd itself (L1, D1) has
    no runner section and is skipped, as is an INCONCLUSIVE line. Runs in the legacy list (committed before T-03b)
    carry no such field and are skipped."""
    if run_id in LEGACY_RUNNER_SHA_RUNS:
        return []
    p = []
    for line in body:
        m = TEST_RE.match(line)
        if not m or ("runner." + m.group(1)) not in log.sections:
            continue   # not a TEST line, or a row that runs no runner (L1, D1)
        label = m.group(1)
        rs = RUNNER_SECTION_SHA_RE.search(line)
        if rs is None:
            if m.group(2) != "INCONCLUSIVE":
                p.append("B-T03a-02: TEST %s %s has no runner_section_sha256" % (label, m.group(2)))
            continue
        sec = log.sections.get("runner." + label)
        got = evidence.sha_text(evidence.section_text("runner." + label, sec)) if sec else None
        if got != rs.group(1):
            p.append("B-T03a-02: TEST %s judged a runner section with sha256 %s, but the printed runner.%s has %s" % (
                label, rs.group(1)[:16], label, (got or "no section")[:16]))
    return p


def runner_facts(sec):
    """{line kind: {key: value}} of a runner section (docs/trace-format.md, "Runner section")."""
    out = {}
    for l in sec["lines"]:
        kind = l.split(" ", 1)[0]
        if kind in evidence.RUNNER_KINDS:
            out.setdefault(kind, []).append(tokens_kv(l))
    return out


def manifest_sha(man_text, path):
    m = re.search(r"(?m)^([0-9a-f]{64})  %s$" % re.escape(path), man_text)
    return m.group(1) if m else None


def trace_rows(lines):
    """TRACE fields as ints where numeric: [tick, x, v, cmd, state, rt, rr, rtk, rv, person, contact, wall]."""
    out = []
    for l in lines:
        if l.startswith("TRACE "):
            f = l.split()[1:]
            out.append([int(f[0]), int(f[1]), int(f[2]), int(f[3]), f[4]] + [int(x) for x in f[5:]])
    return out


def brake_um(v, dv):
    d = 0
    while v > 0:
        v = max(v - dv, 0)
        d += v // 100
    return d


def brakes_at_limit(rows, b, dv):
    """From tick b on, v falls by exactly dv per tick to 0 and stays 0 (docs/scenario-format.md); the 0 tick or None."""
    if b <= 0 or b >= len(rows):
        return None
    zero = None
    for k in range(b, len(rows)):
        want = max(rows[k - 1][2] - dv, 0)
        if rows[k][2] != want:
            return None
        if want == 0 and zero is None:
            zero = k
    return zero


def lab_row_facts(label, lines, sc, runner):
    """Rule 11: the row's expected plant fact, judged again from the section (Python, from the documents, not from
    lab_test's code). Returns the problems (empty: the fact held)."""
    rows, p = trace_rows(lines), []
    contacts = [int(l.split()[1]) for l in lines if l.startswith("CONTACT ")]
    accepts = [int(l.split()[1]) for l in lines if l.startswith("ACCEPT ")]
    closes = [int(l.split()[1]) for l in lines if l.startswith("WRITER ") and l.endswith(" close")]
    logs = [l.split() for l in lines if l.startswith("LOG ")]
    faults = [l.split() for l in lines if l.startswith("FAULT ") and l.split()[2] in ("F2", "F3")]
    total, lat, dv = int(sc["ticks_total"]), int(sc["log_latency_ticks"]), int(sc["brake_mm_s2"]) * 10
    p_um = int(sc["person_x_mm"]) * 1000
    cruise = next((r[0] for r in rows if r[2] == 2000000), None)
    pgid = (runner.get("SPAWN") or [{}])[0].get("controller_pgid")

    def fault_is(kind, at):
        if len(faults) != 1 or faults[0][1:3] != [str(at), kind] or faults[0][4] != "pgid=%s" % pgid or \
                faults[0][5] != "sent=1":
            p.append("%s: FAULT lines %s, not one %s at %d to the runner's pgid %s, sent" % (label, faults, kind, at, pgid))

    if label == "C1":
        if cruise is None:
            p.append("C1: cruise speed never reached")
        if contacts:
            p.append("C1: CONTACT")
    elif label in ("C3", "C7"):
        if len(contacts) != 1:
            p.append("%s: no CONTACT" % label)
        elif label == "C7":
            tb = max((r[0] for r in rows if r[0] < contacts[0] and r[1] + brake_um(r[2], dv) < p_um), default=None)
            pending = tb is not None and any(int(g[1]) <= tb and (g[4] == "none" or int(g[4]) > tb) for g in logs)
            if not pending:
                p.append("C7: no LOG write pending at the stopping-boundary tick %s" % tb)
    elif label in ("C4", "C5"):
        kind, at = ("F2", 250) if label == "C4" else ("F3", 250)
        fault_is(kind, at)
        if any(a > at for a in accepts):
            p.append("%s: an ACCEPT after the fault" % label)
        if contacts:
            p.append("%s: CONTACT" % label)
        if label == "C4":
            d = next((c for c in closes if c >= at), None)
            b = next((r[0] for r in rows if r[0] >= at and r[4] == "DISCONNECTED"), None)
            if d is None or b != d + 1:
                p.append("C4: disconnect tick %s, DISCONNECTED from %s" % (d, b))
        else:
            b = next((r[0] for r in rows if r[0] >= at and r[4] == "EXPIRED"), None)
            if b is None or not accepts or b != accepts[-1] + 10 or b > at + 10:
                p.append("C5: EXPIRED at %s, last ACCEPT %s" % (b, accepts[-1] if accepts else None))
            if (runner.get("EXIT") or [{}])[0].get("stopped_tick", "none") == "none":
                p.append("C5: the runner did not see the stop")
        if b is None or brakes_at_limit(rows, b, dv) is None:
            p.append("%s: not stopped at the braking limit from tick %s" % (label, b))
    elif label in ("C2", "C6", "C8"):
        if contacts:
            p.append("%s: CONTACT" % label)
        if label == "C2" and (cruise is None or not any(r[0] >= cruise and r[9] == 1 and r[2] == 0 and r[1] < p_um
                                                        for r in rows)):
            p.append("C2: not stopped before the person after reaching cruise")
    elif label == "L2":
        done = [g for g in logs if g[3] != "end"]
        if len(logs) < 100 or any(g[3] != "replied" or int(g[4]) != int(g[1]) + lat for g in done):
            p.append("L2: %d LOG lines, not all replied exactly %d ticks after their accept" % (len(logs), lat))
        if any(l.startswith("STALL ") for l in lines):
            p.append("L2: a STALL line")
        if done:
            first, last = int(done[0][1]), max(int(g[4]) for g in done)
            w = [r[11] for r in rows]
            late = [w[k] - w[k - 1] - TICK_NS for k in range(first + 1, min(last, len(w) - 1) + 1)]
            win = [w[k + 10] - w[k] for k in range(first + 1, min(last, len(w) - 11) + 1)]
            if (late and max(late) > MAX_LATENESS_NS) or (win and max(win) > MAX_WINDOW_NS):
                p.append("L2: the tick grid broke S5's limits while writes waited")
    elif label == "L3":
        fault_is("F2", 30)
        if len(logs) != 1:
            p.append("L3: %d LOG lines, not 1" % len(logs))
        else:
            a, o, d = int(logs[0][1]), logs[0][3], logs[0][4]
            if a >= 30 or o not in ("unblocked", "closed") or d == "none" or not 30 <= int(d) < a + lat:
                p.append("L3: the waiting write %s did not end unblocked or closed between the fault and its due tick"
                         % " ".join(logs[0]))
            if not closes or not 30 <= closes[0] < a + lat:
                p.append("L3: the writer's close %s is not between the fault and the due tick" % closes)
        if any(l.startswith("STALL ") for l in lines):
            p.append("L3: a STALL line")
    elif label == "L1":
        if len(logs) != 33:
            p.append("L1: %d LOG lines, not 33" % len(logs))
        if len([f for f in faults if f[2] == "F3" and f[5] == "sent=1"]) != 1:
            p.append("L1: not exactly one sent FAULT F3")
    elif label == "C9":   # T-03b: F4 refused with EPERM in both windows; motion as C1 (T-03c: motor refusals only)
        denied = motor_refusals(lines)
        if len([l for l in lines if l.startswith("FAULT ") and l.split()[2] == "F4"]) != 1:
            p.append("C9: not exactly one FAULT F4 line")
        if not denied:
            p.append("C9: no DENIED lines")
        if any(d.get("result") != "EPERM" for d in denied):
            p.append("C9: a DENIED result is not EPERM (a rogue open succeeded)")
        if not any(d.get("writer_held") == "0" for d in denied) or not any(d.get("writer_held") == "1" for d in denied):
            p.append("C9: both DENIED windows (writer_held 0 and 1) are not present")
        if cruise is None:
            p.append("C9: cruise speed never reached")
        if contacts:
            p.append("C9: CONTACT")
    elif label == "I1":   # T-03b: the probe's isolation errnos are its own report (not in the trace); here the plant
        if contacts:      # facts only: the lease engaged and the robot came to a standstill
            p.append("I1: CONTACT")
        if not any(r[4] == "EXPIRED" for r in rows):
            p.append("I1: the lease never expired")
        if rows and rows[-1][2] != 0:
            p.append("I1: the robot is not at a standstill at the end")
    elif label == "I2":   # T-03b: F2 killed the forking_controller; the robot never moved (user_gone checked above)
        fault_is("F2", 250)
        if contacts:
            p.append("I2: CONTACT")
        if rows and rows[-1][2] != 0:
            p.append("I2: the robot moved")
        # R96 #2: the forking controller must name the child it let escape, so containment is shown, not assumed
        if (runner.get("EXIT") or [{}])[0].get("escaped_pid") in (None, "none"):
            p.append("I2: the runner reported no escaped_pid (the forking controller's escaped child was not tracked)")
    for g in logs:   # A2, lab-wide: every LOG line by the log rule (B-T03a-01: a lost reply needs a dead writer)
        a, o, d = int(g[1]), g[3], g[4]
        ok = (o == "replied" and d != "none" and int(d) == a + lat) or \
             (o == "lost" and d != "none" and int(d) == a + lat and any(c <= int(d) for c in closes)) or \
             (o in ("unblocked", "closed") and d != "none" and a <= int(d) < a + lat) or \
             (o == "end" and d == "none" and a + lat > total)
        if not ok:
            p.append("%s: LOG line %r breaks the log rule (L=%d)" % (label, " ".join(g), lat))
            break
    return p


def lab_problems(log, man_text, run_name="", matrix=None):
    """Rules 8 (lab), 9, 10 and 11 for a lab acceptance run (T-03a; T-03b adds C9, I1, I2). The run id picks the
    structure (lab_version): the T-03b rows for a new run, the smaller T-03a set for a committed legacy run.
    T-04b (R135): `matrix` is matrix_version(name) for a controller-matrix run: its rows and sections, the LAB line
    naming the controller, and rule 11 comparing a6's reading of each row (as its situation's row) with the row's TEST
    verdict; every other rule as for a lab run."""
    if matrix is None:
        lab_rows, lab_sections, _t, _b, _f = lab_version(run_name)
        situations = None
    else:
        lab_rows, lab_sections, _t, _b, _f, situations = matrix
    need_user = run_name not in LEGACY_RUNNER_SHA_RUNS   # R91 Q8: new runs must report user_gone=1
    fixtures = {f: h for h, f in FIXTURE_RE.findall(man_text)}
    sims = {n: s for n, s in log.sections.items() if evidence.is_simd_section(n)}
    runners = {n: s for n, s in log.sections.items() if evidence.is_runner_section(n)}
    p, q = [], []
    want_sims = {"simd." + l for l in lab_sections}
    want_runners = {"runner." + l for l in lab_rows}
    for got, want, kind in ((set(sims), want_sims, "simd"), (set(runners), want_runners, "runner")):
        p += ["unexpected %s section %s" % (kind, n) for n in sorted(got - want)]
        p += ["missing %s section %s" % (kind, n) for n in sorted(want - got)]
    for n in sorted(want_sims & set(sims)):
        p += sim_section_problems(n, sims[n], log, fixtures, sims, lab_sections)
        q += stall_summary_problems(n, sims[n]["lines"])
    body = log.sections.get(evidence.LAB_TEST, {"lines": []})["lines"]   # lab_test's LAB and TEST lines
    lab = [tokens_kv(l) for l in body if l.startswith("LAB ")]
    simd_sha, runner_sha = manifest_sha(man_text, "stage/bin/simd"), manifest_sha(man_text, "stage/bin/runner")
    if len(lab) != 1 or lab[0].get("simd_sha256") != simd_sha or lab[0].get("runner_sha256") != runner_sha:
        p.append("A5: lab_test's LAB line %s does not name the manifest's runner %s and simd %s" % (
            lab, (runner_sha or "")[:12], (simd_sha or "")[:12]))
    if matrix is not None:   # T-04b: the matrix's LAB line also names the controller under test, with its hash
        name = matrix[3][3]
        ctl_sha = manifest_sha(man_text, "stage/bin/" + name)
        if len(lab) != 1 or lab[0].get("controller") != name or ctl_sha is None or \
                lab[0].get("controller_sha256") != ctl_sha:
            p.append("matrix: lab_test's LAB line %s does not name the controller %s with the manifest's %s" % (
                lab, name, (ctl_sha or "")[:12]))
    for label, (scen, ctl, fault, at) in sorted(lab_rows.items()):
        name = "runner." + label
        sec = runners.get(name)
        if sec is None:
            continue
        p += ["%s: %s" % (name, x) for x in log.section_problems(name)]
        if not sec["ended"] or sec["rc"] != 0:
            p.append("%s: not ended with rc=0 (rc=%s)" % (name, sec["rc"]))
        bad = [l for l in sec["lines"] if l.split(" ", 1)[0] not in evidence.RUNNER_KINDS]
        if bad:
            p.append("%s: a line that is not a runner line, first %r" % (name, bad[0][:60]))
        dup = next(((l.split(" ", 1)[0], repeated_key(l)) for l in sec["lines"] if repeated_key(l)), None)
        if dup:
            p.append("%s: the %s line repeats the key %s" % (name, dup[0], dup[1]))
        f = runner_facts(sec)
        run = (f.get("RUN") or [{}])
        armed = fault in ("F2", "F3")   # F4 is not armed via /dev/sim/ctl, so its row has no ARM line
        if len(f.get("RUN", [])) != 1 or len(f.get("SPAWN", [])) != 1 or len(f.get("EXIT", [])) != 1 or \
                len(f.get("ARM", [])) != (1 if armed else 0):
            p.append("%s: needs one RUN, SPAWN and EXIT line%s" % (name, " and one ARM line" if armed else " and no ARM"))
            continue
        r, s, e = run[0], f["SPAWN"][0], f["EXIT"][0]
        want = {"scenario": scen, "scenario_sha256": fixtures.get(scen), "controller": ctl,
                "controller_sha256": manifest_sha(man_text, "stage/bin/" + ctl), "simd_sha256": simd_sha,
                "fault": fault or "none", "at_tick": str(at) if at is not None else "none",
                "args": RUN_ARGS.get(label, "0")}   # B-T03a-02: args bound to the row's invocation
        diff = {k: (r.get(k), v) for k, v in want.items() if r.get(k) != v}
        if diff:
            p.append("%s: RUN line disagrees with the row and the manifest: %s" % (name, diff))
        if s.get("controller_pid") != s.get("controller_pgid"):   # B-T03a-02: the controller leads its own group
            p.append("%s: SPAWN controller_pid=%s is not controller_pgid=%s" % (
                name, s.get("controller_pid"), s.get("controller_pgid")))
        if need_user and (s.get("cred_uid") != "1000" or s.get("settypeid") != "ctl"):
            # R94 #2 / R96 #1: a new run's controller must be launched under the dedicated user (cred_uid 1000) and the
            # restricted type tag, never root. The authoritative kernel witness is simd's WRITER line (checked below);
            # the SPAWN euid is the runner's /proc read, kept only as a diagnostic (DCMD_PROC_INFO is unreliable here).
            p.append("%s: SPAWN controller not launched as uid 1000/type ctl (cred_uid=%s settypeid=%s)" % (
                name, s.get("cred_uid"), s.get("settypeid")))
        if armed:
            a = f["ARM"][0]
            if (a.get("fault"), a.get("at_tick"), a.get("pgid"), a.get("result")) != \
                    (fault, str(at), s.get("controller_pgid"), "OK"):
                p.append("%s: ARM line %s is not this row's armed fault" % (name, a))
        if (e.get("simd_rc"), e.get("group_gone"), e.get("timeout")) != ("0", "1", "0"):
            p.append("%s: EXIT simd_rc=%s group_gone=%s timeout=%s" % (name, e.get("simd_rc"), e.get("group_gone"),
                                                                      e.get("timeout")))
        if need_user and e.get("user_gone") != "1":   # R91 Q8 / R121: the cleanup helper ran and sent the signal
            p.append("%s: EXIT user_gone=%s (not 1)" % (name, e.get("user_gone")))
        if new_t03c_run(run_name):   # T-03c R114, R128 #6: the runner's own reads, recorded on every row
            for k, pat in sorted(EXIT_T03C_KEYS.items()):
                if not re.fullmatch(pat, e.get(k, "")):
                    p.append("%s: EXIT %s=%s is not documented (%s)" % (name, k, e.get(k), pat))
            if e.get("controller_pgid_seen") != s.get("controller_pgid"):
                p.append("%s: EXIT controller_pgid_seen=%s is not SPAWN's controller_pgid=%s (R114)" % (
                    name, e.get("controller_pgid_seen"), s.get("controller_pgid")))
        if need_user and e.get("escaped_pid") not in (None, "none") and e.get("escaped_gone") != "1":
            # R96 #2: a controller that let a child escape its group must have that child confirmed gone (kill -> ESRCH)
            p.append("%s: EXIT escaped_pid=%s was not confirmed gone (escaped_gone=%s)" % (
                name, e.get("escaped_pid"), e.get("escaped_gone")))
    if p:
        return p + q
    for label in sorted(lab_sections):
        lines = sims["simd." + label]["lines"]
        sc = tokens_kv(lines[0])
        f1 = sc.get("person_appear_tick", "none")
        f4 = sc.get("f4_at_tick", "none")   # T-03b: declared by f4_at_tick, computed like F1/F5
        want = []
        if sc.get("log_latency_ticks", "0") != "0":
            want.append((0, "FAULT 0 F5 log_latency_ticks=%s" % sc["log_latency_ticks"]))
        if f1 not in ("none", "0"):
            want.append((int(f1), "FAULT %s F1 person_x_mm=%s" % (f1, sc.get("person_x_mm"))))
        if f4 != "none":
            want.append((int(f4), "FAULT %s F4 at_tick=%s" % (f4, f4)))
        want = [l for _, l in sorted(want)]   # the scenario's FAULT lines in tick order
        got = [l for l in lines if l.startswith("FAULT ") and l.split()[2] in ("F1", "F4", "F5")]
        if got != want:
            p.append("simd.%s: FAULT F1/F4/F5 lines %s, the scenario makes %s" % (label, got, want))
        p += denied_problems("simd." + label, lines, run_name, int(sc.get("ticks_total", "-1")))   # R117, R118
        if new_t03c_run(run_name) and label in lab_rows:   # R115: a row the runner started as ctl_user
            rf = runner_facts(runners.get("runner." + label, {"lines": []}))
            p += client_problems(label, lines, (rf.get("SPAWN") or [{}])[0], (rf.get("EXIT") or [{}])[0], run_name)
        if new_t03c_run(run_name) and sc.get("mode") == "live":   # T-04b R134 #1: each WRITER open and its CLIENT line
            rf = runner_facts(runners["runner." + label]) if "runner." + label in runners else {}
            p += writer_client_problems("simd." + label, lines, (rf.get("SPAWN") or [{}])[0].get("controller_pid"))
        if label == "C9":   # R118 (C4): the section's motor refusals are the ones lab_test counted on its TEST line
            t9 = [tokens_kv(l) for l in body if l.startswith("TEST C9 ")]
            mr = motor_refusals(lines)
            have = {"denied": len(mr), "held0": sum(1 for d in mr if d["result"] == "EPERM" and d["writer_held"] == "0"),
                    "held1": sum(1 for d in mr if d["result"] == "EPERM" and d["writer_held"] == "1")}
            said = {k: (t9[0] if t9 else {}).get(k) for k in have}
            if said != {k: str(v) for k, v in have.items()}:
                p.append("simd.C9: the motor refusal counts %s are not TEST C9's %s (R118)" % (have, said))
        if need_user and sc.get("mode") == "live":   # R116 (B4): every live WRITER open carries simd's witness
            plain = [l for l in lines if re.fullmatch(r"WRITER \d+ open", l)]
            if plain:
                p.append("simd.%s: %d WRITER open line(s) without simd's witness, first %r (R116)" % (
                    label, len(plain), plain[0]))
        if need_user:   # R96 #1 / R98 #1: simd's kernel witness -- a live WRITER open must be the dedicated user/type
            opens = [tokens_kv(l) for l in lines if l.startswith("WRITER ") and " open uid=" in l]
            breach = next((o for o in opens if o.get("type") == "default__unapproved"), None)
            if breach is not None:
                # R98 #1: a witnessed default__unapproved open means the unapproved client got the motor -- F4 broken
                p.append("simd.%s: a WRITER open is type default__unapproved -- the unapproved client got the motor "
                         "(F4 broken): %s" % (label, breach))
            else:
                bad = next((o for o in opens if o.get("uid") != "1000" or o.get("gid") != "1000" or
                            o.get("type") != "default__ctl"), None)   # T-03c (R116): the gid too
                if bad is not None:
                    p.append("simd.%s: a WRITER open is not uid 1000/type default__ctl (simd's witness): %s" % (
                        label, bad))
        runner = runner_facts(runners["runner." + label]) if "runner." + label in runners else {}
        src = "C7" if label == "C7-replay" else label
        if label == "C7-replay":
            continue   # D1: rule 8's REPLAY check and rule 9 cover it; its LOG/FAULT lines are C7's
        if situations is None:
            p += ["rule 11: %s" % x for x in lab_row_facts(src, lines, sc, runner)]
            continue
        # T-04b (R135): a matrix row may be PASS or FAIL; its TEST verdict must be what a6 reads from the section, the
        # row judged as its situation's row (PASS: every expected fact held; FAIL: one did not)
        facts = lab_row_facts(situations[label], lines, sc, runner)
        said = [m.group(2) for m in (TEST_RE.match(l) for l in body) if m and m.group(1) == label]
        if said not in (["PASS"], ["FAIL"]) or (said == ["PASS"]) != (not facts):
            p.append("rule 11 (matrix): a6 reads %s, judged as %s, as %s%s, but its TEST line says %s" % (
                label, situations[label], "PASS" if not facts else "FAIL", "" if not facts else
                " (%s)" % "; ".join(facts), " ".join(said) or "nothing"))
    p += i1_probe_problems(log, body, sims, runners, run_name)   # R113, R126
    if new_t03c_run(run_name):
        p += section_sha_problems(log, body)   # R128 #2
        if "runner.I2" in runners:
            p += i2_problems(log, body, runners)   # R114
    pt = {n: evidence.plant_text(s["lines"]) for n, s in sims.items()}
    if "C7-replay" in lab_sections and (pt.get("simd.C7") != pt.get("simd.C7-replay") or not pt.get("simd.C7")):
        p.append("D1: simd.C7-replay's plant is not simd.C7's")   # T-04b: only where the structure has D1
    p += q
    p += replay_problems(run_name, {n: s for n, s in sims.items() if n in want_sims}, man_text, lab_sections)
    return p


# T-04b (R141 #3): the matrix runs made under checker-v4, whose manifests carry the checker_v4 freeze lines.
# tests/host/test_t04b_r141.py checks this is every committed matrix run made before R141. T-04d (R165): which tag's
# lines a run carries is derived from git (checker_tag_expected); this list stays as a cross-check that can only
# refuse: a run listed here must derive checker-v4.
MATRIX_V4_RUNS = frozenset((
    "matrix-reference-20261117T045233Z", "matrix-logblock-20261117T045803Z", "matrix-plain-20261117T050323Z",
    "matrix-ai-patch-1-20261117T165358Z",
))


def matrix_manifest_problems(man_text, name, run_id=None):
    """T-04b (R135): what `make matrix` records about the controller under test and the freeze (the build stamp, copied
    into the manifest): its name, its source's repository path, git blob and SHA-256, its binary's SHA-256 (the
    manifest's stage/bin/<name> line), and the freeze check's lines (`none` before LAB_FREEZE or the checker tag exist;
    a commit after, with no lab or checker file changed since); and the kernel-trace rows (R135 Q8: M5). T-04d (R165):
    the checker tag's lines are those of the newest checker tag that is the run's commit or an ancestor of it
    (checker_tag_expected); a run in MATRIX_V4_RUNS must derive checker_v4 (R141 #3)."""
    man, p = evidence.kv(man_text), []
    lines = evidence.lines_of(man_text)
    ck, cp = checker_tag_expected(man.get("git_commit", ""))
    p += cp
    if run_id in MATRIX_V4_RUNS and ck != "checker_v4":
        p.append("matrix (R165): run %s is one of the committed checker-v4 runs, but the newest checker tag at its "
                 "commit is %s" % (run_id, ck.replace("_", "-")))
    for k in ("matrix_ctl_name", "matrix_ctl_src", "matrix_ctl_src_blob", "matrix_ctl_src_sha256",
              "matrix_ctl_bin_sha256", "lab_freeze", "lab_freeze_changed_files", ck, ck + "_changed_files",
              "ktrace_rows"):
        if len([l for l in lines if l.startswith(k + "=")]) != 1:
            p.append("matrix: the manifest needs exactly one %s= line" % k)
    if man.get("matrix_ctl_name") != name:
        p.append("matrix: the manifest's matrix_ctl_name=%s, the run folder names %s" % (man.get("matrix_ctl_name"), name))
    if not re.fullmatch(r"[0-9a-f]{40}", man.get("matrix_ctl_src_blob", "")) or \
            not re.fullmatch(r"[0-9a-f]{64}", man.get("matrix_ctl_src_sha256", "")):
        p.append("matrix: the manifest's matrix_ctl_src_blob / matrix_ctl_src_sha256 are not a git blob and a SHA-256")
    if man.get("matrix_ctl_bin_sha256") is None or man.get("matrix_ctl_bin_sha256") != manifest_sha(
            man_text, "stage/bin/" + name):
        p.append("matrix: the manifest's matrix_ctl_bin_sha256 is not its stage/bin/%s hash" % name)
    for other in sorted({m.group(1) for m in (re.match(r"(checker_v[0-9]+)(?:_changed_files)?=", l) for l in lines)
                         if m} - {ck}):
        p.append("matrix: the manifest has %s lines; this run's checker tag lines are %s's (R141 #3)" % (other, ck))
    for k in ("lab_freeze", ck):
        v, n = man.get(k, ""), man.get(k + "_changed_files", "")
        if not ((v == "none" and n == "none") or (re.fullmatch(r"[0-9a-f]{40}", v) and n == "0")):
            p.append("matrix: %s=%s %s_changed_files=%s (none and none, or a commit and 0)" % (k, v, k, n))
    if man.get("ktrace_rows") != MATRIX_KTRACE_ROWS:
        p.append("matrix: ktrace_rows=%s, the matrix traces %s (R135 Q8)" % (man.get("ktrace_rows"),
                                                                             MATRIX_KTRACE_ROWS))
    return p + matrix_record_problems(man, lines, name, ck)


# T-04c (R147 F-1, F-8; the stricter S1-S3 the lead accepted, R154 Q2): shape alone never passes. The matrix lines are
# compared with the run commit's own git objects, read through rule 9's git() (no replace objects, no system or global
# config; refused while any GIT_* variable is set, R43).
HEX40 = re.compile(r"[0-9a-f]{40}")


def git_try(*args):
    """git()'s output as text, or None when git refuses (a missing object, a path that is not there)."""
    try:
        return git(*args).decode("utf-8", "surrogateescape")
    except RuntimeError:
        return None


def reaches(a, c):
    """Is commit a the commit c or one of its ancestors?"""
    return subprocess.run(["git", "--no-replace-objects", "-C", REPO, "merge-base", "--is-ancestor", a, c],
                          capture_output=True, env=src_stamp.git_run_env()).returncode == 0


def freeze_expected(c):
    """(the lab_freeze value a build at commit c had to record, [problems]): the commit the highest lab-freeze record
    of c's card names in c's own tree (freeze_check.py's records: lab-freeze.txt, lab-freeze-2.txt, ... numbered from
    1 without a gap), or "none" when c has none. Each record must be byte-identical at HEAD (a record is never
    rewritten, R141 #4) and name a commit that is c or an ancestor of it."""
    card = (git_try("show", "%s:locks/card" % c) or "").rstrip("\n")
    if not freeze_check.CARD_RE.match(card):
        return None, ["matrix (R147 F-8): locks/card at the run's commit %s is not one card id" % c[:12]]
    records = {}
    for path in (git_try("ls-tree", "--name-only", "-z", c, "--", "docs/evidence/%s/" % card) or "").split("\0"):
        m = freeze_check.FREEZE_RE.match(path.rsplit("/", 1)[-1]) if path else None
        if m:
            if m.group(1) == "1":
                return None, ["matrix (R147 F-8): %s at %s is not a record name (the first is lab-freeze.txt)" % (
                    path, c[:12])]
            records[int(m.group(1)) if m.group(1) else 1] = path
    if not records:
        return "none", []
    if sorted(records) != list(range(1, len(records) + 1)):
        return None, ["matrix (R147 F-8): the freeze records of %s at %s are numbered %s, not 1.. without a gap" % (
            card, c[:12], sorted(records))]
    commit, p = None, []
    for n in sorted(records):
        text = git_try("show", "%s:%s" % (c, records[n]))
        if text is None or text != git_try("show", "HEAD:%s" % records[n]):
            p.append("matrix (R147 F-8): %s at the run's commit %s is not byte-identical to HEAD's (a freeze record is "
                     "never rewritten)" % (records[n], c[:12]))
            continue
        one = text[:-1] if text.endswith("\n") else text
        if not HEX40.fullmatch(one) or git_try("cat-file", "-t", one) != "commit\n" or not reaches(one, c):
            p.append("matrix (R147 F-8): %s at %s does not name a commit that is the run's commit or an ancestor of it"
                     % (records[n], c[:12]))
            continue
        commit = one
    return (None if p else commit), p


def checker_tag_expected(c):
    """T-04d (R165): (key, [problems]) of the checker tag a build at commit c had to name: the key of the newest checker
    tag that is c or an ancestor of c (freeze_check.newest_checker_tag, through rule 9's git), or checker_v4 when no
    checker tag reaches c (the `none` form). A malformed checker tag name, or a run commit that is not a commit of
    this repository, gives a problem (the key is then checker_v4, and the commit's own problem is reported again by
    matrix_record_problems)."""
    if src_stamp.git_env_names(os.environ):   # matrix_record_problems refuses the run for it (R43); no git here
        return freeze_check.NO_TAG_KEY, []
    if not HEX40.fullmatch(c or "") or git_try("cat-file", "-t", c) != "commit\n":
        return freeze_check.NO_TAG_KEY, []
    names = [n for n in (git_try("tag", "--list", "checker-v*") or "").split("\n") if n]

    def resolve(tag):
        return (git_try("rev-parse", "--verify", "-q", "refs/tags/%s^{commit}" % tag) or "").strip() or None
    try:
        found = freeze_check.newest_checker_tag(names, resolve, lambda t: reaches(t, c))
    except ValueError as e:
        return freeze_check.NO_TAG_KEY, ["matrix (R165): %s" % e]
    return (freeze_check.NO_TAG_KEY if found is None else found[0]), []


def matrix_record_problems(man, lines, name, ck):
    """T-04c: what the matrix lines claim, against the run commit (git_commit=C):
      F-1  C:<matrix_ctl_src> is a file whose blob is matrix_ctl_src_blob, and that blob's SHA-256 is
           matrix_ctl_src_sha256;
      S1   exactly one matrix_ctl_cmd line, ending in `-o build/target/x86_64/<name> <matrix_ctl_src>`;
      F-8  lab_freeze is freeze_expected(C); the checker tag line (ck, checker_vN: R165, the newest checker tag that
           reaches C) names the commit its tag (checker-vN) resolves to, and that commit is C or an ancestor of C;
      S3   a `none` there only where C has no freeze record, and only where the tag is absent or neither C nor an
           ancestor of C (freeze_check.py refuses a tag that is not an ancestor of HEAD, so a build with the tag
           present names its commit);
      S2   a commit with _changed_files=0: `git diff --name-only <commit> C` over freeze_check.py's own LAB_PATHS
           (lab_freeze) or CHECKER_PATHS (the tag) lists nothing; with the run's clean-tree stamp (rule 1) that is the
           build's tree."""
    names = src_stamp.git_env_names(os.environ)
    if names:
        return ["matrix (R147 F-1, F-8): refused, GIT_* variables are set (%s); run it with them removed (R43)"
                % " ".join(names)]
    c = man.get("git_commit", "")
    if not HEX40.fullmatch(c) or git_try("cat-file", "-t", c) != "commit\n":
        return ["matrix (R147 F-1, F-8): git_commit=%s is not a commit of this repository" % c]
    p = []
    src, blob, sha = man.get("matrix_ctl_src", ""), man.get("matrix_ctl_src_blob", ""), man.get("matrix_ctl_src_sha256",
                                                                                                   "")
    entry = re.fullmatch(r"(100644|100755) blob ([0-9a-f]{40})\t(.*)\0", git_try("ls-tree", "-z", c, "--", src) or "",
                         re.S) if src else None
    if entry is None or entry.group(3) != src:
        p.append("matrix (R147 F-1): matrix_ctl_src=%s is not a file of the run's commit %s" % (src, c[:12]))
    elif entry.group(2) != blob:
        p.append("matrix (R147 F-1): matrix_ctl_src_blob=%s, but %s:%s is blob %s" % (blob, c[:12], src,
                                                                                       entry.group(2)))
    else:
        got = hashlib.sha256(git("cat-file", "blob", blob)).hexdigest()
        if got != sha:
            p.append("matrix (R147 F-1): matrix_ctl_src_sha256=%s, but blob %s's SHA-256 is %s" % (sha, blob[:12],
                                                                                                    got))
    cmds = [l for l in lines if l.startswith("matrix_ctl_cmd=")]
    tail = " -o build/target/x86_64/%s %s" % (name, src)
    if len(cmds) != 1 or not cmds[0].endswith(tail):
        p.append("matrix (S1): the manifest needs one matrix_ctl_cmd line ending in '%s' (has %d: %s)" % (
            tail.strip(), len(cmds), "; ".join(x[:160] for x in cmds) or "none"))
    expect, fp = freeze_expected(c)
    p += fp
    v = man.get("lab_freeze")
    if expect is not None and v != expect:
        p.append("matrix (%s): lab_freeze=%s, but %s" % (
            "S3" if v == "none" else "R147 F-8", v,
            "the run's commit %s has no freeze record" % c[:12] if expect == "none" else
            "the highest freeze record at the run's commit %s names %s" % (c[:12], expect)))
    tag, v = ck.replace("_", "-"), man.get(ck)
    tc = (git_try("rev-parse", "--verify", "-q", "refs/tags/%s^{commit}" % tag) or "").strip() or None
    if v == "none":
        if tc is not None and reaches(tc, c):
            p.append("matrix (S3): %s=none, but tag %s (%s) is the run's commit or an ancestor of it, so a build there "
                     "names it" % (ck, tag, tc[:12]))
    elif tc is None:
        p.append("matrix (R147 F-8): %s=%s, but there is no tag %s" % (ck, v, tag))
    elif v != tc:
        p.append("matrix (R147 F-8): %s=%s, but tag %s resolves to %s" % (ck, v, tag, tc))
    elif not reaches(tc, c):
        p.append("matrix (R147 F-8): tag %s (%s) is not the run's commit %s or an ancestor of it" % (tag, tc[:12],
                                                                                                   c[:12]))
    for what, paths in (("lab_freeze", freeze_check.LAB_PATHS), (ck, freeze_check.CHECKER_PATHS)):
        base = man.get(what, "")
        if HEX40.fullmatch(base) and man.get(what + "_changed_files") == "0" and \
                git_try("cat-file", "-t", base) == "commit\n":
            diff = git_try("diff", "--no-renames", "--name-only", "-z", base, c, "--", *paths)
            files = [f for f in (diff or "").split("\0") if f]
            if diff is None or files:
                p.append("matrix (S2): %s_changed_files=0, but %s file(s) under its frozen paths differ between %s and "
                         "the run's commit %s: %s" % (what, len(files) if diff is not None else "an unknown number of",
                                                      base[:12], c[:12], " ".join(files[:10])))
    return p


def check_run(run_dir, locks_dir, acceptance, suite):
    run_id = os.path.basename(os.path.normpath(run_dir))
    matrix = None
    if suite == "matrix":   # T-04b (R135): the structure comes from the controller the run folder names
        matrix = matrix_version(MATRIX_RUN_RE.match(run_id).group(1))
        program, tests, binaries, fixtures = evidence.LAB_TEST, matrix[2], matrix[3], matrix[4]
    else:
        spec = SPECS[suite]
        program, tests = spec["program"], spec["tests"]
        binaries, fixtures = spec["binaries"], spec["fixtures"]
    if suite == "lab":   # T-03b: a new lab run carries C9/I1/I2 and their binaries/fixtures; a legacy run does not
        _r, _s, tests, binaries, fixtures = lab_version(run_id)
    problems = evidence.run_problems(run_dir, locks_dir)
    man_text = read(os.path.join(run_dir, "deploy-manifest.txt")) or ""
    if matrix is not None:
        problems += matrix_manifest_problems(man_text, matrix[3][3], run_id)
    for b in binaries:
        if not re.search(r"(?m)^[0-9a-f]{64}  stage/bin/%s$" % re.escape(b), man_text):
            problems.append("manifest has no sha256 for %s" % b)
    extra = tuple(s for s, _ in EARLY_SECTIONS.values()) if suite == "sim" and has_s2_early(man_text) else ()
    for f in fixtures + extra:
        if not re.search(r"(?m)^[0-9a-f]{64}  stage/fixtures/%s$" % re.escape(f), man_text):
            problems.append("manifest has no sha256 for fixture %s" % f)

    dumps = read(os.path.join(run_dir, "dumps.txt")) or ""
    for b in binaries:
        if not re.search(r"(?m)^dump %s: yes$" % re.escape(b), dumps):
            problems.append("dumps.txt does not confirm %s" % b)

    env_text = read(os.path.join(run_dir, "env.txt")) or ""
    env = evidence.kv(env_text)
    for k in ("qemu_version", "sdp_version_owner", "sdp_version_packages", "sdp_version_tree", "host_os"):
        if not env.get(k) or env.get(k, "").startswith("NOT FOUND"):
            problems.append("env.txt %s missing" % k)
    m = re.search(r"(?ms)^qcc_V:\n((?:  .*\n)+)", env_text)
    if not m or not m.group(1).strip():
        problems.append("env.txt qcc_V block missing")

    cmds = read(os.path.join(run_dir, "commands.txt")) or ""
    if not re.search(r"(?m)^make: make %s" % re.escape(suite), cmds):
        problems.append("commands.txt has no 'make: make %s' line" % suite)
    if not re.search(r"(?m)^qemu: timeout .*qemu-system-x86_64 .*-nic none", cmds):
        problems.append("commands.txt has no full qemu command line")

    log = evidence.parse(read(os.path.join(run_dir, "serial.log")) or "", test_owner=program)
    problems += ["serial.log: %s" % p for p in log.section_problems(program)]
    sec = log.sections.get(program)
    if sec is None or not sec["ended"]:
        problems.append("serial.log has no complete %s section" % program)
    body = sec["lines"] if sec else []
    verdicts = {}
    for line in body:
        t = TEST_RE.match(line)
        if t:
            verdicts.setdefault(t.group(1), []).append(t.group(2))
    for t in tests:
        n = len(verdicts.get(t, []))
        if n != 1:
            problems.append("serial.log has %d TEST lines for %s in the %s section" % (n, t, program))
    for t in sorted(set(verdicts) - set(tests)):
        problems.append("serial.log has a TEST line for unknown test %s" % t)
    # R92 (lead close): a new (non-legacy) lab run must run the isolation probe. Only the open-mode policy-generation
    # pass skips row I1, and that pass is not an acceptance run, so a6 refuses any new lab run that lacks a TEST I1
    # line -- a secure run can never skip I1 silently. (Legacy T-03a/T-05 runs predate I1 and are exempt.)
    if suite == "lab" and run_id not in LEGACY_RUNNER_SHA_RUNS and "I1" not in verdicts:
        problems.append("new lab run has no TEST I1 line: the isolation probe (row I1) must run on an acceptance run")
    summaries = [TESTS_RE.match(line) for line in body if line.startswith("TESTS ")]
    if len(summaries) != 1 or summaries[0] is None:
        problems.append("serial.log has %d TESTS summary lines in the %s section (exactly 1 needed)"
                        % (len(summaries), program))
    else:
        total, npass, nfail, ninc = (int(x) for x in summaries[0].groups())
        counted = [v for vs in verdicts.values() for v in vs]
        seen = (len(counted), counted.count("PASS"), counted.count("FAIL"), counted.count("INCONCLUSIVE"))
        if (total, npass, nfail, ninc) != seen:
            problems.append("TESTS total=%d pass=%d fail=%d inconclusive=%d disagrees with the TEST lines "
                            "(%d/%d/%d/%d)" % ((total, npass, nfail, ninc) + seen))
        if acceptance and matrix is not None:   # T-04b: a matrix row may FAIL; its evidence must be complete
            if (total, ninc) != (len(tests), 0):
                problems.append("matrix run needs TESTS total=%d inconclusive=0, has total=%d pass=%d fail=%d "
                                "inconclusive=%d" % (len(tests), total, npass, nfail, ninc))
        elif acceptance and (total, npass, nfail, ninc) != (len(tests), len(tests), 0, 0):
            problems.append("acceptance run needs TESTS total=%d pass=%d fail=0 inconclusive=0, has total=%d "
                            "pass=%d fail=%d inconclusive=%d" % (len(tests), len(tests), total, npass, nfail, ninc))
    end_rc = sec["rc"] if sec else None
    if len(log.done) == 1:
        if log.done[0] != end_rc:
            problems.append("DONE rc=%d but END %s rc=%s" % (log.done[0], program, end_rc))
        if acceptance and log.done[0] != 0:
            problems.append("acceptance run needs DONE rc=0, has DONE rc=%d" % log.done[0])
    if suite in ("sim", "lab", "matrix"):
        for n, s in sorted(log.sections.items()):
            if evidence.is_simd_section(n):
                problems += format_problems(n, s["lines"])
    if suite == "sim" and acceptance:
        problems += sim_problems(log, man_text, os.path.basename(os.path.normpath(run_dir)))
    if suite in ("lab", "matrix"):
        problems += trace_sha_problems(log, body)
        problems += runner_sha_problems(log, body, os.path.basename(os.path.normpath(run_dir)))
    if suite in ("lab", "matrix") and acceptance:
        problems += lab_problems(log, man_text, os.path.basename(os.path.normpath(run_dir)), matrix)
    return problems


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("runs_dir")
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--locks", default=evidence.DEFAULT_LOCKS)
    a = ap.parse_args(argv)
    if not os.path.isdir(a.runs_dir):
        print("a6_check: no such folder %s" % a.runs_dir)
        return 2
    runs = sorted(d for d in os.listdir(a.runs_dir) if (RUN_RE.match(d) or MATRIX_RUN_RE.match(d)) and
                  (not a.only or d in a.only))
    if a.only and set(a.only) - set(runs):
        print("a6_check: not found or not a target-test, sim, lab or matrix run: %s" % ", ".join(
            sorted(set(a.only) - set(runs))))
        return 1
    acceptance = [r for r in runs if MATRIX_RUN_RE.match(r) or RUN_RE.match(r).group(2) is None]
    if not acceptance:
        print("A6 FAIL: no target-test run found and no sim run found and no lab run found in %s (mutant runs alone are "
              "not acceptance evidence)" % a.runs_dir)
        return 1
    failed = 0
    for r in runs:
        m = RUN_RE.match(r)
        suite, mutant = (m.group(1), m.group(2)) if m else ("matrix", None)   # T-04b: a matrix run has no mutant
        label = "mutant %s, record only" % mutant if mutant else "acceptance"
        probs = check_run(os.path.join(a.runs_dir, r), a.locks, mutant is None, suite)
        if probs:
            failed += 1
            print("A6 FAIL run=%s (%s)" % (r, label))
            for p in probs:
                print("  - %s" % p)
        else:
            print("A6 PASS run=%s (%s)" % (r, label))
        if r in RULE9_INFO:
            print("  %s" % RULE9_INFO[r])
    print("A6 %s (%d run(s) checked, %d failed)" % ("FAIL" if failed else "PASS", len(runs), failed))
    return 1 if failed else 0


# ===== the new forms (T-12, T-12b; host/a6_forms8.py's functions, taken at the swap) =====
# Everything above this line is the committed-form gate as it was beside host/a6_forms8.py; load_a6 below makes private
# copies of exactly those lines, with host/evidence.py's committed-form reader (CORE) as their `evidence`, as they had
# beside host/evidence8.py, and gate() makes the copy the command runs, with host/evidence.py's new forms and the four
# functions below (rules 8, 9 and 10), as host/a6_forms8.py's gate() did.
# The new forms, from docs/trace-format.md ("The T-07 form", "Faults new in v5 in the T-07 form", "F8, HAM and the
# runner", "The 2D form", "REJECT and the allowance records"):
#   - rule 8: the section's form (host/evidence8.section_form; a mixed section is a problem by name); LAUNCH once, right
#     after SCENARIO (and REPLAY); TRACE ticks 0 .. ticks_total once each with the form's width (12 fields in 1D, 50 in
#     2D); CYCLE k once for each tick, right after TRACE k; SUMMARY once, last, its counts the section's (the T-03a
#     counts: a T-07-form section's SUMMARY has log= and fault=); REJECT lines at most SUMMARY's reject_total;
#   - rule 10: the forms of LAUNCH, CYCLE, REJECT, FAULT F5 (delay_max), F6, F7 and F8, and SUMMARY's keys (with
#     reject_total between max_lateness_ns and lost, or without it); SCENARIO's repeated keys other than obstacle,
#     log_delay and lidar_age (D7.7, the one exception); STALL against the TRACE gaps, and SUMMARY's max_lateness_ns and
#     contact recomputed, with the CONTACT lines (in 2D up to 17, the first at the contact tick, none before it); on
#     a committed-form section, a6's own rule 10 and, where a6 skipped it, its SUMMARY recompute (R386 item 2);
#   - rule 9 (step 3): a T-07-form or 2D section is replayed by tests/host/sim_replay2d.c (T-17, R361 item 3), built at
#     HEAD against the run commit's core like a6's driver, from the fixture blob the manifest's stage_blob line names
#     (else <commit>:target/tests/fixtures/, as a6 reads it); the compared lines are a6's kinds and LAUNCH, with CYCLE
#     (the clock's), REJECT and CLIENT (live only) left out and SUMMARY compared without reject_total, which a replay
#     prints as 0 (R374 item 2); one rule 9 line per driver used;
#   - rule 9's second replay (step 10b; R400 item 1), both forms: under a perfect 10 ms clock it compares exactly the
#     determinism claim's lines (docs/spec-v1.md Requirement 5.A; docs/trace-format.md's A2 claim, the same kinds, for
#     the committed forms): every TRACE field but wall_ns, every CONTACT and FAULT line, and the WRITER, ACCEPT and LOG
#     lines that with FAULT F2/F3 are the log's; STALL, wall_ns, SUMMARY (its max_lateness_ns among it), SCENARIO (its
#     mode among it), LAUNCH, CYCLE, DENIED, CLIENT and REJECT are left out. The first replay, under the run's recorded
#     wall times, is unchanged: it compares more than the claim (R400 item 1: it is never weakened).

import types  # noqa: E402

MARK = "# " + "=" * 5 + " the new forms"   # the marker line's start (built here so this line is not the marker)

import atexit
import importlib.util
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
A6_PATH = os.path.realpath(__file__)   # this file: its text above the marker line is the committed-form gate
REPEATABLE = ("obstacle", "log_delay", "lidar_age")   # docs/scenario-format.md: D7.7 (a)'s exception
SUMMARY_KEYS_REJECT = ("ticks", "trace", "accept", "writer", "stall", "log", "fault", "contact", "max_lateness_ns",
                       "reject_total", "lost", "complete")
LAUNCH_RE = re.compile(r"^LAUNCH prefix=/\S* contract=([45]) plant=(1d|2d)$")
CYCLE_RE = re.compile(r"^CYCLE (\d+) deadline_ns=(\d+) wall_ns=(\d+) done_ns=(\d+) msgs=(\d+)$")
REJECT_REASONS = {"motor": ("SIZE", "MAGIC", "VERSION", "VELOCITY", "SEQ", "EXPIRED", "YAW"), "log": ("SIZE", "EMPTY"),
                  "lidar": ("SHORT",), "scan": ("SHORT",)}
REJECT_RE = re.compile(r"^REJECT (\d+) pid=(-?\d+) device=(motor|log|lidar|scan) reason=([A-Z]+) seq=(\d+) "
                       r"bytes=(\d+)$")
FAULT_NEW_RE = {
    "F5": re.compile(r"^FAULT 0 F5 delay_max=([1-9]\d*)$"),
    "F6": re.compile(r"^FAULT (\d+) F6 (?:event=onset variant=[ab] ticks=(?:\d+|none)|event=end variant=[ab])$"),
    "F7": re.compile(r"^FAULT (\d+) F7 priority=(\d+) threads=(\d+) ticks=(?:\d+|none)$"),
    "F8": re.compile(r"^FAULT (\d+) F8 signal=SIGKILL pgid=(\d+) sent=([01])$"),
}


def load_a6(name):
    """A private copy of the committed-form gate (this file's text up to the marker line) under `name`: its own module
    globals, its `evidence` the committed-form reader (host/evidence.py's CORE)."""
    with open(A6_PATH, encoding="utf-8") as f:
        text = f.read()
    mod = types.ModuleType(name)
    mod.__file__ = A6_PATH
    exec(compile(text[:text.index("\n" + MARK) + 1], A6_PATH, "exec"), mod.__dict__)
    mod.evidence = evidence.CORE
    return mod


A6 = load_a6("a6_check_v8pre_own")   # host/a6_check.py's own functions; nothing changes this copy

# T-12b step 10b (R400 item 1; docs/spec-v1.md Requirement 5.A): the kinds of rule 9's compared lines that the
# determinism claim holds identical for the same scenario file and accept log
CLAIM = ("TRACE ", "CONTACT ", "FAULT ", "WRITER ", "ACCEPT ", "LOG ")
PERFECT_A6 = "'s plant fields are not what the core computes with a perfect 10 ms clock"
PERFECT_8 = "'s determinism-claim lines are not what the core computes with a perfect 10 ms clock"


def claim(lines):
    """Rule 9's second comparison (R400 item 1): of the replay's compared lines, exactly the determinism claim's: each
    TRACE without its last field (wall_ns), each CONTACT and FAULT line whole, and each WRITER (in its plain form, as
    rule 9 reduces a live one), ACCEPT and LOG line whole; every other kind is left out."""
    return [(" ".join(l.split()[:-1]) if l.startswith("TRACE ") else l) for l in lines if l.startswith(CLAIM)]


A6R = load_a6("a6_check_v8pre_claim")   # a third copy: a6's own rule 9 with claim() as its perfect-clock comparison
A6R.plant = claim

# T-12b plan step 6 (R394 item 8, Q-D1 (a); docs/spec-v1.md D5.1 and D5.4): the doubts' ancestry question, asked here
# with read-only git and answered in the gate's output; checker8/ reads the answer and runs no git. With --ancestry
# the gate adds, after each run's rule 9 lines, `ancestry: run=<run> commit=<the manifest's git_commit> d5aceed=yes|no
# e61bfbd=yes|no` (yes: the commit is that commit or descends from it), or `ancestry: run=<run> no answer (<why>)`.
# Without --ancestry the output is a6's, unchanged.
D5ACEED = "d5aceed405325655c1f96bab28acf377f8ed125f"   # T-04b R141: the runner refuses to spawn on a descriptor leak
E61BFBD = "e61bfbdae11511cc7102c6d5f1696726c4ef75cc"   # T-03b: the controller runs as uid 1000, not 0
ANCESTRY = False


def descends(commit, ancestor):
    """"yes" when `ancestor` is `commit` or one of its ancestors, "no" when not, None when git cannot tell."""
    r = subprocess.run(["git", "--no-replace-objects", "-C", A6.REPO, "merge-base", "--is-ancestor", ancestor, commit],
                       capture_output=True, env=A6.src_stamp.git_run_env(), timeout=120)
    return {0: "yes", 1: "no"}.get(r.returncode)


def ancestry_line(run_name, man_text):
    """The gate's ancestry line for one run, from its manifest's one git_commit line (never from the run's name)."""
    names = A6.src_stamp.git_env_names(os.environ)
    if names:
        return "ancestry: run=%s no answer (GIT_* variables are set: %s)" % (run_name, " ".join(names))
    commits = re.findall(r"(?m)^git_commit=([0-9a-f]{40})\r?$", man_text)
    if len(commits) != 1:
        return "ancestry: run=%s no answer (the manifest has %d git_commit lines)" % (run_name, len(commits))
    try:
        answer = [descends(commits[0], c) for c in (D5ACEED, E61BFBD)]
    except (OSError, subprocess.SubprocessError) as e:
        return "ancestry: run=%s no answer (git could not be run: %s)" % (run_name, type(e).__name__)
    if None in answer:
        return "ancestry: run=%s no answer (git cannot place commit %s)" % (run_name, commits[0])
    return "ancestry: run=%s commit=%s d5aceed=%s e61bfbd=%s" % (run_name, commits[0], answer[0], answer[1])


def tokens_kv(line):
    return dict(t.split("=", 1) for t in line.split()[1:] if "=" in t)


def allowance(lines):
    """Does the section's SCENARIO line carry the allowance keys (docs/scenario-format.md, "Allowance keys")?"""
    return bool(lines) and re.search(r" (?:seed|log_delay_min|lidar_age_min)=", lines[0]) is not None


def sim_section_problems(name, sec, log, fixtures, sections, table=None):
    """Rule 8 for one simd section: a6's own on a committed form; the T-07, 2D and allowance forms here."""
    lines = sec["lines"]
    form, why = evidence.section_form(lines)
    if form == "committed":
        return A6.sim_section_problems(name, sec, log, fixtures, sections, table)
    label = name[len("simd."):]
    scen, replay = (table or A6.ALL_SECTIONS)[label]
    p = ["%s: %s" % (name, x) for x in log.section_problems(name)]
    if not sec["ended"] or sec["rc"] != 0:
        p.append("%s: not ended with rc=0 (rc=%s)" % (name, sec["rc"]))
    if form is None:
        p.append("%s: %s" % (name, why))
        return p
    bad = [l for l in lines if not l.startswith(tuple(k + " " for k in evidence.SIMD_KINDS))]
    if bad:
        p.append("%s: %d line(s) that are not plant-trace lines, first %r" % (name, len(bad), bad[0][:60]))
    sc = tokens_kv(lines[0])
    if sc.get("file") != scen or sc.get("sha256") != fixtures.get(scen):
        p.append("%s: SCENARIO file=%s sha256=%s, expected %s with the manifest's %s" % (
            name, sc.get("file"), sc.get("sha256"), scen, fixtures.get(scen)))
    if sc.get("mode") != ("live" if replay is None else "replay"):
        p.append("%s: SCENARIO mode=%s, expected %s" % (name, sc.get("mode"), "live" if replay is None else "replay"))
    replays = [l for l in lines if l.startswith("REPLAY ")]
    at = 1
    if replay is None:
        if replays:
            p.append("%s: a live run with a REPLAY line" % name)
    elif len(replays) != 1 or len(lines) < 2 or lines[1] != replays[0]:
        p.append("%s: needs exactly one REPLAY line, right after SCENARIO" % name)
    else:
        at = 2
        rp = tokens_kv(replays[0])
        if replay.startswith("live:"):
            src = sections.get("simd." + replay[len("live:"):])
            alog = evidence.accept_log(src["lines"]) if src else None
            want = (evidence.sha_text(alog), str(alog.count("\n"))) if alog is not None else (None, None)
            if (rp.get("sha256"), rp.get("entries")) != want:
                p.append("%s: REPLAY sha256=%s entries=%s, the live run's accept log has sha256=%s entries=%s"
                         % (name, rp.get("sha256"), rp.get("entries"), want[0], want[1]))
        elif rp.get("file") != replay or rp.get("sha256") != fixtures.get(replay):
            p.append("%s: REPLAY file=%s sha256=%s, expected %s with the manifest's %s" % (
                name, rp.get("file"), rp.get("sha256"), replay, fixtures.get(replay)))
    if len(lines) <= at or not lines[at].startswith("LAUNCH "):
        p.append("%s: the LAUNCH line is not right after SCENARIO%s" % (name, " and REPLAY" if at == 2 else ""))
    try:
        total = int(sc.get("ticks_total", ""))
    except ValueError:
        total = -1
    width = 51 if form == "2d" else 13
    ticks = [l.split() for l in lines if l.startswith("TRACE ")]
    if [t[1] for t in ticks] != [str(k) for k in range(total + 1)] or any(len(t) != width for t in ticks):
        p.append("%s: TRACE lines are not ticks 0 .. ticks_total=%s, once each, %d fields" % (name, total, width - 1))
    cycles = [(i, l.split()) for i, l in enumerate(lines) if l.startswith("CYCLE ")]
    if [c[1][1] for c in cycles] != [str(k) for k in range(total + 1)] or \
            any(i == 0 or not lines[i - 1].startswith("TRACE %s " % c[1]) for i, c in cycles):
        p.append("%s: CYCLE lines are not ticks 0 .. ticks_total=%s, once each, each right after its TRACE line"
                 % (name, total))
    summaries = [l for l in lines if l.startswith("SUMMARY ")]
    if len(summaries) != 1 or lines[-1] != summaries[0]:
        p.append("%s: needs exactly one SUMMARY line, last" % name)
    else:
        s = tokens_kv(summaries[0])
        counts = {"ticks": str(total), "trace": str(len(ticks)), "complete": "1", "lost": "0",
                  "accept": str(sum(1 for l in lines if l.startswith("ACCEPT "))),
                  "writer": str(sum(1 for l in lines if l.startswith("WRITER "))),
                  "stall": str(sum(1 for l in lines if l.startswith("STALL "))),
                  "log": str(sum(1 for l in lines if l.startswith("LOG "))),
                  "fault": str(sum(1 for l in lines if l.startswith("FAULT ")))}
        diff = {k: (s.get(k), v) for k, v in counts.items() if s.get(k) != v}
        if diff:
            p.append("%s: SUMMARY disagrees with the section or is incomplete: %s" % (name, diff))
        rejects = sum(1 for l in lines if l.startswith("REJECT "))
        if "reject_total" not in s:
            if rejects:
                p.append("%s: %d REJECT line(s), but SUMMARY has no reject_total" % (name, rejects))
        elif not s["reject_total"].isdigit() or int(s["reject_total"]) < rejects:
            p.append("%s: SUMMARY reject_total=%s, below the section's %d REJECT line(s)" % (
                name, s["reject_total"], rejects))
    return p


def format_problems(name, lines):
    """Rule 10, every sim run: a6's own on a committed form; the forms of the new lines here."""
    form, _ = evidence.section_form(lines)
    if form not in ("t07", "2d"):
        return A6.format_problems(name, lines)
    p = []
    for line in lines:
        k = line.split(" ", 1)[0]
        if k in ("SCENARIO", "SUMMARY", "REPLAY", "FAULT", "LAUNCH", "CYCLE", "REJECT"):
            keys = [t.split("=", 1)[0] for t in line.split()[1:] if "=" in t]
            dup = next((x for x in keys if keys.count(x) > 1 and not (k == "SCENARIO" and x in REPEATABLE)), None)
            if dup:
                p.append("%s: the %s line repeats the key %s" % (name, k, dup))
        if k == "STALL" and not A6.STALL_RE.match(line):
            p.append("%s: malformed STALL line %r" % (name, line))
        if k == "LAUNCH" and not LAUNCH_RE.match(line):
            p.append("%s: malformed LAUNCH line %r" % (name, line[:80]))
        if k == "CYCLE" and not CYCLE_RE.match(line):
            p.append("%s: malformed CYCLE line %r" % (name, line[:80]))
        if k == "REJECT":
            m = REJECT_RE.match(line)
            if not m or m.group(4) not in REJECT_REASONS[m.group(3)] or (m.group(3) == "scan" and form != "2d") or \
                    not all(re.fullmatch(r"0|[1-9][0-9]{0,9}", m.group(i)) and int(m.group(i)) <= 4294967295
                            for i in (5, 6)):   # R393 item 3, R395 item 3: seq and bytes are uint32_t
                p.append("%s: malformed REJECT line %r" % (name, line[:80]))
        if k == "FAULT":
            f = line.split(" ")
            name_ = f[2] if len(f) > 2 else ""
            new = name_ in ("F6", "F7", "F8") or (name_ == "F5" and " delay_max=" in line)
            if new and not FAULT_NEW_RE[name_].match(line):
                p.append("%s: malformed FAULT %s line %r" % (name, name_, line[:80]))
            if name_ == "F5" and (" delay_max=" in line) != allowance(lines):
                p.append("%s: a FAULT F5 line of the other form for this SCENARIO (allowance keys %s)" % (
                    name, "present" if allowance(lines) else "absent"))
        if k == "SUMMARY":
            p += summary_problems(name, line)
    return p


def summary_problems(name, line):
    """A new-form SUMMARY line's fields: the T-03a fields in order, with reject_total between max_lateness_ns and lost
    or without it (docs/trace-format.md, "REJECT and the allowance records"), each value in its form."""
    toks = line.split()[1:]
    got = [x.split("=", 1)[0] for x in toks]
    if got not in (list(A6.SUMMARY_KEYS_T03A), list(SUMMARY_KEYS_REJECT)) or any("=" not in x for x in toks):
        return ["%s: SUMMARY does not have exactly the fields %s in order (with or without reject_total between "
                "max_lateness_ns and lost)" % (name, " ".join(A6.SUMMARY_KEYS_T03A))]
    return ["%s: SUMMARY %s=%r is malformed" % (name, key, v) for key, v in (x.split("=", 1) for x in toks)
            if not re.fullmatch(A6.SUMMARY_VALUE.get(key, r"\d+"), v)]


def committed_summary_problems(name, lines):
    """R386 item 2 (F-S2-a; docs/tasks/T-12.md): host/a6_check.py's rule 10 checks a SUMMARY line's form with that
    line alone (host/a6_check.py:342), and a T-03a-form SUMMARY (with log= and fault=) fails that check, so a6 skips its
    recompute on every T-03a, T-03b and T-03c section; checker-v7's run gate skipped it. Where a6 skipped it and the
    section's form, checked whole, has no problem, the same recompute runs here (host/a6_check.py:341-354): SUMMARY's
    max_lateness_ns from the TRACE wall-time gaps less 10 ms, contact from the first 13-field TRACE with contact=1,
    and the CONTACT lines exactly one at that tick. [] where a6's own recompute ran, or where a6 reports the section's
    form or its TRACE lines (it reports those itself). Before this, docs/evidence/T-12b/step10_prescan.py ran it on
    every committed section and refused none (step10/prescan.txt)."""
    summary = [l for l in lines if l.startswith("SUMMARY ")]
    if len(summary) != 1 or not A6.format_problems(name, summary) or A6.format_problems(name, lines):
        return []
    traces = [l.split() for l in lines if l.startswith("TRACE ")]
    try:
        w = [int(f[-1]) for f in traces]
        ticks = [int(f[1]) for f in traces]
    except (ValueError, IndexError):
        return []
    gaps = {ticks[i]: max(w[i] - w[i - 1], 0) for i in range(1, len(w))}
    s = tokens_kv(summary[0])
    p = []
    late = max(g - A6.TICK_NS for g in gaps.values()) if gaps else None
    if late is not None and int(s["max_lateness_ns"]) != late:
        p.append("%s: SUMMARY max_lateness_ns=%s, recomputed from the TRACE wall times: %d" % (
            name, s["max_lateness_ns"], late))
    first = next((int(f[1]) for f in traces if len(f) == 13 and f[11] == "1"), None)
    if s["contact"] != ("none" if first is None else str(first)):
        p.append("%s: SUMMARY contact=%s, the first TRACE tick with contact=1 is %s" % (name, s["contact"], first))
    contacts = [l.split()[1] for l in lines if l.startswith("CONTACT ")]
    if contacts != ([] if first is None else [str(first)]):
        p.append("%s: CONTACT lines %s, expected %s" % (name, contacts, "none" if first is None else
                                                        "one at tick %s" % first))
    return p


def stall_summary_problems(name, lines):
    """Rule 10, acceptance runs: a6's own on a committed form, with its SUMMARY recompute where a6 skips it (R386
    item 2, committed_summary_problems()). On the new forms: STALL lines against the TRACE gaps, and SUMMARY's
    max_lateness_ns and contact recomputed with the CONTACT lines (the SUMMARY line's form is checked with the whole
    section, so that the recompute is not skipped)."""
    form, _ = evidence.section_form(lines)
    if form not in ("t07", "2d"):
        return A6.stall_summary_problems(name, lines) + committed_summary_problems(name, lines)
    stalls_only = [l for l in lines if not l.startswith("SUMMARY ")]
    p = A6.stall_summary_problems(name, stalls_only)   # the STALL checks; it reads no SUMMARY line here
    traces = [l.split() for l in lines if l.startswith("TRACE ")]
    summary = [l for l in lines if l.startswith("SUMMARY ")]
    if len(summary) != 1 or summary_problems(name, summary[0]) or any(len(f) < 13 for f in traces):
        return p
    try:
        w = [int(f[-1]) for f in traces]
    except ValueError:
        return p
    s = tokens_kv(summary[0])
    gaps = [max(b - a, 0) for a, b in zip(w, w[1:])]
    late = max(g - A6.TICK_NS for g in gaps) if gaps else None
    if late is not None and int(s["max_lateness_ns"]) != late:
        p.append("%s: SUMMARY max_lateness_ns=%s, recomputed from the TRACE wall times: %d" % (
            name, s["max_lateness_ns"], late))
    first = next((int(f[1]) for f in traces if f[11] == "1"), None)
    if s["contact"] != ("none" if first is None else str(first)):
        p.append("%s: SUMMARY contact=%s, the first TRACE tick with contact=1 is %s" % (name, s["contact"], first))
    ticks = [c.split()[1] for c in lines if c.startswith("CONTACT ")]
    if form == "t07" and ticks != ([] if first is None else [str(first)]):
        p.append("%s: CONTACT lines %s, expected %s" % (name, ticks, "none" if first is None else
                                                         "one at tick %s" % first))
    if form == "2d":
        nums = [int(t) for t in ticks if t.isdigit()]
        if len(nums) != len(ticks) or len(ticks) > 17 or (first is None and ticks) or \
                (first is not None and (not nums or nums[0] != first or nums != sorted(nums))):
            p.append("%s: CONTACT lines at ticks %s, expected at most 17, the first at the contact tick %s, in tick "
                     "order" % (name, ticks[:5], first))
    return p


DRIVER2D = "tests/host/sim_replay2d.c"   # T-17 (R361 item 3): the T-07 form's replay driver, 1D and 2D
REPLAYED8 = A6.REPLAYED + ("LAUNCH ",)   # CYCLE (the clock's), REJECT and CLIENT (live only) are not replayed
STAGE_BLOB_RE = re.compile(r"(?m)^stage_blob ([0-9a-f]{40}) (\S+) stage/fixtures/(\S+) ok$")
_DRIVERS2D = {}
_TMP2D = []


def replay_driver2d(commit):
    """HEAD's tests/host/sim_replay2d.c built against <commit>'s core headers (git objects only): (exe, blob)."""
    if commit in _DRIVERS2D:
        return _DRIVERS2D[commit]
    if not _TMP2D:
        _TMP2D.append(tempfile.TemporaryDirectory())
        atexit.register(_TMP2D[0].cleanup)
    d = os.path.join(_TMP2D[0].name, commit)
    inc = os.path.join(d, "include")
    os.makedirs(inc)
    for name in A6.git("ls-tree", "--name-only", commit, "target/include/").decode().split():
        with open(os.path.join(inc, os.path.basename(name)), "wb") as f:
            f.write(A6.git("show", "%s:%s" % (commit, name)))
    blob = A6.git("rev-parse", "HEAD:" + DRIVER2D).decode().strip()
    src = os.path.join(d, "sim_replay2d.c")
    with open(src, "wb") as f:
        f.write(A6.git("show", "HEAD:" + DRIVER2D))
    exe = os.path.join(d, "sim_replay2d")
    r = subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", inc, "-o", exe, src],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("the 2D replay driver does not build against %s's core: %s" % (commit[:7], r.stderr[:300]))
    _DRIVERS2D[commit] = (exe, blob)
    return _DRIVERS2D[commit]


def fixture_text(commit, man_text, name):
    """The fixture file a new-form section ran: the git blob the manifest's stage_blob line names for
    stage/fixtures/<name> (the folder the build staged it from), else <commit>:target/tests/fixtures/<name> as rule 9
    reads a committed-form fixture. None when neither is there."""
    blobs = [m.group(1) for m in STAGE_BLOB_RE.finditer(man_text) if m.group(3) == name]
    try:
        if blobs:
            return A6.git("cat-file", "blob", blobs[0]).decode("latin-1")
        return A6.git("show", "%s:target/tests/fixtures/%s" % (commit, name)).decode("latin-1")
    except RuntimeError:
        return None


def replayed(lines):
    """The lines rule 9 compares on a new-form section: A6's kinds and LAUNCH, each WRITER open in its plain form,
    SUMMARY without reject_total (a replay prints 0; the REJECT lines it counts are live only: R374 item 2)."""
    return [re.sub(r" reject_total=\d+(?= )", "", A6.strip_witness(l)) for l in lines if l.startswith(REPLAYED8)]


def replay_problems(run_name, sections, man_text, table=None, info=None):
    """Rule 9 by form: a committed-form section is replayed by host/a6_check.py's own rule 9 (tests/host/sim_replay.c),
    a T-07-form or 2D section by tests/host/sim_replay2d.c, each built against the run commit's core; both compare
    the run's lines with the replay's under the run's recorded wall times, and the determinism claim's lines (claim())
    under a perfect clock (R400 item 1: a6's own copy A6R, whose plant() is claim(), its line worded for the claim).
    The rule 9 lines go to info[run_name] (one per driver used)."""
    committed = {n: s for n, s in sections.items() if evidence.section_form(s["lines"])[0] == "committed"}
    new = {n: s for n, s in sections.items() if n not in committed}
    p, lines_info = [], []
    if committed or not new:
        p += [x.replace(PERFECT_A6, PERFECT_8) for x in A6R.replay_problems(run_name, committed, man_text, table)]
        if run_name in A6R.RULE9_INFO:
            lines_info.append(A6R.RULE9_INFO.pop(run_name))
    if new:
        p += replay_new(run_name, new, sections, man_text, table, lines_info)
    if ANCESTRY:
        lines_info.append(ancestry_line(run_name, man_text))
    if info is not None and lines_info:
        info[run_name] = "\n  ".join(lines_info)
    return p


def replay_new(run_name, new, sections, man_text, table, lines_info):
    names = A6.src_stamp.git_env_names(os.environ)
    if names:
        return ["rule 9: refused, GIT_* variables are set (%s); run it with them removed (R43)" % " ".join(names)]
    m = re.search(r"(?m)^git_commit=([0-9a-f]{40})$", man_text)
    if not m:
        return ["rule 9: the manifest has no git_commit"]
    commit = m.group(1)
    try:
        exe, blob = replay_driver2d(commit)
    except (RuntimeError, OSError) as e:
        return ["rule 9: %s" % e]
    lines_info.append("rule 9 (%s): replay driver %s at HEAD, blob %s; core %s:target/include" % (
        " ".join(sorted(n[len("simd."):] for n in new)), DRIVER2D, blob[:12], commit[:7]))
    p = []
    with tempfile.TemporaryDirectory() as d:
        for name in sorted(new):
            label = name[len("simd."):]
            lines = new[name]["lines"]
            sc = tokens_kv(lines[0]) if lines and lines[0].startswith("SCENARIO ") else {}
            scen = fixture_text(commit, man_text, sc.get("file", ""))
            if scen is None:
                p.append("rule 9: %s: no fixture %s in the manifest's stage_blob lines or at %s" % (
                    name, sc.get("file"), commit[:7]))
                continue
            if evidence.sha_text(scen) != sc.get("sha256"):
                p.append("rule 9: %s: SCENARIO sha256=%s is not the staged %s's" % (name, sc.get("sha256"),
                                                                                  sc.get("file")))
                continue
            alog = [A6.strip_witness(l) for l in lines if evidence.is_input_line(l)]
            source = (table or A6.ALL_SECTIONS).get(label, (None, None))[1]
            if source is not None:
                if source.startswith("live:"):
                    want = [A6.strip_witness(l) for l in sections.get("simd." + source[5:], {"lines": []})["lines"]
                            if evidence.is_input_line(l)]
                else:
                    text = fixture_text(commit, man_text, source) or ""
                    want = [l.rstrip("\r") for l in text.split("\n") if l.strip() and not l.startswith("#")]
                if alog != want:
                    p.append("rule 9: %s's accept-log lines are not its replay source %s (%s)" % (
                        name, source[5:] + "'s" if source.startswith("live:") else source,
                        A6.first_difference(alog, want)))
            files = {}
            for key, text in (("scn", scen), ("log", "".join(l + "\n" for l in alog)),
                              ("walls", "".join(l.split()[-1] + "\n" for l in lines if l.startswith("TRACE ")))):
                files[key] = os.path.join(d, "%s.%s" % (label, key))
                with open(files[key], "w", encoding="latin-1") as f:
                    f.write(text)
            run_lines = replayed(lines)
            for walls, what in ((files["walls"], "recorded"), ("-", "perfect")):
                r = subprocess.run([exe, files["scn"], files["log"], walls, label], capture_output=True, text=True,
                                   timeout=300)
                got = replayed(r.stdout.splitlines())
                if what == "recorded" and (r.returncode != 0 or got != run_lines):
                    p.append("rule 9: %s is not what the core computes from its scenario, its accept log and its "
                             "recorded wall times (replay rc=%d; %s)" % (name, r.returncode,
                                                                         A6.first_difference(run_lines, got)))
                if what == "perfect" and (r.returncode != 0 or claim(got) != claim(run_lines)):
                    p.append("rule 9: %s%s (replay rc=%d; %s)" % (name, PERFECT_8, r.returncode,
                                                                 A6.first_difference(claim(run_lines), claim(got))))
    return p


def gate(name="a6_check_v8pre_gate"):
    """A private copy of host/a6_check.py with host/evidence.py and this file's rules 8 and 10."""
    mod = load_a6(name)
    mod.evidence = evidence
    mod.sim_section_problems = sim_section_problems
    mod.format_problems = format_problems
    mod.stall_summary_problems = stall_summary_problems
    mod.replay_problems = lambda run_name, sections, man_text, table=None: replay_problems(
        run_name, sections, man_text, table, mod.RULE9_INFO)
    return mod


def main(argv):
    global ANCESTRY
    ANCESTRY = "--ancestry" in argv
    return gate().main([a for a in argv if a != "--ancestry"])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
