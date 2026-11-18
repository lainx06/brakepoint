#!/usr/bin/env python3
"""T-04c (R150, R151, R153; plan.md sections 2.4, 2.5): the run report. From a committed run folder and checker-v6's
output for it, writes report.md and report.json.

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
"cycle" (the checker's quoted sentences keep its "tick"; one line says a tick is a cycle).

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
TICK_NOTE = "(The checker's sentences are quoted as the checker wrote them; its \"tick\" is one control cycle, 10 ms " \
            "of simulated time.)"
NOT_SAID = ["Nothing here is about a real robot, real hardware or real people: the plant is a simplified "
            "one-dimensional software-in-the-loop model, run in emulation.",
            "A PASS covers this recorded run only: another run of the same controller can land its commands in other "
            "cycles and end differently.",
            "Where a kernel fact is shown, it says where the control thread waited in this run's kernel trace. It "
            "does not say why a row failed; the causal story comes from the controlled runs (the same controller with "
            "and without the slow log device).",
            "The verdicts are the checker's (checker-v6, a separate checker, frozen before the fix); this report "
            "only collects them."]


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
            "bytes": w["bytes"], "text": "Evidence of where the control thread waited, not of why the row failed: "
            "the control thread was waiting for the log device's reply in cycles %d-%d, REPLY-blocked on its %d-byte "
            "write to /dev/sim/log, which covers %s at cycle %d. simd's own record of that write: accepted in cycle "
            "%d, replied in cycle %d." % (w["recv_tick"], w["reply_tick"], w["bytes"], what, b, g["tick"],
                                           g["done_tick"])}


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
    env_text = evidence.read_text(os.path.join(REPO, run_dir, "env.txt")) or ""
    env = evidence.kv(env_text)
    commit = a6_check.run_commit(man)
    tag_commit = a6_check.git("rev-parse", "--verify", "refs/tags/%s^{commit}" % args.checker_tag).decode().strip()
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
    rep_rows, tested, verdicts, kernel, plant, assumption_rows = [], [], [], [], [], []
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
        if ctl not in subjects["controllers"]:
            raise Refused("subjects.json has no words for controller %s" % ctl)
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
        rv = [{"rule": r["rule"], "name": names.get(r["rule"], ""), "verdict": r["verdict"] if r["applies"] else
               "does not apply", "sentence": r["sentence"]} for r in rj["rules"]]
        verdicts.append({"row": row, "rules": rv, "run_scope": run_scope_sentence(md),
                         "checker_report": "%s/%s.md" % (vdir, row)})
        kernel.append(kernel_entry(run_dir, row, rj, ktrace_lines, timeline))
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
           "tested": tested, "verdicts": verdicts, "kernel": kernel, "evidence": ev,
           "replay": {"command": command, "rows": plant},
           "assumptions": {"run": run_assumptions, "rows": assumption_rows},
           "timing": "in emulation, under these assumptions"}
    rep["first_lines"] = first_lines(rep, subjects)
    return rep, out


def first_lines(rep, subjects):
    """R153: the report's first lines, in plain words."""
    rows = rep["tested"]
    ctls = sorted(set(t["controller"] for t in rows))
    if len(ctls) == 1:
        who = "the controller `%s`, %s," % (ctls[0], subjects["controllers"][ctls[0]])
    else:
        who = "the lab's own controllers and test programs, one per row (listed below),"
    lines = []
    if rep["run"]["status"] != "counted":
        lines.append("**%s**" % rep["run"]["status"])
    lines.append("In emulation, under the assumptions listed at the end, %s drove the simulated robot through %d "
                 "situation%s of this recorded run." % (who, len(rows), "" if len(rows) == 1 else "s"))
    fails, incs = [], []
    many = len(ctls) > 1
    for v, t in zip(rep["verdicts"], rows):
        t = dict(t, short=("`%s`, %s" % (t["controller"], t["short"])) if many else t["short"])
        f = [r for r in v["rules"] if r["verdict"] == "FAIL"]
        i = [r for r in v["rules"] if r["verdict"] == "INCONCLUSIVE"]
        if f:
            fails.append((v["row"], t["short"], f[0]["sentence"]))
        elif i:
            incs.append((v["row"], t["short"]))
    if fails:
        lines.append("FAIL in %d of %d: %s" % (len(fails), len(rows), "; ".join(
            "%s (%s), where the checker says \"%s\"" % (r, s, sen) for r, s, sen in fails)))
        lines.append(TICK_NOTE)
    if incs:
        lines.append("INCONCLUSIVE in %d of %d: %s. Missing or incomplete evidence is never PASS." % (
            len(incs), len(rows), "; ".join("%s (%s)" % x for x in incs)))
    rest = len(rows) - len(fails) - len(incs)
    if rest:
        lines.append("PASS in %s: every rule that applies held." % (
            "all %d" % rest if rest == len(rows) else "the other %d of %d" % (rest, len(rows))))
    lines.append("A PASS says only that no rule broke in that row of this run.")
    return lines


def render_md(rep):
    r = rep["run"]
    out = ["# %s: what the robot did" % r["id"], ""]
    out += [l + "\n" for l in rep["first_lines"]]
    out += ["## What was tested", "",
            "Run `%s` (card %s), built at commit `%s`. Each row is one controller in one situation." % (
                r["folder"], r["card"], r["git_commit"]), ""]
    for t in rep["tested"]:
        sit = " (the situation of calibration row %s)" % t["calibration_situation"] if t["calibration_situation"] \
            else ""
        out.append("- **%s**%s: controller `%s` (%s); scenario `%s`: %s; %s." % (
            t["row"], sit, t["controller"], t["controller_words"], t["scenario"]["file"],
            "; ".join(t["scenario"]["words"]), t["fault"]["words"]))
    out += ["", "## Verdicts", "", TICK_NOTE, ""]
    for v, k in zip(rep["verdicts"], rep["kernel"]):
        out += ["### %s" % v["row"], ""]
        for x in v["rules"]:
            out.append("- %s %s: **%s**. The checker: \"%s\"" % (x["rule"], x["name"], x["verdict"], x["sentence"]))
        out += ["- This row, the checker: \"%s\"" % v["run_scope"], "- Kernel trace: %s" % k["text"],
                "- The checker's full report for this row: `%s`" % v["checker_report"], ""]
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
            "| QNX SDP | %s |" % e["qnx_sdp"]["sdp_version_tree"], "| QNX SDP (owner's reading) | %s |" %
            e["qnx_sdp"]["sdp_version_owner"], "| QEMU | %s |" % e["qemu"], "| Compiler | %s |" % e["compiler"]]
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
    out += ["", "## What this report does not say", ""] + ["- " + s for s in NOT_SAID] + [""]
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
