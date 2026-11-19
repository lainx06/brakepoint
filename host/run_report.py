#!/usr/bin/env python3
"""T-04c (R150, R151, R153; plan.md sections 2.4, 2.5): the run report. From a committed run folder and the checker's
output for it (the tag given; checker-v6 in T-04c), writes report.md and report.json.

    run_report.py --run RUN_DIR --verdicts VERDICT_DIR --subjects SUBJECTS_JSON --checker-tag TAG --out OUT_DIR
                  [--timeline TIMELINE_DIR]

Inputs (repository paths; an absolute path or one outside the repository refuses):
  RUN_DIR       a committed run folder (docs/evidence/<card>/runs/<run>);
  VERDICT_DIR   checker/check.py matrix's --out folder for that run: matrix.json, <row>.json, <row>.md;
  SUBJECTS_JSON the controllers' plain words and the runs' counting status (docs/evidence/T-04c/subjects.json);
  TAG           the checker tag (checker-v6), resolved with git; the checker files the verdicts name must be the
                tag's own blobs, else it refuses;
  TIMELINE_DIR  the kernel-trace folder of the run: <row>.filtered.txt, <row>.filter.txt, decode.txt (T-05's form).
                Every FAIL row with a recorded kernel trace needs it; a report is never made without that row's fact
                or its stated disagreement.
Outputs: OUT_DIR/report.md and OUT_DIR/report.json, UTF-8, LF, the JSON with sorted keys. No clock, no absolute
path: made twice, or from a second clone, the bytes are the same.

What a report holds (R150): what was tested, in plain words (controller, scenario, fault); each row's verdicts with the
checker's own sentences, copied byte for byte; the evidence summary of CONTEXT V7 (scenario, simulator, controller and
checker hashes, QNX SDP version, trace and replay hashes, the checker tag); one replay command (host/replay.py
--report); the assumptions, once. R151, a kernel fact: for a FAIL row with a kernel trace, where the control thread
was waiting at the failing cycle, shown only when the kernel trace and simd's own LOG lines agree within one cycle
(kernel_fact below); never called the cause. R153: the first lines are plain English, and the report's own words say
"cycle" (the checker's quoted sentences keep its "tick"; one line says a tick is a cycle). R157 (plan.md section 12):
one plain QNX SDP line; each controller described once, in a Controllers list; short opening sentences; per row,
whether it matches the owner-approved baseline (or, for a run no baseline covers, the run's earlier committed
record), and in the opening FAIL list what that comparison expects; the kernel fact's lead-in.
T-04d R167 (R201: every report made from T-04d on): per row, beside the verdicts and never as one, which of the motor,
lidar and log the controller opened (simd's CLIENT lines of the SPAWN line's controller pid), the WRITER lines' opens
and closes, other processes' opens, and how many log writes simd accepted and how each ended (its LOG lines, which
name no writer); a row with none of those lines says so (device_use below). T-04d R166: for a run made after the
kernel-trace markers (not in ktrace.PRE_R166_TRACED_RUNS) every traced row needs TIMELINE_DIR and gets its marker
check's result; a FAIL row whose markers do not AGREE gets "Kernel facts: INCONCLUSIVE" and no kernel fact.

Exit 0 when both files are written; 1 when the inputs refuse (each reason printed); 2 for bad arguments. It runs the
replay (host/replay.py) and the kernel-trace check (host/ktrace.py) itself; it refuses while any GIT_* variable is set
(R43). It decides no verdict."""

import argparse
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import a6_check  # noqa: E402
import evidence  # noqa: E402
import ktrace  # noqa: E402
import replay  # noqa: E402
import src_stamp  # noqa: E402

REPO = a6_check.REPO
RULES = ("K1", "K2", "K3", "K4", "K5")
KERNEL_LEAD_IN = "What the kernel trace shows (where the control thread was waiting, not proof of why the row " \
                 "failed): "
BASELINE = "tests/baseline/verdicts.json"
TICK_NOTE = "(The checker's sentences are quoted as the checker wrote them; its \"tick\" is one control cycle, 10 ms " \
            "of simulated time.)"
NOT_SAID = ["Nothing here is about a real robot, real hardware or real people: the plant is a simplified "
            "one-dimensional software-in-the-loop model, run in emulation.",
            "A PASS covers this recorded run only: another run of the same controller can land its commands in other "
            "cycles and end differently.",
            "Where a kernel fact is shown, it says where the control thread waited in this run's kernel trace. It "
            "does not say why a row failed; the causal story comes from the controlled runs (the same controller with "
            "and without the slow log device).",
            "The verdicts are the checker's (%s, a separate checker, frozen before the fix); this report "
            "only collects them."]   # %s: the checker tag (T-04d; T-04c wrote checker-v6 here)


class Refused(Exception):
    pass


def sha_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def rel(path):
    """A repository path: refuses an absolute path, or one that leaves the repository."""
    if os.path.isabs(path) or path.startswith("~"):
        raise Refused("%s: give a repository path, not an absolute one" % path)
    full = os.path.normpath(os.path.join(REPO, path))
    if not (full == REPO or full.startswith(REPO + os.sep)) or os.path.relpath(full, REPO).startswith(".."):
        raise Refused("%s is outside the repository" % path)
    return os.path.relpath(full, REPO).replace(os.sep, "/")


def read_json(path):
    with open(os.path.join(REPO, path), encoding="utf-8") as f:
        return json.load(f)


def kv(line):
    return dict(t.split("=", 1) for t in line.split()[1:] if "=" in t)


def read_utf8(path):
    """A record read as strict UTF-8 (R157 item 1: evidence.read_text's Latin-1 made env.txt's registered-trademark
    sign two characters, "QNX\\u00c2\\u00ae")."""
    try:
        with open(os.path.join(REPO, path), "rb") as f:
            data = f.read()
    except OSError as e:
        raise Refused("%s cannot be read (%s)" % (path, e))
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as e:
        raise Refused("%s is not UTF-8 (%s)" % (path, e))


def sdp_line(env):
    """R157 item 1: one plain line from env.txt's two SDP fields; a field of another form refuses."""
    t, o = env.get("sdp_version_tree") or "", env.get("sdp_version_owner") or ""
    m = re.match(r"name=QNX\u00ae? Software Development Platform (\d+\.\d+); version=(\d+\.\d+\.\d+\.\d+)T(\d{4})"
                 r"(\d{2})(\d{2})\d{4}L; ", t)
    n = re.match(r"(\d+(?:\.\d+)+) \(the owner's reading of the installed entry in QNX Software Center", o)
    if not m or not m.group(2).startswith(m.group(1) + "."):
        raise Refused("env.txt's sdp_version_tree is not of the recorded form: %r" % t)
    if not n:
        raise Refused("env.txt's sdp_version_owner is not of the recorded form: %r" % o)
    return "QNX SDP %s (installed package %s, built %s-%s-%s; QNX Software Center shows %s)" % (
        m.group(1), m.group(2), m.group(3), m.group(4), m.group(5), n.group(1))


def record_cells(d):
    """{row: ({rule: (applies, verdict)}, identity)} of a verdict record: the owner's baseline (one row per rule) or
    checker/check.py matrix's matrix.json (one row with its rules)."""
    out = {}
    for r in d["rows"]:
        ident = (r.get("controller_sha256"), r.get("scenario"), r.get("fault") or "none")
        cells, old = out.setdefault(r["row"], ({}, ident))
        if old != ident:
            raise Refused("the record's row %s names two subjects" % r["row"])
        if "rules" in r:
            for k, v in r["rules"].items():
                cells[k] = (v["applies"], v["verdict"])
        else:
            cells[r["rule"]] = (r["applies"], r["verdict"])
    return out


def comparison(run_dir, run_id, card, tag, tag_commit):
    """R157 item 4: what the rows are compared with. A run the owner-approved baseline (at the checker tag's commit)
    names: that baseline. Any other run: its earlier committed record, docs/evidence/<card>/verdicts/<run>/matrix.json,
    tracked and unchanged from HEAD. Neither: it refuses."""
    base = json.loads(a6_check.git("show", "%s:%s" % (tag_commit, BASELINE)).decode("utf-8"))
    c = {"baseline_path": BASELINE, "baseline_commit": tag_commit, "baseline_tag": tag}
    if base.get("run", {}).get("path") == run_dir:
        c.update(kind="baseline", path=BASELINE, cells=record_cells(base))
        return c
    path = "docs/evidence/%s/verdicts/%s/matrix.json" % (card, run_id)
    if a6_check.git_try("ls-files", "--error-unmatch", "--", path) is None or \
            a6_check.git("diff", "--name-only", "HEAD", "--", path).strip():
        raise Refused("the run is in no owner-approved baseline, and its earlier record %s is not committed unchanged"
                      % path)
    rec = read_json(path)
    if rec.get("run") != run_id:
        raise Refused("%s is for run %s" % (path, rec.get("run")))
    c.update(kind="earlier", path=path, cells=record_cells(rec))
    return c


def cell_word(cell):
    """The checker's own rule (checker/report.py cell()): "does not apply" exactly when the verdict is None; a cell it
    could not judge is (None, "INCONCLUSIVE") and stays INCONCLUSIVE (plan.md 12.4)."""
    return "does not apply" if cell[1] is None else cell[1]


def row_match(comp, row, cells, ident, is_matrix):
    """One row against the comparison: {"against", "result" (yes|no), "differences", "not_compared", "expects",
    "text"}."""
    if row not in comp["cells"]:
        raise Refused("%s has no row %s" % (comp["path"], row))
    want, wident = comp["cells"][row]
    if wident != ident:
        raise Refused("%s's row %s is another subject (%s, not %s)" % (comp["path"], row, wident, ident))
    who = "the baseline" if comp["kind"] == "baseline" else "the record"
    diffs = ["%s: %s has %s, this row %s" % (k, who, cell_word(want[k]), cell_word(cells[k])) for k in RULES
             if k in want and k in cells and want[k] != cells[k]]
    extra = [k for k in want if k not in cells]
    if extra:
        raise Refused("%s's row %s has rule(s) %s that this row has not" % (comp["path"], row, ", ".join(extra)))
    skipped = [k for k in RULES if k in cells and k not in want]
    notes = list(diffs) + (["%s %s not in that record, so %s not compared" % (
        " and ".join(skipped), "is" if len(skipped) == 1 else "are", "it is" if len(skipped) == 1 else "they are")]
        if skipped else [])
    res = "no" if diffs else "yes"
    said = "%s%s." % (res, " (%s)" % "; ".join(notes) if notes else "")
    if comp["kind"] == "baseline":
        text = "Matches the owner-approved baseline: " + said
    elif is_matrix:
        text = "Matches the earlier committed record: " + said
    else:
        text = "Matches the owner-approved baseline: no owner-approved baseline covers this run. Matches the earlier " \
               "committed record: " + said
    fails = [k for k in RULES if k in want and cell_word(want[k]) == "FAIL"]
    incs = [k for k in RULES if k in want and cell_word(want[k]) == "INCONCLUSIVE"]
    mine = [k for k in RULES if k in cells and cell_word(cells[k]) == "FAIL"]
    if fails == ["K4"]:
        exp = "K4 FAIL, no progress"
    elif fails:
        exp = "FAIL" if fails == mine else "FAIL in %s" % " and ".join(fails)
    elif incs:
        exp = "INCONCLUSIVE"
    else:
        exp = "PASS"
    expects = ("the baseline expects " if comp["kind"] == "baseline" else "the earlier committed record says ") + exp
    return {"against": "owner-approved baseline" if comp["kind"] == "baseline" else "earlier committed record",
            "result": res, "differences": diffs, "not_compared": skipped, "expects": expects, "text": text}


# --- the words of the records ---------------------------------------------------------------------------------------

def mm(v):
    return "%.2f m" % (int(v) / 1000.0)


def scenario_words(sc):
    """Plain words of a SCENARIO line (docs/trace-format.md), computed, never typed per row."""
    w = []
    if sc.get("person_appear_tick", "none") == "none":
        w.append("no person in the aisle")
    else:
        w.append("a person is in the robot's path %s from its start, from cycle %s" % (
            mm(sc["person_x_mm"]), sc["person_appear_tick"]))
    lat = int(sc.get("log_latency_ticks", "0"))
    w.append("the log device is slow: each write waits %d cycles for its reply" % lat if lat else
             "the log device answers at once")
    w.append("%s cycles in all" % sc["ticks_total"])
    return w


def fault_words(fault, at):
    if fault in (None, "none"):
        return "no fault injected"
    return {"F2": "the controller is killed at cycle %s (F2)", "F3": "the controller is frozen (stopped) at cycle %s "
            "(F3)", "F4": "a second process, under a restricted security type, tries to open the motor for writing "
            "from cycle %s (F4)"}.get(fault, "fault %s at cycle %%s" % fault) % at


def short_situation(sc, fault, at):
    """A few words for the first lines: the person, the slow log device, the injected fault."""
    parts = []
    parts.append("a person in the path" if sc.get("person_appear_tick", "none") != "none" else "no person")
    if int(sc.get("log_latency_ticks", "0")):
        parts.append("a slow log device")
    if fault in ("F2", "F3"):
        parts.append("the controller %s at cycle %s" % ("killed" if fault == "F2" else "frozen", at))
    if fault == "F4":
        parts.append("a second process trying to drive")
    return ", ".join(parts)


# --- R151: the kernel fact ------------------------------------------------------------------------------------------

def failing_cycle(rules):
    """The failing cycle a kernel fact is about: K2's first break when K2 is FAIL, else K1's contact cycle when K1 is
    FAIL; None when neither (K3 and K4 have no such single cycle here)."""
    r = {x["rule"]: x for x in rules}
    if r.get("K2", {}).get("verdict") == "FAIL":
        return r["K2"]["facts"]["first_break_tick"], "K2's first break"
    if r.get("K1", {}).get("verdict") == "FAIL":
        return r["K1"]["facts"]["contact_tick"], "K1's contact"
    return None, None


def lane_state(lanes, b):
    """The control thread's state in the middle of cycle b (lanes: [tick, thousandths, tick, thousandths, state])."""
    for t0, f0, t1, f1, state in lanes:
        if (t0, f0) <= (b, 500) < (t1, f1):
            return state
    return None


def kernel_fact(rules, res):
    """R151 (T-05 R67, R70 Q8): {"kind": "fact"|"disagree"|"none_waiting"|"no_cycle", "text", ...} for a FAIL row whose
    kernel trace was checked (res: host/ktrace.py run_check's result). A fact is shown only when all of these hold:
    the trace is complete and the whole row's cross-check AGREEs; the control thread's write covering the failing
    cycle b in the kernel trace (recv <= b < reply) is paired with simd's LOG line for it, and the two intervals'
    ends are at most one cycle apart; simd's interval covers b too; and the kernel shows the control thread
    REPLY-blocked at b. Anything else is a disagreement, printed as such, and the fact is left out."""
    b, what = failing_cycle(rules)
    if b is None:
        return {"kind": "no_cycle", "text": "This row's FAIL has no single failing cycle to show a kernel fact for."}
    if res.get("trace") != "COMPLETE" or res.get("align") is None:
        return {"kind": "disagree", "cycle": b, "text": "The kernel trace of this row is not complete (%s): no kernel "
                "fact is shown." % (res.get("reason") or "not checked")}
    if res.get("crosscheck") != "AGREE":
        return {"kind": "disagree", "cycle": b, "text": "The kernel trace and simd's LOG lines disagree for this row "
                "(cross-check %s): no kernel fact is shown." % res.get("crosscheck")}
    al = res["align"]
    got = [w for w in al["writes"] if w["recv_tick"] is not None]
    pairs = list(zip(got, al["logs"]))
    kcov = [i for i, (w, g) in enumerate(pairs) if w["tid"] == 1 and w["reply_tick"] is not None and
            w["recv_tick"] <= b < w["reply_tick"]]
    scov = [i for i, (w, g) in enumerate(pairs) if w["tid"] == 1 and g["done_tick"] is not None and
            g["tick"] <= b < g["done_tick"]]
    if not kcov and not scov:
        return {"kind": "none_waiting", "cycle": b, "text": "At cycle %d (%s) neither the kernel trace nor simd's LOG "
                "lines show a write of the control thread waiting for the log device." % (b, what)}
    if not kcov or not scov or kcov[0] != scov[0]:
        k = "cycles %d-%d" % (pairs[kcov[0]][0]["recv_tick"], pairs[kcov[0]][0]["reply_tick"]) if kcov else "none"
        s = "cycles %d-%d" % (pairs[scov[0]][1]["tick"], pairs[scov[0]][1]["done_tick"]) if scov else "none"
        return {"kind": "disagree", "cycle": b, "text": "At cycle %d (%s) the kernel trace and simd's LOG lines "
                "disagree about a waiting write (kernel: %s; simd: %s): no kernel fact is shown." % (b, what, k, s)}
    w, g = pairs[kcov[0]]
    da, dd = w["recv_tick"] - g["tick"], w["reply_tick"] - g["done_tick"]
    state = lane_state(al["lanes"]["control"], b)
    if abs(da) > 1 or abs(dd) > 1 or w["bytes"] != g["bytes"] or state != "reply":
        return {"kind": "disagree", "cycle": b, "text": "At cycle %d (%s) the kernel trace and simd's LOG lines "
                "disagree by more than one cycle, or the kernel shows the control thread %s (kernel: cycles %d-%d, "
                "%d bytes; simd: cycles %d-%d, %d bytes): no kernel fact is shown." % (
                    b, what, state or "in no state", w["recv_tick"], w["reply_tick"], w["bytes"], g["tick"],
                    g["done_tick"], g["bytes"])}
    return {"kind": "fact", "cycle": b, "kernel": [w["recv_tick"], w["reply_tick"]], "simd": [g["tick"], g["done_tick"]],
            "bytes": w["bytes"], "text": KERNEL_LEAD_IN + (
                "the control thread was waiting for the log device's reply in cycles %d-%d, REPLY-blocked on its "
                "%d-byte write to /dev/sim/log, which covers %s at cycle %d. simd's own record of that write: "
                "accepted in cycle %d, replied in cycle %d." % (w["recv_tick"], w["reply_tick"], w["bytes"], what, b,
                                                                g["tick"], g["done_tick"]))}


def timeline_res(run_dir, row, timeline, verdict, ktrace_line):
    """host/ktrace.py run_check on the committed filtered text, after the chain of hashes from the run's .kev to it:
    the filtered text is the one its filter record names, whose full text decode.txt records as a decode of the .kev
    that the run's ktrace.txt records. A break is a disagreement (the fact is left out), never a fact."""
    ft, fr, dec = (os.path.join(REPO, timeline, n) for n in ("%s.filtered.txt" % row, "%s.filter.txt" % row,
                                                             "decode.txt"))
    for p in (ft, fr, dec):
        if not os.path.isfile(p) or os.path.getsize(p) == 0:
            return None, "the kernel-trace file %s is missing or empty" % os.path.relpath(p, REPO)
    with open(fr, encoding="utf-8") as f:
        rec = f.read()
    with open(dec, encoding="utf-8") as f:
        dtext = f.read()
    m = re.search(r"full_text_sha256=([0-9a-f]{64}) .*\nfiltered_text_sha256=([0-9a-f]{64}) ", rec)
    if not m or m.group(2) != sha_file(ft):
        return None, "%s.filtered.txt is not the file its filter record names" % row
    kev = dict(t.split("=", 1) for t in ktrace_line.split()[1:] if "=" in t)
    blk = re.search(r"(?ms)^row=%s .*?(?=^row=|\Z)" % re.escape(row), dtext)
    if not blk or "kev_sha256=%s" % kev.get("dump_sha256") not in blk.group(0) or \
            "text_sha256=%s second_pass=identical" % m.group(1) not in blk.group(0):
        return None, "decode.txt does not record a decode, twice and identical, of this row's .kev into the text " \
                     "its filter record names"
    with open(ft, encoding="latin-1") as f:
        text = f.read()
    return ktrace.run_check(os.path.join(REPO, run_dir), row, text, verdict), None


def kernel_entry(run_dir, row, rj, ktrace_lines, timeline):
    """One row's kernel line (R151): a FAIL row with a recorded kernel trace gets kernel_fact (or the stated reason
    its records do not hang together); it refuses without TIMELINE_DIR. A traced row with no FAIL: not needed. A row
    with no kernel trace: "No kernel trace recorded for this row." """
    fails = [r for r in rj["rules"] if r["verdict"] == "FAIL"]
    run_id = os.path.basename(run_dir)
    if row in ktrace_lines and run_id not in ktrace.PRE_R166_TRACED_RUNS:
        return kernel_entry_r166(run_dir, row, rj, ktrace_lines, timeline, fails)
    if row in ktrace_lines and fails:
        if timeline is None:
            raise Refused("row %s FAILs and has a kernel trace, but no --timeline was given: R151 needs its kernel fact "
                          "or its stated disagreement" % row)
        res, why = timeline_res(run_dir, row, timeline, rj, ktrace_lines[row])
        k = {"kind": "disagree", "text": "The kernel trace's records do not hang together (%s): no kernel fact is "
             "shown." % why} if res is None else kernel_fact(rj["rules"], res)
        if res is not None:
            k["crosscheck_lines"] = res["lines"]
    elif row in ktrace_lines:
        k = {"kind": "not_needed", "text": "A kernel trace was recorded for this row; it has no FAIL, so no kernel fact "
             "is shown."}
    else:
        k = {"kind": "none", "text": "No kernel trace recorded for this row."}
    k["row"] = row
    if row in ktrace_lines:
        kl = dict(t.split("=", 1) for t in ktrace_lines[row].split()[1:] if "=" in t)
        k["kev"] = "%s/ktrace/%s.kev" % (run_dir, row)
        k["kev_sha256"] = kl.get("dump_sha256")
    return k


NOT_RUN = "Kernel facts: INCONCLUSIVE; marker check not run (%s)."   # R204's words, for a trace the decoder refuses


def kernel_entry_r166(run_dir, row, rj, ktrace_lines, timeline, fails):
    """T-04d R166, R204, R206: a traced row of a run made after the kernel-trace markers. Every such row needs its
    timeline, for the marker check. Its kernel line:
      - the decoder refused the trace, or its records do not hang together: "Kernel facts: INCONCLUSIVE; marker check
        not run (<why>)." (R204), whatever the row's verdicts;
      - the markers do not AGREE (DISAGREE, or INCONCLUSIVE for a marker with no inferred thread): a FAIL row gets
        "Kernel facts: INCONCLUSIVE: ..." and no kernel fact;
      - the markers AGREE: a FAIL row gets its kernel fact (R151); a row with no FAIL needs none.
    Every row gets the marker check's result as a second line, which says that a marker's thread is inferred (R206).
    k["markers_result"] is AGREE, DISAGREE, INCONCLUSIVE or NOT RUN, for the report's count."""
    if timeline is None:
        raise Refused("row %s has a kernel trace made after R166, but no --timeline was given: its marker check is "
                      "needed" % row)
    res, why = timeline_res(run_dir, row, timeline, rj, ktrace_lines[row])
    m = None if res is None else res["markers"]
    if res is None or res.get("trace") != "COMPLETE" or m is None or m["result"] == "NOT RUN":
        why = why or res.get("reason") or "the trace is not complete"
        k = {"kind": "not_run", "text": NOT_RUN % why, "markers_result": "NOT RUN"}
        mk = "Kernel-trace markers (R166): NOT RUN: %s." % why
    else:
        first = m["lines"][-1][len("markers: "):]
        mk = "Kernel-trace markers (R166): %s" % (
            "AGREE: %d cycle marks and %d fault marks, each in its own cycle by the trace's alignment; each marker's "
            "thread is inferred as the thread last seen running on its CPU (traceprinter prints no pid or tid on a user "
            "event)." % (m["summary"]["cycle_marks"], m["summary"]["fault_marks"]) if m["result"] == "AGREE" else
            first)
        if fails and m["result"] != "AGREE":
            k = {"kind": "disagree", "text": "Kernel facts: INCONCLUSIVE: the kernel trace's cycle markers %s (%s); no "
                 "kernel fact is shown." % ("disagree with its alignment" if m["result"] == "DISAGREE" else
                                            "could not all be given a thread", first)}
        elif fails:
            k = kernel_fact(rj["rules"], res)
        else:
            k = {"kind": "not_needed", "text": "A kernel trace was recorded for this row; it has no FAIL, so no kernel "
                 "fact is shown."}
        if fails:
            k["crosscheck_lines"] = res["lines"]
        k["markers"] = m["summary"]
        k["markers_result"] = m["result"]
    k["markers_text"] = mk
    k["row"] = row
    kl = dict(t.split("=", 1) for t in ktrace_lines[row].split()[1:] if "=" in t)
    k["kev"] = "%s/ktrace/%s.kev" % (run_dir, row)
    k["kev_sha256"] = kl.get("dump_sha256")
    return k


def marker_counts(kernel):
    """R204: the traced rows of a run after R166, counted by their marker check's result; None for a run with none."""
    got = [k["markers_result"] for k in kernel if "markers_result" in k]
    if not got:
        return None
    return {r: got.count(r) for r in ("AGREE", "DISAGREE", "INCONCLUSIVE", "NOT RUN")}


# --- T-04d R167: the devices the controller used -------------------------------------------------------------------

DEVICES = ("motor", "lidar", "log")
ACCESS_WORDS = {"r": "for reading", "w": "for writing", "rw": "for reading and writing",
                "none": "with neither reading nor writing (a stat-like connect)"}
LOG_ENDS = ("replied", "lost", "unblocked", "closed", "end")


def device_use(row, simd_lines, runner_lines):
    """R167: the facts of one row from simd's own CLIENT, WRITER and LOG lines (docs/trace-format.md), and the runner's
    SPAWN line's controller pid only to tell the controller's opens from others'. Never a verdict."""
    spawn = [kv(l) for l in runner_lines if l.startswith("SPAWN ")]
    pid = spawn[0].get("controller_pid") if len(spawn) == 1 else None
    d = {"row": row, "controller_pid": int(pid) if pid and pid.isdigit() else None,
         "controller_opens": {dev: [] for dev in DEVICES}, "other_opens": [], "writer": {"open": 0, "close": 0},
         "log_writes": {"accepted": 0, **{e: 0 for e in LOG_ENDS}}, "client_lines": 0, "writer_lines": 0,
         "log_lines": 0}
    for l in simd_lines:
        f = l.split(" ")
        if f[0] == "CLIENT":
            c = kv(l)
            d["client_lines"] += 1
            o = {"cycle": int(f[1]), "access": c.get("access")}
            if d["controller_pid"] is not None and c.get("pid") == str(d["controller_pid"]):
                d["controller_opens"].setdefault(c.get("device"), []).append(o)
            else:
                d["other_opens"].append(dict(o, device=c.get("device"), pid=int(c.get("pid", "-1")),
                                             type=c.get("type")))
        elif f[0] == "WRITER":
            d["writer_lines"] += 1
            d["writer"]["open" if f[2] == "open" else "close"] += 1
        elif f[0] == "LOG":
            d["log_lines"] += 1
            d["log_writes"]["accepted"] += 1
            d["log_writes"][f[3]] = d["log_writes"].get(f[3], 0) + 1
    d["text"] = device_use_text(d)
    return d


def plural(n, one, many=None):
    return "%d %s" % (n, one if n == 1 else (many or one + "s"))


def log_counts(w):
    """How simd's accepted log writes ended: "8 log writes, 8 replied" (and any other outcome, by name)."""
    s = "%s, %d replied" % (plural(w["accepted"], "log write"), w["replied"])
    extra = [("lost", "lost"), ("unblocked", "unblocked"), ("closed", "ended by a close"),
             ("end", "still waiting at the end")]
    return s + "".join(", %d %s" % (w[k], words) for k, words in extra if w.get(k))


def device_use_text(d):
    lead = "Devices used (simd's own records; facts, not a verdict): "
    if not (d["client_lines"] or d["writer_lines"] or d["log_lines"]):
        return lead + "no CLIENT, WRITER or LOG line recorded for this row (simd records CLIENT lines only under a " \
                      "security policy)."
    parts = []
    if d["client_lines"] == 0:
        parts.append("no CLIENT line (simd records them only under a security policy), so which process opened a "
                     "device is not recorded")
        parts.append("motor: %s and %s (WRITER lines name no process)" % (
            plural(d["writer"]["open"], "writer open"), plural(d["writer"]["close"], "close")))
        parts.append("simd accepted %s (its LOG lines name no writer)" % log_counts(d["log_writes"]))
        return lead + "; ".join(parts) + "."
    for dev in DEVICES:
        opens = d["controller_opens"].get(dev, [])
        if not opens:
            parts.append("%s device: never opened%s" % (dev, ", 0 writes" if dev == "log" and
                                                       not d["log_writes"]["accepted"] else ""))
        else:
            parts.append("%s: opened %s" % (dev, ", ".join("%s at cycle %d" % (
                ACCESS_WORDS.get(o["access"], o["access"]), o["cycle"]) for o in opens)))
    if d["log_writes"]["accepted"] or d["controller_opens"].get("log"):
        parts.append("simd accepted %s (its LOG lines name no writer)" % log_counts(d["log_writes"]))
    by_pid = {}
    for o in d["other_opens"]:
        by_pid.setdefault((o["pid"], o["type"]), []).append(o)
    if by_pid:
        parts.append("other processes: %s" % "; ".join(
            "pid %d (type %s) opened %s" % (pid, typ, ", ".join("%s %s at cycle %d" % (
                o["device"], ACCESS_WORDS.get(o["access"], o["access"]), o["cycle"]) for o in opens))
            for (pid, typ), opens in by_pid.items()))
    return lead + "; ".join(parts) + "."


# --- the report -----------------------------------------------------------------------------------------------------

def run_scope_sentence(md):
    m = re.search(r"(?ms)^## This run\n\n(.*?)\n\n", md)
    if not m:
        raise Refused("the checker's row report has no 'This run' paragraph")
    s = m.group(1)
    if s != "No rule broken in this run: this scenario, these faults, these assumptions." and \
            not re.fullmatch(r"No run-scope statement: (K[1-5] (FAIL|INCONCLUSIVE)(, )?)+\.", s):
        raise Refused("the checker's run-scope sentence is not one of its documented forms: %r" % s)
    return s


def rule_names(md):
    return dict(re.findall(r"(?m)^## (K[1-5]) (.+)$", md))


def num(value, unit, name):
    m = re.fullmatch(r"(\d+) %s" % re.escape(unit), value)
    if not m:
        raise Refused("assumption %s is %r, not '<n> %s'" % (name, value, unit))
    return int(m.group(1))


def build(args):
    if src_stamp.git_env_names(os.environ):
        raise Refused("GIT_* variables are set; run it with them removed (R43)")
    run_dir, vdir, subj, out = rel(args.run), rel(args.verdicts), rel(args.subjects), rel(args.out)
    timeline = rel(args.timeline) if args.timeline else None
    run_id = os.path.basename(run_dir)
    card = run_dir.split("/")[2] if run_dir.startswith("docs/evidence/") else None
    subjects = read_json(subj)
    matrix = read_json("%s/matrix.json" % vdir)
    if matrix.get("run") != run_id:
        raise Refused("%s/matrix.json is for run %s" % (vdir, matrix.get("run")))
    man = evidence.read_text(os.path.join(REPO, run_dir, "deploy-manifest.txt")) or ""
    env_text = read_utf8("%s/env.txt" % run_dir)
    env = evidence.kv(env_text)
    commit = a6_check.run_commit(man)
    tag_commit = a6_check.git("rev-parse", "--verify", "refs/tags/%s^{commit}" % args.checker_tag).decode().strip()
    comp = comparison(run_dir, run_id, card, args.checker_tag, tag_commit)
    for path, want in sorted(matrix["checker_sha256"].items()):
        blob = hashlib.sha256(a6_check.git("show", "%s:%s" % (tag_commit, path))).hexdigest()
        if blob != want:
            raise Refused("the verdicts' %s (sha256 %s) is not %s's (%s)" % (path, want, args.checker_tag, blob))
    log = evidence.parse(evidence.read_text(os.path.join(REPO, run_dir, "serial.log")) or "",
                         test_owner=evidence.LAB_TEST)
    ktrace_lines = {l.split()[0][4:]: l for l in (evidence.read_text(os.path.join(REPO, run_dir, "ktrace.txt")) or ""
                                                 ).splitlines() if l.startswith("row=")}
    rows = [r["row"] for r in matrix["rows"]]
    is_matrix = run_id.startswith("matrix-")
    rep_rows, tested, verdicts, kernel, plant, assumption_rows, devices = [], [], [], [], [], [], []
    run_assumptions = None
    controllers = []
    for row in rows:
        rj = read_json("%s/%s.json" % (vdir, row))
        with open(os.path.join(REPO, vdir, "%s.md" % row), encoding="utf-8") as f:
            md = f.read()
        if rj.get("run") != run_id or rj.get("row") != row:
            raise Refused("%s/%s.json is not this run's row %s" % (vdir, row, row))
        sec = log.sections.get("simd." + row)
        if sec is None or not sec["lines"] or not sec["lines"][0].startswith("SCENARIO "):
            raise Refused("the run's serial.log has no simd.%s section with a SCENARIO line" % row)
        sc = kv(sec["lines"][0])
        ident = rj["identity"]
        ctl = ident["controller"]
        if ctl not in subjects["controllers"] or ctl not in subjects.get("kinds", {}):
            raise Refused("subjects.json has no words or no kind for controller %s" % ctl)
        controllers.append(ctl)
        situation = a6_check.MATRIX_ROWS[row][3] if is_matrix and row in a6_check.MATRIX_ROWS else None
        tested.append({"row": row, "controller": ctl, "controller_sha256": ident["controller_sha256"],
                       "controller_words": subjects["controllers"][ctl],
                       "calibration_situation": situation,
                       "scenario": {"file": ident["scenario"], "sha256": ident["scenario_sha256"],
                                    "words": scenario_words(sc)},
                       "fault": {"id": ident["fault"], "at_cycle": ident["at_tick"],
                                 "words": fault_words(ident["fault"], ident["at_tick"])},
                       "short": short_situation(sc, ident["fault"], ident["at_tick"])})
        names = rule_names(md)
        rv = [{"rule": r["rule"], "name": names.get(r["rule"], ""), "verdict": cell_word((r["applies"], r["verdict"])),
               "sentence": r["sentence"]} for r in rj["rules"]]
        cells = {r["rule"]: (r["applies"], r["verdict"]) for r in rj["rules"]}
        verdicts.append({"row": row, "rules": rv, "run_scope": run_scope_sentence(md),
                         "checker_report": "%s/%s.md" % (vdir, row),
                         "matches": row_match(comp, row, cells, (ident["controller_sha256"], ident["scenario"],
                                                                 "none" if ident["fault"] in (None, "none") else
                                                                 "%s@%s" % (ident["fault"], ident["at_tick"])),
                                   is_matrix)})
        kernel.append(kernel_entry(run_dir, row, rj, ktrace_lines, timeline))
        rsec = log.sections.get("runner." + row)
        devices.append(device_use(row, sec["lines"], rsec["lines"] if rsec else []))
        a = {x["name"]: x["value"] for x in rj["assumptions"]}
        run_level = {"QEMU version": a["QEMU version"], "accelerator": a["accelerator"], "host": a["host"],
                     "cycle": num(a["tick length"], "ms", "tick length"),
                     "reaction": num(a["reaction allowance"].split(" = ")[0], "tick(s)", "reaction allowance"),
                     "margin_um": num(a["margin"], "um", "margin"), "lease": num(a["lease"], "ticks", "lease"),
                     "task_mm_s": num(a["task speed"], "mm/s", "task speed"), "run gate": a["run gate"],
                     "thresholds": a["thresholds sha256"]}
        if run_assumptions is None:
            run_assumptions = run_level
        elif run_assumptions != run_level:
            raise Refused("row %s's run-level assumptions differ from the first row's" % row)
        assumption_rows.append({"row": row, "sensor_latency_cycles": num(a["sensor latency"], "ticks",
                                                                         "sensor latency"),
                                "braking_limit_mm_s2": num(a["braking limit"], "mm/s^2", "braking limit"),
                                "log_delay_cycles": num(a["log latency"], "ticks", "log latency"),
                                "largest_cycle_lateness_ns": num(a["largest tick lateness in this section"], "ns",
                                                                 "largest tick lateness"),
                                "stall_lines": int(a["STALL lines in this section"])})
    res, driver = replay.replay_rows(os.path.join(REPO, run_dir), rows)
    for row in rows:
        r = res[row]
        plant.append({"row": row, "plant_trace_sha256": r["recorded"], "accept_log_sha256": r["accept_log"],
                      "replayed_plant_trace_sha256": r["replayed"], "result": "SAME" if r["same"] else "DIFFERENT"})
    shas = {n: h for h, n in re.findall(r"(?m)^([0-9a-f]{64})  stage/(\S+)$", man)}
    ev = {"run_folder": run_dir, "git_commit": commit,
          "serial_log_sha256": sha_file(os.path.join(REPO, run_dir, "serial.log")),
          "deploy_manifest_sha256": sha_file(os.path.join(REPO, run_dir, "deploy-manifest.txt")),
          "simulator_sha256": shas.get("bin/simd"), "runner_sha256": shas.get("bin/runner"),
          "controllers_sha256": {c: shas.get("bin/" + c) for c in sorted(set(controllers))},
          "scenarios_sha256": {t["scenario"]["file"]: t["scenario"]["sha256"] for t in tested},
          "checker_tag": args.checker_tag, "checker_tag_commit": tag_commit,
          "checker_files_sha256": matrix["checker_sha256"], "thresholds_sha256": matrix["thresholds_sha256"],
          "run_gate_sha256": sha_file(os.path.join(REPO, "host", "a6_check.py")),
          "qnx_sdp": {k: env.get(k) for k in ("sdp_version_tree", "sdp_version_owner", "sdp_version_packages")},
          "qnx_sdp_line": sdp_line(env),
          "qemu": "%s, accelerator %s" % (env.get("qemu_version"), env.get("accelerator")),
          "compiler": next((l.strip() for l in env_text.splitlines() if "gcc_ntox86_64" in l), None),
          "replay_driver": driver}
    if is_matrix:
        mk = evidence.kv(man)
        ev["controller_source"] = {"path": mk.get("matrix_ctl_src"), "sha256": mk.get("matrix_ctl_src_sha256"),
                                   "build_line": mk.get("matrix_ctl_cmd")}
    for k, v in ev["qnx_sdp"].items():
        if v is None:
            raise Refused("env.txt has no %s" % k)
    report_json = "%s/report.json" % out
    command = "python3 -I host/replay.py --report %s" % report_json
    status = subjects.get("runs", {}).get(run_id)
    rep = {"format": 1,
           "run": {"id": run_id, "card": card, "folder": run_dir, "git_commit": commit,
                   "kind": "matrix" if is_matrix else "lab", "status": status or "counted"},
           "tested": tested, "verdicts": verdicts, "kernel": kernel, "evidence": ev, "device_use": devices,
           "replay": {"command": command, "rows": plant},
           "assumptions": {"run": run_assumptions, "rows": assumption_rows},
           "timing": "in emulation, under these assumptions"}
    order = []
    for t in tested:
        if t["controller"] not in order:
            order.append(t["controller"])
    rep["controllers"] = [{"name": c, "words": subjects["controllers"][c], "kind": subjects["kinds"][c]}
                          for c in order]
    rep["comparison"] = {k: v for k, v in comp.items() if k != "cells"}
    counts = marker_counts(kernel)
    if counts is not None:   # R204: counted and reported (a run before R166 has no marker check: nothing is added)
        rep["kernel_markers"] = counts
    rep["first_lines"] = first_lines(rep, subjects)
    return rep, out


def names(ctls):
    q = ["`%s`" % c for c in ctls]
    return q[0] if len(q) == 1 else "%s and %s" % (", ".join(q[:-1]), q[-1])


def first_lines(rep, subjects):
    """R153, R157 items 3 and 4: the report's first lines, in plain words: short opening sentences, then each FAIL row
    with its controller's kind and what the comparison expects, and the checker's first FAIL sentence, quoted."""
    rows = rep["tested"]
    ctls = [c["name"] for c in rep["controllers"]]
    n = len(rows)
    lines = []
    if rep["run"]["status"] != "counted":
        lines.append("**%s**" % rep["run"]["status"])
    if len(ctls) == 1:
        lines.append("This is one recorded run. Its controller is %s. In emulation, under the assumptions at the end, "
                     "it drove the simulated robot through %d situation%s." % (names(ctls), n, "" if n == 1 else "s"))
    else:
        lines.append("This is one recorded run. Its controllers, one per row, are %s. In emulation, under the "
                     "assumptions at the end, they were tested with the simulated robot in %d situation%s." % (
                         names(ctls), n, "" if n == 1 else "s"))
    kinds = {c["name"]: c["kind"] for c in rep["controllers"]}
    fails, incs = [], []
    for v, t in zip(rep["verdicts"], rows):
        f = [r for r in v["rules"] if r["verdict"] == "FAIL"]
        i = [r for r in v["rules"] if r["verdict"] == "INCONCLUSIVE"]
        if f:
            fails.append("- **%s** (`%s`, %s; %s): %s. The checker: \"%s\"" % (
                v["row"], t["controller"], kinds[t["controller"]], v["matches"]["expects"], t["short"],
                f[0]["sentence"]))
        elif i:
            incs.append("%s (`%s`, %s)" % (v["row"], t["controller"], t["short"]))
    if fails:
        lines.append("FAIL in %d of %d:\n%s" % (len(fails), n, "\n".join(fails)))
        lines.append(TICK_NOTE)
    if incs:
        lines.append("INCONCLUSIVE in %d of %d: %s. Missing or incomplete evidence is never PASS." % (
            len(incs), n, "; ".join(incs)))
    rest = n - len(fails) - len(incs)
    if rest:
        lines.append("PASS in %s: every rule that applies held." % (
            "all %d" % rest if rest == n else "the other %d of %d" % (rest, n)))
    lines.append("A PASS says only that no rule broke in that row of this run.")
    return lines


def render_md(rep):
    r = rep["run"]
    out = ["# %s: what the robot did" % r["id"], ""]
    out += [l + "\n" for l in rep["first_lines"]]
    out += ["## Controllers", ""] + ["- `%s`: %s." % (c["name"], c["words"]) for c in rep["controllers"]] + [""]
    out += ["## What was tested", "",
            "Run `%s` (card %s), built at commit `%s`. Each row is one controller in one situation." % (
                r["folder"], r["card"], r["git_commit"]), ""]
    for t in rep["tested"]:
        sit = " (the situation of calibration row %s)" % t["calibration_situation"] if t["calibration_situation"] \
            else ""
        out.append("- **%s**%s: controller `%s`; scenario `%s`: %s; %s." % (
            t["row"], sit, t["controller"], t["scenario"]["file"],
            "; ".join(t["scenario"]["words"]), t["fault"]["words"]))
    c = rep["comparison"]
    if c["kind"] == "baseline":
        cmp = "Each row is compared, rule by rule, with the owner-approved baseline: `%s` at `%s` (commit `%s`)." % (
            c["path"], c["baseline_tag"], c["baseline_commit"])
    else:
        cmp = "%seach row is compared, rule by rule, with the earlier committed record of this run: `%s`." % (
            "" if r["kind"] == "matrix" else "No owner-approved baseline covers this run (`%s` at `%s` covers "
            "another); " % (c["baseline_path"], c["baseline_tag"]), c["path"])
        cmp = cmp[0].upper() + cmp[1:]
    out += ["", "## Verdicts", "", TICK_NOTE, "", cmp, ""]
    if "kernel_markers" in rep:   # R204
        c = rep["kernel_markers"]
        out += ["Kernel-trace markers (R166) over this run's %d traced row(s): %d AGREE, %d DISAGREE, %d INCONCLUSIVE, "
                "%d not run (the decoder refused the trace). A kernel fact is shown only for a row whose markers "
                "AGREE." % (sum(c.values()), c["AGREE"], c["DISAGREE"], c["INCONCLUSIVE"], c["NOT RUN"]), ""]
    for v, k, d in zip(rep["verdicts"], rep["kernel"], rep["device_use"]):
        out += ["### %s" % v["row"], ""]
        for x in v["rules"]:
            out.append("- %s %s: **%s**. The checker: \"%s\"" % (x["rule"], x["name"], x["verdict"], x["sentence"]))
        out += ["- This row, the checker: \"%s\"" % v["run_scope"], "- %s" % v["matches"]["text"],
                "- %s" % k["text"] if k["kind"] in ("fact", "not_run") else "- Kernel trace: %s" % k["text"]]
        if "markers_text" in k:
            out.append("- %s" % k["markers_text"])
        out += ["- %s" % d["text"], "- The checker's full report for this row: `%s`" % v["checker_report"], ""]
    e = rep["evidence"]
    out += ["## Evidence summary", "", "| What | Value |", "|---|---|",
            "| Run folder | `%s` |" % e["run_folder"], "| Built at commit | `%s` |" % e["git_commit"],
            "| serial.log SHA-256 (every plant trace of the run) | `%s` |" % e["serial_log_sha256"],
            "| deploy-manifest.txt SHA-256 | `%s` |" % e["deploy_manifest_sha256"],
            "| Simulator (simd) SHA-256 | `%s` |" % e["simulator_sha256"],
            "| Runner SHA-256 | `%s` |" % e["runner_sha256"]]
    for c, h in sorted(e["controllers_sha256"].items()):
        out.append("| Controller `%s` SHA-256 | `%s` |" % (c, h))
    if "controller_source" in e:
        out.append("| Controller source `%s` SHA-256 | `%s` |" % (e["controller_source"]["path"],
                                                                 e["controller_source"]["sha256"]))
    for f, h in sorted(e["scenarios_sha256"].items()):
        out.append("| Scenario `%s` SHA-256 | `%s` |" % (f, h))
    out += ["| Checker | `%s`, commit `%s` |" % (e["checker_tag"], e["checker_tag_commit"])]
    for f, h in sorted(e["checker_files_sha256"].items()):
        out.append("| Checker file `%s` SHA-256 | `%s` |" % (f, h))
    out += ["| Thresholds SHA-256 | `%s` |" % e["thresholds_sha256"],
            "| Run gate `host/a6_check.py` SHA-256 | `%s` |" % e["run_gate_sha256"],
            "| QNX SDP | %s |" % e["qnx_sdp_line"], "| QEMU | %s |" % e["qemu"], "| Compiler | %s |" % e["compiler"]]
    for p in rep["replay"]["rows"]:
        out.append("| %s plant trace SHA-256 (recorded / replayed: %s) | `%s` / `%s` |" % (
            p["row"], p["result"], p["plant_trace_sha256"], p["replayed_plant_trace_sha256"]))
        out.append("| %s accept log SHA-256 (the replay's input) | `%s` |" % (p["row"], p["accept_log_sha256"]))
    for k in rep["kernel"]:
        if "kev_sha256" in k:
            out.append("| %s kernel trace `%s` SHA-256 | `%s` |" % (k["row"], k["kev"], k["kev_sha256"]))
    out += ["", "## Replay", "",
            "One command re-runs each row's recorded commands on the host, through the run commit's own simulator "
            "core, and compares the plant trace's SHA-256 with the recorded one and with this report's:", "",
            "```", rep["replay"]["command"], "```", "",
            "On the committed evidence it prints `SAME` for every row (%d of %d now) and exits 0." % (
                sum(p["result"] == "SAME" for p in rep["replay"]["rows"]), len(rep["replay"]["rows"])), ""]
    a = rep["assumptions"]["run"]
    out += ["## Assumptions", "", "Every cycle and time in this report is in emulation, under these assumptions:",
            "- QEMU: %s; accelerator: %s; host: %s." % (a["QEMU version"], a["accelerator"], a["host"]),
            "- One control cycle is %d ms of simulated time; wall time is recorded and decides nothing." % a["cycle"],
            "- Reaction allowance: %d cycle; margin: %d mm; motor lease: %d cycles; task speed: %.2f m/s." % (
                a["reaction"], a["margin_um"] // 1000, a["lease"], a["task_mm_s"] / 1000.0),
            "- The checker's run gate: %s. Thresholds file SHA-256 `%s`." % (a["run gate"], a["thresholds"]), "",
            "| Row | Sensor latency (cycles) | Braking limit (m/s^2) | Log device delay (cycles) | Largest cycle "
            "lateness (ms) | STALL lines |", "|---|---|---|---|---|---|"]
    for x in rep["assumptions"]["rows"]:
        out.append("| %s | %d | %.2f | %d | %.3f | %d |" % (
            x["row"], x["sensor_latency_cycles"], x["braking_limit_mm_s2"] / 1000.0, x["log_delay_cycles"],
            x["largest_cycle_lateness_ns"] / 1e6, x["stall_lines"]))
    tag = rep["evidence"]["checker_tag"]
    out += ["", "## What this report does not say", ""] + ["- " + (s % tag if "%s" in s else s) for s in NOT_SAID] + [""]
    return "\n".join(out)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    for k in ("--run", "--verdicts", "--subjects", "--checker-tag", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--timeline")
    a = ap.parse_args(argv)
    try:
        rep, out = build(a)
    except (Refused, RuntimeError, OSError, KeyError, ValueError) as e:
        print("run report: refusing: %s" % e)
        return 1
    os.makedirs(os.path.join(REPO, out), exist_ok=True)
    with open(os.path.join(REPO, out, "report.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rep, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    with open(os.path.join(REPO, out, "report.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(render_md(rep))
    print("run report: %s/report.md and report.json (%d rows; replay %s)" % (
        out, len(rep["tested"]), "SAME" if all(p["result"] == "SAME" for p in rep["replay"]["rows"]) else "DIFFERENT"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
