#!/usr/bin/env python3
"""checker-v8-pre's run gate: host/a6_check.py with the section forms of T-12 (T-12 step 2; R385 item 1; plan section 3,
the host/a6_check.py row; docs/checker-rules-v8.md, "When the answer is INCONCLUSIVE", the run gate). Working name
checker-v8-pre: not a tag, not frozen; engineering output, not published (R187).

host/a6_check.py is unchanged beside this file (the baseline guards it and checker-v7's records pin it). This file holds
what the T-07, 2D and allowance forms change in its rules 8 and 10, and runs a6 with them:

    python3 -I host/a6_forms8.py RUNS_DIR [--only RUN] ...     (host/a6_check.py's arguments and output)

That is a private copy of host/a6_check.py (its own globals; an import of host/a6_check.py elsewhere is not touched)
whose `evidence` is host/evidence8.py and whose sim_section_problems, format_problems and stall_summary_problems are
this file's. On a section of a committed form each of the three is host/a6_check.py's own, called from a second
private copy that nothing changes, so a committed-form section is judged exactly as a6 judges it. At the swap after
T-12b host/a6_check.py takes these functions (plan section 1). Rule 9's replay driver by form is step 3's.

The new forms, from docs/trace-format.md ("The T-07 form", "Faults new in v5 in the T-07 form", "F8, HAM and the
runner", "The 2D form", "REJECT and the allowance records"):
  - rule 8: the section's form (host/evidence8.section_form; a mixed section is a problem by name); LAUNCH once, right
    after SCENARIO (and REPLAY); TRACE ticks 0 .. ticks_total once each with the form's width (12 fields in 1D, 50 in
    2D); CYCLE k once for each tick, right after TRACE k; SUMMARY once, last, its counts the section's (the T-03a
    counts: a T-07-form section's SUMMARY has log= and fault=); REJECT lines at most SUMMARY's reject_total;
  - rule 10: the forms of LAUNCH, CYCLE, REJECT, FAULT F5 (delay_max), F6, F7 and F8, and SUMMARY's keys (with
    reject_total between max_lateness_ns and lost, or without it); SCENARIO's repeated keys other than obstacle,
    log_delay and lidar_age (D7.7, the one exception); STALL against the TRACE gaps, and SUMMARY's max_lateness_ns and
    contact recomputed, with the CONTACT lines (in 2D up to 17, the first at the contact tick, none before it).
"""

import importlib.util
import os
import re
import sys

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
            if not m or m.group(4) not in REJECT_REASONS[m.group(3)] or (m.group(3) == "scan" and form != "2d"):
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


def stall_summary_problems(name, lines):
    """Rule 10, acceptance runs: a6's own on a committed form. On the new forms: STALL lines against the TRACE gaps,
    and SUMMARY's max_lateness_ns and contact recomputed with the CONTACT lines (the SUMMARY line's form is checked with
    the whole section, so that the recompute is not skipped)."""
    form, _ = evidence8.section_form(lines)
    if form not in ("t07", "2d"):
        return A6.stall_summary_problems(name, lines)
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


def gate(name="a6_check_v8pre_gate"):
    """A private copy of host/a6_check.py with host/evidence8.py and this file's rules 8 and 10."""
    mod = load_a6(name)
    mod.evidence = evidence8
    mod.sim_section_problems = sim_section_problems
    mod.format_problems = format_problems
    mod.stall_summary_problems = stall_summary_problems
    return mod


def main(argv):
    return gate().main(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
