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
Any missing item fails A6 for that run; never PASS on missing evidence.

Usage: a6_check.py RUNS_DIR [--only RUN_ID ...] [--locks DIR]   (DIR holds the lab's locks; default locks/)
Exit 0 = A6 PASS (at least one acceptance run checked, every checked run passes); 1 = FAIL; 2 = bad arguments.
"""

import argparse
import atexit
import os
import re
import subprocess
import sys
import tempfile

# python3 -I leaves this script's folder off sys.path; add it (never the cwd) for the shared checks.
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import evidence  # noqa: E402
import src_stamp  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
DRIVER = "tests/host/sim_replay.c"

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
SUMMARY_VALUE = {"contact": r"\d+|none", "max_lateness_ns": r"-?\d+", "complete": r"[01]"}
STALL_RE = re.compile(r"^STALL (\d+) (\d+)\.(\d{3})$")
REPLAYED = ("TRACE ", "CONTACT ", "STALL ", "SUMMARY ", "WRITER ", "ACCEPT ")
RULE9_INFO = {}                    # run name -> the rule 9 line printed with its verdict (R40: names the driver)
read = evidence.read_text


def tokens_kv(line):
    return dict(t.split("=", 1) for t in line.split()[1:] if "=" in t)


def sim_section_problems(name, sec, log, fixtures, sections):
    """Rule 8 for one simd section; returns problems (strings)."""
    label = name[len("simd."):]
    scen, replay = ALL_SECTIONS[label]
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


def format_problems(name, lines):
    """Rule 10, every sim run: STALL and SUMMARY lines are well formed."""
    p = []
    for line in lines:
        if line.startswith("STALL ") and not STALL_RE.match(line):
            p.append("%s: malformed STALL line %r" % (name, line))
        if line.startswith("SUMMARY "):
            toks = line.split()[1:]
            if [x.split("=", 1)[0] for x in toks] != list(SUMMARY_KEYS) or any("=" not in x for x in toks):
                p.append("%s: SUMMARY does not have exactly the fields %s in order" % (name, " ".join(SUMMARY_KEYS)))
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


def replay_problems(run_name, sections, man_text):
    """Rule 9 (sim acceptance runs): every section is what the run commit's core computes from its inputs."""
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
            alog = [l for l in lines if l.startswith(("WRITER ", "ACCEPT "))]
            source = ALL_SECTIONS.get(label, (None, None))[1]
            if source is not None:
                if source.startswith("live:"):
                    want = [l for l in sections.get("simd." + source[5:], {"lines": []})["lines"]
                            if l.startswith(("WRITER ", "ACCEPT "))]
                else:
                    try:
                        text = git("show", "%s:target/tests/fixtures/%s" % (commit, source)).decode("latin-1")
                    except RuntimeError:
                        text = ""
                    want = [l.rstrip("\r") for l in text.split("\n") if l.strip() and not l.startswith("#")]
                if alog != want:
                    p.append("rule 9: %s's WRITER/ACCEPT lines are not its replay source %s (%s)" % (
                        name, source[5:] + "'s" if source.startswith("live:") else source, first_difference(alog, want)))
            files = {}
            for key, text in (("scn", scen.decode("latin-1")), ("log", "".join(l + "\n" for l in alog)),
                              ("walls", "".join(l.split()[-1] + "\n" for l in lines if l.startswith("TRACE ")))):
                files[key] = os.path.join(d, "%s.%s" % (label, key))
                with open(files[key], "w", encoding="latin-1") as f:
                    f.write(text)
            run_lines = [l for l in lines if l.startswith(REPLAYED)]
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


def check_run(run_dir, locks_dir, acceptance, suite):
    spec = SPECS[suite]
    program, tests = spec["program"], spec["tests"]
    problems = evidence.run_problems(run_dir, locks_dir)
    man_text = read(os.path.join(run_dir, "deploy-manifest.txt")) or ""
    for b in spec["binaries"]:
        if not re.search(r"(?m)^[0-9a-f]{64}  stage/bin/%s$" % re.escape(b), man_text):
            problems.append("manifest has no sha256 for %s" % b)
    extra = tuple(s for s, _ in EARLY_SECTIONS.values()) if suite == "sim" and has_s2_early(man_text) else ()
    for f in spec["fixtures"] + extra:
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
    if suite == "sim":
        for n, s in sorted(log.sections.items()):
            if evidence.is_simd_section(n):
                problems += format_problems(n, s["lines"])
    if suite == "sim" and acceptance:
        problems += sim_problems(log, man_text, os.path.basename(os.path.normpath(run_dir)))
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
        if r in RULE9_INFO:
            print("  %s" % RULE9_INFO[r])
    print("A6 %s (%d run(s) checked, %d failed)" % ("FAIL" if failed else "PASS", len(runs), failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
