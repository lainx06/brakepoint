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
  8. (sim acceptance runs, T-02) simd's sections: exactly the nine labels sim_test writes, each clean, ended with rc=0,
     made of plant-trace lines only, with a SCENARIO line naming the expected fixture with its manifest hash and mode,
     a REPLAY line exactly for replays (a fixture's manifest hash, or for S4-live-replay the SHA-256 of S4-live's
     accept log), TRACE ticks 0 .. ticks_total once each, and a SUMMARY with complete=1, lost=0 and counts equal to
     the lines (R33j). A2 on the host: S4-replay1 and S4-replay2 have identical TRACE lines without wall time, and so
     do S4-live and S4-live-replay, whose accept logs are also identical. S5 and S6 again from the committed trace
     (stricter than relying on sim_test): S5 has no STALL line, every tick's lateness <= 5 ms and every 10-tick window
     <= 105 ms (R33a); S6 has a STALL line and the 10 tick gaps after the longest one are each >= 5 ms (R33b).
Any missing item fails A6 for that run; never PASS on missing evidence.

Usage: a6_check.py RUNS_DIR [--only RUN_ID ...] [--locks DIR]   (DIR holds the lab's locks; default locks/)
Exit 0 = A6 PASS (at least one acceptance run checked, every checked run passes); 1 = FAIL; 2 = bad arguments.
"""

import argparse
import os
import re
import sys

# python3 -I leaves this script's folder off sys.path; add it (never the cwd) for the shared checks.
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import evidence  # noqa: E402

RUN_RE = re.compile(r"^(target-test|sim)(?:-(m[0-9]+))?-\d{8}T\d{6}Z$")
TEST_RE = re.compile(r"^TEST ([TS]\d\d?) (PASS|FAIL|INCONCLUSIVE) ")
TESTS_RE = re.compile(r"^TESTS total=(\d+) pass=(\d+) fail=(\d+) inconclusive=(\d+)\s*$")
FIXTURE_RE = re.compile(r"(?m)^([0-9a-f]{64})  stage/fixtures/(\S+)$")
SPECS = {
    "target-test": {"binaries": ("sim_motor", "motor_test", "motor_client"), "program": evidence.MOTOR_TEST,
                    "tests": ["T%02d" % i for i in range(15)], "fixtures": ()},
    "sim": {"binaries": ("simd", "sim_test", "sim_client", "prio_break"), "program": evidence.SIM_TEST,
            "tests": ["T%02d" % i for i in range(15)] + ["S%d" % i for i in range(1, 7)],
            "fixtures": ("t-motor.scn", "s1.scn", "s1.accept", "s1.expect", "s2.scn", "s2.accept", "s3.scn",
                         "s3.accept", "s3.expect", "s4.scn", "s4.accept", "s5.scn", "s6.scn")},
}
# label -> (scenario fixture, replay source: a fixture, "live:<label>" for a replay of that live section, or None)
SIM_SECTIONS = {
    "S1": ("s1.scn", "s1.accept"), "S2": ("s2.scn", "s2.accept"), "S3": ("s3.scn", "s3.accept"),
    "S4-replay1": ("s4.scn", "s4.accept"), "S4-replay2": ("s4.scn", "s4.accept"), "S4-live": ("s4.scn", None),
    "S4-live-replay": ("s4.scn", "live:S4-live"), "S5": ("s5.scn", None), "S6": ("s6.scn", None),
}
TICK_NS = 10000000
MAX_LATENESS_NS = 5000000          # S5, card + R33a (frozen)
MAX_WINDOW_NS = 105000000          # S5, R33a (frozen)
MIN_GAP_AFTER_STALL_NS = 5000000   # S6, R33b
read = evidence.read_text


def tokens_kv(line):
    return dict(t.split("=", 1) for t in line.split()[1:] if "=" in t)


def sim_section_problems(name, sec, log, fixtures, sections):
    """Rule 8 for one simd section; returns problems (strings)."""
    label = name[len("simd."):]
    scen, replay = SIM_SECTIONS[label]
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
        diff = {k: (s.get(k), v) for k, v in counts.items() if s.get(k) != v}
        if diff:
            p.append("%s: SUMMARY disagrees with the section or is incomplete: %s" % (name, diff))
    return p


def walls(sec):
    return [int(l.split()[-1]) for l in sec["lines"] if l.startswith("TRACE ")]


def sim_problems(log, man_text):
    """Rule 8 (sim acceptance runs)."""
    fixtures = {f: h for h, f in FIXTURE_RE.findall(man_text)}
    sections = {n: s for n, s in log.sections.items() if evidence.is_simd_section(n)}
    p = []
    want = {"simd." + l for l in SIM_SECTIONS}
    for n in sorted(set(sections) - want):
        p.append("unexpected simd section %s" % n)
    for n in sorted(want - set(sections)):
        p.append("missing simd section %s" % n)
    for n in sorted(want & set(sections)):
        p += sim_section_problems(n, sections[n], log, fixtures, sections)
    if p:
        return p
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
    return p


def check_run(run_dir, locks_dir, acceptance, suite):
    spec = SPECS[suite]
    program, tests = spec["program"], spec["tests"]
    problems = evidence.run_problems(run_dir, locks_dir)
    man_text = read(os.path.join(run_dir, "deploy-manifest.txt")) or ""
    for b in spec["binaries"]:
        if not re.search(r"(?m)^[0-9a-f]{64}  stage/bin/%s$" % re.escape(b), man_text):
            problems.append("manifest has no sha256 for %s" % b)
    for f in spec["fixtures"]:
        if not re.search(r"(?m)^[0-9a-f]{64}  stage/fixtures/%s$" % re.escape(f), man_text):
            problems.append("manifest has no sha256 for fixture %s" % f)

    dumps = read(os.path.join(run_dir, "dumps.txt")) or ""
    for b in spec["binaries"]:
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
        if acceptance and (total, npass, nfail, ninc) != (len(tests), len(tests), 0, 0):
            problems.append("acceptance run needs TESTS total=%d pass=%d fail=0 inconclusive=0, has total=%d "
                            "pass=%d fail=%d inconclusive=%d" % (len(tests), len(tests), total, npass, nfail, ninc))
    end_rc = sec["rc"] if sec else None
    if len(log.done) == 1:
        if log.done[0] != end_rc:
            problems.append("DONE rc=%d but END %s rc=%s" % (log.done[0], program, end_rc))
        if acceptance and log.done[0] != 0:
            problems.append("acceptance run needs DONE rc=0, has DONE rc=%d" % log.done[0])
    if suite == "sim" and acceptance:
        problems += sim_problems(log, man_text)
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
    runs = sorted(d for d in os.listdir(a.runs_dir) if RUN_RE.match(d) and (not a.only or d in a.only))
    if a.only and set(a.only) - set(runs):
        print("a6_check: not found or not a target-test or sim run: %s" % ", ".join(sorted(set(a.only) - set(runs))))
        return 1
    acceptance = [r for r in runs if RUN_RE.match(r).group(2) is None]
    if not acceptance:
        print("A6 FAIL: no target-test run found and no sim run found in %s (mutant runs alone are not acceptance "
              "evidence)" % a.runs_dir)
        return 1
    failed = 0
    for r in runs:
        m = RUN_RE.match(r)
        suite, mutant = m.group(1), m.group(2)
        label = "mutant %s, record only" % mutant if mutant else "acceptance"
        probs = check_run(os.path.join(a.runs_dir, r), a.locks, mutant is None, suite)
        if probs:
            failed += 1
            print("A6 FAIL run=%s (%s)" % (r, label))
            for p in probs:
                print("  - %s" % p)
        else:
            print("A6 PASS run=%s (%s)" % (r, label))
    print("A6 %s (%d run(s) checked, %d failed)" % ("FAIL" if failed else "PASS", len(runs), failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
