#!/usr/bin/env python3
"""checker-v8-pre's run gate: host/a6_check.py with the section forms of T-12 (T-12 steps 2 and 3; R385 item 1; plan
section 3, the host/a6_check.py row; docs/checker-rules-v8.md, "When the answer is INCONCLUSIVE", the run gate).
Working name checker-v8-pre: not a tag, not frozen; engineering output, not published (R187).

host/a6_check.py is unchanged beside this file (the baseline guards it and checker-v7's records pin it). This file holds
what the T-07, 2D and allowance forms change in its rules 8 and 10, and runs a6 with them:

    python3 -I host/a6_forms8.py RUNS_DIR [--only RUN] ...     (host/a6_check.py's arguments and output)
    python3 -I host/a6_forms8.py RUNS_DIR [--only RUN] ... --ancestry   (and each run's ancestry line, T-12b step 6)

That is a private copy of host/a6_check.py (its own globals; an import of host/a6_check.py elsewhere is not touched)
whose `evidence` is host/evidence8.py and whose sim_section_problems, format_problems, stall_summary_problems and
replay_problems are this file's. On a section of a committed form each of the four is host/a6_check.py's own, called
from a second private copy that nothing changes, so a committed-form section is judged as a6 judges it, with two
additions: rule 10's SUMMARY recompute, which a6 skips on every T-03a-form section, runs here (R386 item 2; T-12b
step 10a; committed_summary_problems()); and rule 9's replay under a perfect 10 ms clock compares the determinism
claim's lines, claim(), where a6 compares the plant fields (R400 item 1; T-12b step 10b; a third private copy, A6R,
whose plant() is claim()). At the swap after T-12b host/a6_check.py takes these functions (plan section 1).

The new forms, from docs/trace-format.md ("The T-07 form", "Faults new in v5 in the T-07 form", "F8, HAM and the
runner", "The 2D form", "REJECT and the allowance records"):
  - rule 8: the section's form (host/evidence8.section_form; a mixed section is a problem by name); LAUNCH once, right
    after SCENARIO (and REPLAY); TRACE ticks 0 .. ticks_total once each with the form's width (12 fields in 1D, 50 in
    2D); CYCLE k once for each tick, right after TRACE k; SUMMARY once, last, its counts the section's (the T-03a
    counts: a T-07-form section's SUMMARY has log= and fault=); REJECT lines at most SUMMARY's reject_total;
  - rule 10: the forms of LAUNCH, CYCLE, REJECT, FAULT F5 (delay_max), F6, F7 and F8, and SUMMARY's keys (with
    reject_total between max_lateness_ns and lost, or without it); SCENARIO's repeated keys other than obstacle,
    log_delay and lidar_age (D7.7, the one exception); STALL against the TRACE gaps, and SUMMARY's max_lateness_ns and
    contact recomputed, with the CONTACT lines (in 2D up to 17, the first at the contact tick, none before it); on
    a committed-form section, a6's own rule 10 and, where a6 skipped it, its SUMMARY recompute (R386 item 2);
  - rule 9 (step 3): a T-07-form or 2D section is replayed by tests/host/sim_replay2d.c (T-17, R361 item 3), built at
    HEAD against the run commit's core like a6's driver, from the fixture blob the manifest's stage_blob line names
    (else <commit>:target/tests/fixtures/, as a6 reads it); the compared lines are a6's kinds and LAUNCH, with CYCLE
    (the clock's), REJECT and CLIENT (live only) left out and SUMMARY compared without reject_total, which a replay
    prints as 0 (R374 item 2); one rule 9 line per driver used;
  - rule 9's second replay (step 10b; R400 item 1), both forms: under a perfect 10 ms clock it compares exactly the
    determinism claim's lines (docs/spec-v1.md Requirement 5.A; docs/trace-format.md's A2 claim, the same kinds, for
    the committed forms): every TRACE field but wall_ns, every CONTACT and FAULT line, and the WRITER, ACCEPT and LOG
    lines that with FAULT F2/F3 are the log's; STALL, wall_ns, SUMMARY (its max_lateness_ns among it), SCENARIO (its
    mode among it), LAUNCH, CYCLE, DENIED, CLIENT and REJECT are left out. The first replay, under the run's recorded
    wall times, is unchanged: it compares more than the claim (R400 item 1: it is never weakened).
"""

import atexit
import importlib.util
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import evidence8  # noqa: E402

A6_PATH = os.path.join(HERE, "a6_check.py")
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
    """A private copy of host/a6_check.py under `name`: its own module globals."""
    spec = importlib.util.spec_from_file_location(name, A6_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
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
    form, why = evidence8.section_form(lines)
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
    bad = [l for l in lines if not l.startswith(tuple(k + " " for k in evidence8.SIMD_KINDS))]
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
            alog = evidence8.accept_log(src["lines"]) if src else None
            want = (evidence8.sha_text(alog), str(alog.count("\n"))) if alog is not None else (None, None)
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
    form, _ = evidence8.section_form(lines)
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
    form, _ = evidence8.section_form(lines)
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
    committed = {n: s for n, s in sections.items() if evidence8.section_form(s["lines"])[0] == "committed"}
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
            if evidence8.sha_text(scen) != sc.get("sha256"):
                p.append("rule 9: %s: SCENARIO sha256=%s is not the staged %s's" % (name, sc.get("sha256"),
                                                                                  sc.get("file")))
                continue
            alog = [A6.strip_witness(l) for l in lines if evidence8.is_input_line(l)]
            source = (table or A6.ALL_SECTIONS).get(label, (None, None))[1]
            if source is not None:
                if source.startswith("live:"):
                    want = [A6.strip_witness(l) for l in sections.get("simd." + source[5:], {"lines": []})["lines"]
                            if evidence8.is_input_line(l)]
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
    """A private copy of host/a6_check.py with host/evidence8.py and this file's rules 8 and 10."""
    mod = load_a6(name)
    mod.evidence = evidence8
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
