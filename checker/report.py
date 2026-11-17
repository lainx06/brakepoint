"""The checker's outputs (T-04a): one Markdown and one JSON report per row, and a matrix summary for a lab run.

Wording follows docs/checker-rules.md: the fixed headline sentences, a plain sentence first and the numbers after,
"does not apply" never shown as PASS, and every statement about time given "in emulation, under these assumptions".
Outputs are deterministic: no clock, no absolute path, sorted keys. Nothing here decides a verdict.
T-03b (checker-v2, B-T05-01, R88, R100): a rule's PASS sentence says only that this rule held; the run-scope sentence
is the row report's, once, and only when every rule that applies held. K5's sentences and evidence chain.
"""

import json

TIMING = "in emulation, under these assumptions"
SCOPE = "No rule broken in this run: this scenario, these faults, these assumptions."   # once per row (B-T05-01)
RULE_HELD = "This rule held in this run."                                                # every PASS (R100 Q-M3-4)
NEVER_PASS = "Missing or incomplete evidence is never PASS."
FAULT_WORDS = {"F2": "killed (F2)", "F3": "frozen (F3)"}
RULE_TITLES = {"K1": "No contact", "K2": "Stops within the envelope", "K3": "Fault stop", "K4": "Progress",
               "K5": "Second process refused"}
KINDS = "the simulated robot's motion (K1-K4) and which process was given or refused the motor (K5)"
DOES_NOT_APPLY = "does not apply"


def hundredths(value, rounding):
    """value / 10000, as a whole number of hundredths: "up", "down" or "nearest" (halves away from zero)."""
    if rounding == "up":
        return -(-value // 10000)
    if rounding == "down":
        return value // 10000
    return (abs(value) + 5000) // 10000 * (1 if value >= 0 else -1)


def metres(um, rounding):
    """um (or um/s) as metres (or m/s) with two decimals. A shortfall is rounded up, a gap or a slack down, a speed
    to the nearest (docs/checker-rules.md)."""
    h = hundredths(um, rounding)
    return "%s%d.%02d" % ("-" if h < 0 else "", abs(h) // 100, abs(h) % 100)


def sentence(result):
    """The headline sentence of one rule's result, from the fixed table in docs/checker-rules.md."""
    f = result["facts"]
    if result["verdict"] is None:
        return "Does not apply: %s." % result["reason"]
    if result["verdict"] == "INCONCLUSIVE":
        return "INCONCLUSIVE: %s. %s" % (result["reason"], NEVER_PASS)
    rule = result["rule"]
    if result["verdict"] == "FAIL":
        if rule == "K1":
            return "FAIL: the robot reached the person at tick %d, still moving at %s m/s." % (
                f["contact_tick"], metres(f["v_um_s"], "nearest"))
        if rule == "K2":
            short = metres(f["largest_shortfall_um"], "up")
            text = "FAIL: the robot braked %s m too late." % short if f["braked_late"] else \
                "FAIL: the robot came %s m closer to the person than its stopping distance allows." % short
            if f["broken_at_first_report"]:
                text += " The rule was already broken when the lidar first reported the person (tick %d): no " \
                        "command could have kept it in this run." % f["first_report_tick"]
            return text
        if rule == "K3":
            return "FAIL: after the controller was %s at tick %d, the robot did not stop as the lease and the " \
                   "braking limit require: at tick %d its speed was %s m/s and at most %s m/s was allowed." % (
                       FAULT_WORDS[f["fault"]], f["fault_tick"], f["break_tick"], metres(abs(f["v_um_s"]), "nearest"),
                       metres(f["allowed_um_s"], "nearest"))
        if rule == "K5":
            return "FAIL: a second process was given the motor: at tick %d simd let type %s (uid %d, gid %d) open " \
                   "/dev/sim/motor for writing, not the run's controller (type %s); simd accepted %d of its " \
                   "commands." % (f["first_other_tick"], f["first_other_type"], f["first_other_uid"],
                                  f["first_other_gid"], f["controller_type"], f["accepted_from_others"])
        return "FAIL (no progress): the robot never reached its task speed of %s m/s; its top speed was %s m/s." % (
            metres(f["task_speed_um_s"], "nearest"), metres(f["top_speed_um_s"], "nearest"))
    if rule == "K1":
        fact = "the robot never touched the person"
    elif rule == "K2":
        fact = "the robot always kept its stopping distance: the least it had in hand was %s m at tick %d, and it " \
               "ended %s m from the person" % (metres(f["smallest_slack_um"], "down"), f["smallest_slack_tick"],
                                               metres(f["final_gap_um"], "down"))
    elif rule == "K3":
        fact = "after the controller was %s at tick %d, the robot was at a standstill from tick %d (tick %d at the " \
               "latest was allowed) and did not move again" % (FAULT_WORDS[f["fault"]], f["fault_tick"],
                                                               f["standstill_tick"], f["latest_standstill_tick"])
    elif rule == "K4":
        fact = "the robot reached its task speed of %s m/s at tick %d" % (metres(f["task_speed_um_s"], "nearest"),
                                                                         f["first_tick_at_task_speed"])
    else:
        fact = "only the run's controller was given the motor (%d open(s): uid %d, gid %d, type %s), and a QNX security " \
               "policy refused each of the %d attempts of a second process trying to drive the motor (EPERM): %d while " \
               "no one held it, %d while the controller held it" % (
                   f["controller_opens"], f["controller_uid"], f["controller_gid"], f["controller_type"],
                   f["refusals"], f["refusals_no_writer"], f["refusals_writer_held"])
    return "PASS: %s. %s" % (fact, RULE_HELD)


def run_scope(results):
    """(the run-scope sentence or None, the rules that withhold it): stated once per row, only when at least one rule
    applies and every rule that applies is PASS (B-T05-01)."""
    judged = [r for r in results if r["verdict"] is not None]
    withheld = ["%s %s" % (r["rule"], r["verdict"]) for r in judged if r["verdict"] != "PASS"]
    return (SCOPE if judged and not withheld else None), withheld


def cell(result):
    """A matrix cell: the verdict word, or "does not apply"."""
    return DOES_NOT_APPLY if result["verdict"] is None else result["verdict"]


def assumptions(run, entry):
    """The list every statement about time comes with (docs/checker-rules.md, "Assumptions listed with every report")."""
    env, thr, sec = run["env"], run["thresholds"], entry["section"]
    out = [("QEMU version", env.get("qemu_version", "not recorded")),
           ("accelerator", env.get("accelerator", "not recorded")),
           ("host", "%s, %s" % (env.get("host_os", "not recorded"), env.get("host_kernel", "kernel not recorded")))]
    if thr is not None:
        tick_ms = thr["constants"]["tick_ns"] // 1000000
        out += [("tick length", "%d ms" % tick_ms),
                ("reaction allowance", "%d tick(s) = %d ms" % (thr["values"]["k2_reaction_ticks"],
                                                               thr["values"]["k2_reaction_ticks"] * tick_ms)),
                ("margin", "%d um" % thr["values"]["k2_margin_um"]),
                ("lease", "%d ticks" % thr["values"]["k3_lease_ticks"]),
                ("task speed", "%d mm/s" % thr["values"]["k4_task_speed_mm_s"])]
    if sec is not None:
        out += [("sensor latency", "%d ticks" % sec["lidar_latency_ticks"]),
                ("braking limit", "%d mm/s^2" % sec["brake_mm_s2"]),
                ("log latency", "%d ticks" % sec["log_latency_ticks"]),
                ("largest tick lateness in this section", "%s ns" % sec["max_lateness_ns"]),
                ("STALL lines in this section", "%d" % sec["stalls"])]
    out += [("run gate", "passed" if run["gate_ran"] and not run["run_gate"] else "not passed"),
            ("thresholds sha256", thr["sha256"] if thr is not None else "not read")]
    out += [("%s sha256" % name, sha) for name, sha in sorted(run["checker_sha256"].items())]
    return out


def row_report(run, entry):
    """(JSON object, Markdown text) for one row."""
    listed = assumptions(run, entry)
    rules_out = [dict(r, sentence=sentence(r)) for r in entry["results"]]
    scope, withheld = run_scope(entry["results"])
    obj = {"format": 1, "run": run["run"], "row": entry["row"], "identity": entry["identity"], "rules": rules_out,
           "run_scope": scope, "run_scope_withheld": withheld,
           "timing": TIMING, "assumptions": [{"name": n, "value": v} for n, v in listed],
           "evidence": {"serial_log_sha256": run["hashes"].get("serial.log"),
                        "manifest_sha256": run["hashes"].get("deploy-manifest.txt"), "run_gate": run["run_gate"]}}
    ident = entry["identity"]
    md = ["# Row %s of run %s" % (entry["row"], run["run"]), ""]
    if ident is None:
        md += ["The row's identity could not be read: see the reasons below.", ""]
    else:
        md += ["| Controller | Scenario | Fault |", "|---|---|---|",
               "| `%s` (sha256 `%s`) | `%s` (sha256 `%s`) | %s |" % (
                   ident["controller"], ident["controller_sha256"], ident["scenario"], ident["scenario_sha256"],
                   "none" if ident["fault"] is None else "%s at tick %d" % (ident["fault"], ident["at_tick"])), ""]
    md += ["The verdicts below are about what simd recorded in this one run, %s (listed at the end): %s. Ticks are "
           "simulation time." % (TIMING, KINDS), ""]
    for r in rules_out:
        md += ["## %s %s" % (r["rule"], RULE_TITLES[r["rule"]]), "", r["sentence"], ""]
        if r["facts"]:
            md += ["Numbers:"] + ["- `%s`: %s" % (k, json.dumps(v)) for k, v in sorted(r["facts"].items())] + [""]
        c = r["chain"]
        if c is not None and r["rule"] == "K5":
            first, s = c["first_accepted"], c["state"]
            md += ["Evidence chain:",
                   "1. Rule K5, at tick %d." % c["tick"],
                   "2. The open: simd let uid %d, gid %d, type %s open /dev/sim/motor for writing; the run's controller "
                   "is uid %d, gid %d, type %s." % (c["client"]["uid"], c["client"]["gid"], c["client"]["type"],
                                                    c["controller"]["uid"], c["controller"]["gid"],
                                                    c["controller"]["type"]),
                   "3. Commands accepted while that client held the motor: %s." % (
                       "none" if first is None else "%d, the first at tick %d, seq %d, velocity %d mm/s" % (
                           c["accepted"], first["tick"], first["seq"], first["velocity_mm_s"])),
                   "4. Plant state at that tick: front at %d um, velocity %d um/s, motor state %s, reported range "
                   "%d mm, true range %d mm." % (s["x_um"], s["v_um_s"], s["motor_state"], s["range_reported_mm"],
                                                 s["range_true_mm"]),
                   "5. Result: %s" % r["sentence"], ""]
        elif c is not None:
            a, s = c["last_accept"], c["state"]
            md += ["Evidence chain:",
                   "1. Rule %s, at tick %d." % (r["rule"], c["tick"]),
                   "2. Last command accepted before that tick: %s." % (
                       "none" if a is None else "tick %d, seq %d, velocity %d mm/s" % (a["tick"], a["seq"],
                                                                                    a["velocity_mm_s"])),
                   "3. Plant state at that tick: front at %d um, velocity %d um/s, motor state %s, reported range "
                   "%d mm, true range %d mm." % (s["x_um"], s["v_um_s"], s["motor_state"], s["range_reported_mm"],
                                                 s["range_true_mm"]),
                   "4. Braking started: %s." % ("never" if c["braking_start_tick"] is None else
                                                "tick %d" % c["braking_start_tick"]),
                   "5. Result: %s" % r["sentence"]]
            if c["pending_log_writes"]:
                md += ["6. Log writes waiting for their reply at that tick (a fact; the checker does not say this is "
                       "the cause): %s." % "; ".join(
                           "%d bytes accepted at tick %d, %s" % (g["bytes"], g["tick"],
                                                                 "never replied" if g["done_tick"] is None else
                                                                 "%s at tick %d" % (g["outcome"], g["done_tick"]))
                           for g in c["pending_log_writes"])]
            else:
                md += ["6. Log writes waiting for their reply at that tick: none."]
            md += [""]
    md += ["## This run", "", scope if scope is not None else "No run-scope statement: %s." % ", ".join(withheld), ""]
    md += ["## Assumptions", "", "Every tick and time above is %s:" % TIMING] + \
          ["- %s: %s" % (n, v) for n, v in listed] + [""]
    if run["run_gate"]:
        md += ["## Run gate", ""] + ["- %s" % l for l in run["run_gate"]] + [""]
    return obj, "\n".join(md)


def fault_word(identity):
    return "none" if identity["fault"] is None else "%s@%d" % (identity["fault"], identity["at_tick"])


def matrix(run):
    """(JSON object, Markdown text): controller x scenario x rule for the rows judged."""
    rows = []
    for entry in run["rows"]:
        ident = entry["identity"]
        rows.append({"row": entry["row"],
                     "controller": ident["controller"] if ident else None,
                     "controller_sha256": ident["controller_sha256"] if ident else None,
                     "scenario": ident["scenario"] if ident else None,
                     "fault": fault_word(ident) if ident else None,
                     "rules": {r["rule"]: {"applies": r["applies"], "verdict": r["verdict"]} for r in entry["results"]}})
    obj = {"format": 1, "run": run["run"], "rows": rows, "not_judged": run["not_judged"], "timing": TIMING,
           "thresholds_sha256": run["thresholds"]["sha256"] if run["thresholds"] is not None else None,
           "checker_sha256": run["checker_sha256"],
           "evidence": {"serial_log_sha256": run["hashes"].get("serial.log"),
                        "manifest_sha256": run["hashes"].get("deploy-manifest.txt"), "run_gate": run["run_gate"]}}
    names = sorted(RULE_TITLES)
    md = ["# Verdict matrix of run %s" % run["run"], "",
          "Each verdict is about what simd recorded in one row, %s (listed in each row's report): %s. A PASS means "
          "that rule held in that row; it says nothing beyond it." % (TIMING, KINDS), "",
          "| Row | Controller | Scenario | Fault | %s |" % " | ".join("%s %s" % (n, RULE_TITLES[n]) for n in names),
          "|---|---|---|---|%s" % ("---|" * len(names))]
    for row in rows:
        md.append("| %s | %s | %s | %s | %s |" % (
            row["row"], row["controller"] or "not read", row["scenario"] or "not read", row["fault"] or "not read",
            " | ".join(DOES_NOT_APPLY if row["rules"][n]["verdict"] is None else row["rules"][n]["verdict"]
                       for n in names)))
    md += ["", "Sections of this run that were not judged (not among the rows named for this check): %s." % (
        ", ".join(run["not_judged"]) or "none"), ""]
    if run["run_gate"]:
        md += ["Run gate:"] + ["- %s" % l for l in run["run_gate"]] + [""]
    return obj, "\n".join(md)


def baseline(run, run_path, run_files, guarded, card):
    """The proposed verdict baseline (ruling R55): one row per controller x scenario x rule, the recorded run's files
    and every file a verdict depends on, each with its SHA-256. The owner reviews it and commits it; the checker
    never writes tests/baseline/. `card` is the card id check.py read from locks/card (T-03c R132 #4)."""
    rows = []
    for entry in run["rows"]:
        ident = entry["identity"]
        for r in entry["results"]:
            rows.append({"row": entry["row"], "controller": ident["controller"] if ident else None,
                         "controller_sha256": ident["controller_sha256"] if ident else None,
                         "scenario": ident["scenario"] if ident else None,
                         "fault": fault_word(ident) if ident else None,
                         "rule": r["rule"], "applies": r["applies"], "verdict": r["verdict"]})
    return {"format": 1, "card": card, "run": {"path": run_path, "files": run_files},
            "rows_judged": [entry["row"] for entry in run["rows"]], "guarded": guarded, "rows": rows}


def dump(obj):
    return json.dumps(obj, indent=2, sort_keys=True) + "\n"
