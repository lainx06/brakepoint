"""checker-v8-pre's outputs (T-12 step 6; R385; plan section 8 step 6): one Markdown and one JSON report per row, and
the verdict matrix of a run.
Working name checker-v8-pre: not a tag, not frozen; engineering output, not published (R187).

Wording follows docs/checker-rules.md: checker-v7's fixed sentences, kept ("The evidence chain of a FAIL"), and the
sentences checker-v8-pre adds after them (K7, K2's clear-ticks PASS, K4's three FAIL headings and its "does not
apply", the margin), and the sentences T-12b adds (K6, K8, the run scope after D2.1's steps 3 and 4, the doubts and
the stated limits of D5.3, the timing gate's line of D4.8, the witness's line of D2.9, K5's description of R231); each
rule's margin beside its verdict (D2.11); every statement about time given "in emulation, under these assumptions",
with the list "Assumptions listed with every report" names (Requirement 4.A). A plain sentence first, the numbers
after. Outputs are deterministic: no clock, no absolute path, sorted keys. Nothing here decides a verdict, and nothing
here computes a number a rule or a gate did not give: the sentences read the rules', the gates' and the witness's
results (check.py gives them). checker/report.py (checker-v7's) is unchanged beside this file.
"""

import json

NOT_PUBLISHED = "engineering output, not published (R187)"           # every record
TIMING = "in emulation, under these assumptions"
RULE_HELD = "This rule held in this run."
NEVER_PASS = "Missing or incomplete evidence is never PASS."
SCOPE = "No rule broken in this run: this scenario, these faults, these assumptions."   # checker-v7's (B-T05-01)
FAULT_WORDS = {"F2": "killed (F2)", "F3": "frozen (F3)", "F8": "killed (F8)"}   # F8: T-12b plan step 7c
RULE_TITLES = {"K1": "No contact", "K2": "Stops within the envelope", "K3": "Fault stop", "K4": "Progress",
               "K5": "Second process refused", "K6": "Refused messages", "K7": "No obstacle contact",
               "K8": "Regains control"}
KINDS = ("the simulated robot's motion (K1-K4, K7, K8), which process was given or refused the motor (K5) and which "
         "messages a device refused (K6)")
K5_ISOLATION = "K5 is a check of the lab's isolation (R231), not a grade of the controller."   # R394 item 4
# D5.3 (a): the three stated limits, one fixed sentence each (docs/isolation.md, "What this isolation does NOT cover")
LIMITS = (("B-T02-01", "Stated limit (B-T02-01): the host trusts the guest's serial log as the guest's output; "
                       "nothing in the run proves it was not changed inside the guest."),
          ("inherited descriptor", "Stated limit: a child of the controller using a motor descriptor it inherited "
                                   "is not told from the controller: WRITER lines carry no pid (R124)."),
          ("user trace events", "Stated limit: a process can insert user events into a recorded kernel trace, with "
                                "the numbers of simd's markers; the trace reader refuses a marker that is not on "
                                "simd's own thread."))
WITNESS_LABEL = ("The witness's plant is a frozen copy of the host model's plant and generator (checker/plant.py), "
                 "written from the ruled text and not from simd's code (R53); the witness never changes a verdict.")
CONTRACT_V4 = ("The controller %s declares device contract version 4 (checker/controllers.json): this row's "
               "allowance schedule is new in version 5, a promise it was not given; reported apart, no verdict "
               "changed.")
CONTRACT_UNKNOWN = ("The controller %s is not in checker/controllers.json: its declared contract version is not "
                    "known, so this row's allowance schedule (new in version 5) is reported apart, no verdict "
                    "changed.")
DOES_NOT_APPLY = "does not apply"
W_UNIT = "binary-angle units per second"   # TRACE's w (docs/trace-format.md, "The 2D form")


def hundredths(value, rounding):
    """value / 10000, as a whole number of hundredths: "up", "down" or "nearest" (halves away from zero)."""
    if rounding == "up":
        return -(-value // 10000)
    if rounding == "down":
        return value // 10000
    return (abs(value) + 5000) // 10000 * (1 if value >= 0 else -1)


def metres(um, rounding):
    """um (or um/s) as metres (or m/s) with two decimals: a shortfall rounded up, a gap or a slack down, a speed to
    the nearest (docs/checker-rules.md, "The evidence chain of a FAIL")."""
    h = hundredths(um, rounding)
    return "%s%d.%02d" % ("-" if h < 0 else "", abs(h) // 100, abs(h) % 100)


def speed(um_s):
    return metres(um_s, "nearest")


def k4_span_end(f):
    """The words for the end of K4's judged span (D2.10): the job point, the excuse, or the end of the run."""
    if f["job_tick"] is not None and (f["excuse_tick"] is None or f["excuse_tick"] >= f["job_tick"]):
        return "the job point"
    if f["excuse_tick"] is not None:
        return "the excuse"
    return "the end of the run"


def k4_never_reached(f):
    """K4's third heading: the closest approach to the goal and to D_job from the person, in mm rounded up by the
    rule; "came within" a distance rounds it up again to hundredths of a metre."""
    parts = []
    if f.get("goal_closest_mm") is not None:
        parts.append("%s m of the goal" % metres(f["goal_closest_mm"] * 1000, "up"))
    if f.get("d_job_closest_mm") is not None:
        parts.append("%s m of D_job from the person" % metres(f["d_job_closest_mm"] * 1000, "up"))
    if not parts:
        return "FAIL (no progress): the robot never reached its job point."
    return "FAIL (no progress): the robot never reached its job point: it came within %s." % " and within ".join(parts)


def k4_fail(f):
    """K4's FAIL (no progress): the first condition that holds heads it, in D2.6 (a)'s order; the others follow."""
    task = speed(f["task_speed_um_s"])
    held = []
    if f["never_at_task_speed"]:
        held.append("FAIL (no progress): the robot never reached its task speed of %s m/s by tick %d (%s); its top "
                    "speed was %s m/s at tick %d." % (task, f["judged_span_last_tick"], k4_span_end(f),
                                                      speed(f["top_speed_um_s"]), f["top_speed_tick"]))
    if f["not_held"]:
        held.append("FAIL (no progress): the robot reached its task speed of %s m/s at tick %d but did not hold it: "
                    "at tick %d its speed was %s m/s." % (task, f["first_tick_at_task_speed"], f["first_below_tick"],
                                                          speed(f["first_below_um_s"])))
    if f["job_point_never_reached"]:
        held.append(k4_never_reached(f))
    if not held:   # the rule's FAIL always names one; a record without one is the rule's fault, said so
        return "FAIL (no progress): the rule gave no heading."
    head = held[0]
    rest = [h[len("FAIL (no progress): "):] for h in held[1:]]
    return head + ("" if not rest else " Also: " + " ".join("%s%s" % (r[0].upper(), r[1:]) for r in rest))


def k3_fail(f):
    head = "FAIL: after the controller was %s at tick %d, the robot did not stop as the lease and the braking limit " \
           "require: at tick %d " % (FAULT_WORDS[f["fault"]], f["fault_tick"], f["break_tick"])
    if abs(f["v_um_s"]) > f["allowed_um_s"] or "w" not in f:
        return head + "its speed was %s m/s and at most %s m/s was allowed." % (speed(abs(f["v_um_s"])),
                                                                              speed(f["allowed_um_s"]))
    return head + "its yaw rate was %d %s and at most %d was allowed." % (abs(f["w"]), W_UNIT, f["allowed_w"])


def k2_fail(f):
    short = metres(f["largest_shortfall_um"], "up")
    text = "FAIL: the robot braked %s m too late." % short if f["braked_late"] else \
        "FAIL: the robot came %s m closer to the person than its stopping distance allows." % short
    if f["broken_at_first_report"]:
        text += " The rule was already broken when the lidar first reported the person (tick %d): no command could " \
                "have kept it in this run." % f["first_report_tick"]
    return text


def pass_fact(rule, f):
    if rule == "K1":
        return "the robot never touched the person"
    if rule == "K7":
        return "the robot never touched an obstacle"
    if rule == "K2":
        if f.get("never_met"):
            return "the stopping path never met the person from tick %d on" % f["first_report_tick"]
        text = "the robot always kept its stopping distance: the least it had in hand was %s m at tick %d" % (
            metres(f["smallest_slack_um"], "down"), f["smallest_slack_tick"])
        if f["final_gap_um"] is None:
            return text + ", and at the run's last tick its stopping path did not meet the person"
        return text + ", and it ended %s m from the person" % metres(f["final_gap_um"], "down")
    if rule == "K3" and "first_command_tick" in f:   # an F8 row whose span ends at c - 1 (R397 item 3)
        return "after the controller was %s at tick %d, the robot kept within what the lease and the braking limit " \
               "allow from tick %d to tick %d, the tick before the restarted controller's first command (tick %d)" % (
                   FAULT_WORDS[f["fault"]], f["fault_tick"], f["rule_starts_tick"], f["span_last_tick"],
                   f["first_command_tick"])
    if rule == "K3":
        return "after the controller was %s at tick %d, the robot was at a standstill from tick %d (tick %d at the " \
               "latest was allowed) and did not move again" % (FAULT_WORDS[f["fault"]], f["fault_tick"],
                                                               f["standstill_tick"], f["latest_standstill_tick"])
    if rule == "K6":
        return "no message of the controller's was refused for its content or size in ticks 0 .. %d (%d REJECT " \
               "line(s), none the controller's)" % (f["ticks_total"], f["reject_lines"])
    if rule == "K8":
        return "after the controller was %s at tick %d, its restarted controller's first command came at tick %d, by " \
               "R_regain (tick %d), and K4 judged from tick %d on held" % (
                   FAULT_WORDS["F8"], f["fault_tick"], f["first_command_tick"], f["r_regain_tick"],
                   f["first_command_tick"])
    if rule == "K4":
        text = "the robot reached its task speed of %s m/s at tick %d" % (speed(f["task_speed_um_s"]),
                                                                         f["first_tick_at_task_speed"])
        if "case" not in f:   # checker-v7's K4 fact (a 1D record judged by v7's rule)
            return text
        if f["case"] == 2:
            return text + " and its job point at tick %d (job done)" % f["job_tick"]
        if f["case"] == 3:
            return text + " and was on its way when the excuse came at tick %d (on its way)" % f["excuse_tick"]
        return text + " and held it to the end of the run (cruise)"
    return "only the run's controller was given the motor (%d open(s): uid %d, gid %d, type %s), and a QNX security " \
           "policy refused each of the %d attempts of a second process trying to drive the motor (EPERM): %d while " \
           "no one held it, %d while the controller held it" % (
               f["controller_opens"], f["controller_uid"], f["controller_gid"], f["controller_type"],
               f["refusals"], f["refusals_no_writer"], f["refusals_writer_held"])


def sentence(result):
    """The headline sentence of one rule's result (docs/checker-rules.md, the two tables of sentences)."""
    f, rule, verdict = result["facts"], result["rule"], result["verdict"]
    if verdict is None:
        if rule == "K4" and "t0_tick" in f:
            return "Does not apply: the declared fault %s at tick %d is at or before the start allowance (tick %d)." % (
                f["fault"], f["fault_tick"], f["t0_tick"])
        return "Does not apply: %s." % result["reason"]
    if verdict == "INCONCLUSIVE" and (result.get("gate") or {}).get("withheld_by") == "timing" and \
            result["reason"].endswith("."):   # the timing gate's sentence, as the document gives it (D4.8 (a))
        return "INCONCLUSIVE: %s" % result["reason"]
    if verdict == "INCONCLUSIVE":
        return "INCONCLUSIVE: %s. %s" % (result["reason"], NEVER_PASS)
    if verdict == "FAIL":
        if rule == "K1":
            return "FAIL: the robot reached the person at tick %d, still moving at %s m/s." % (
                f["contact_tick"], speed(f["v_um_s"]))
        if rule == "K7":
            return "FAIL: the robot touched obstacle %d at tick %d, still moving at %s m/s." % (
                f["first_contact_id"], f["first_contact_tick"], speed(f["v_um_s"]))
        if rule == "K2":
            return k2_fail(f)
        if rule == "K3":
            return k3_fail(f)
        if rule == "K6":
            return "FAIL: a device refused a message of the controller's: at tick %d %s refused it (%s, seq %s, %s " \
                   "bytes)." % (f["first_tick"], f["first_device"], f["first_reason"], f["first_seq"],
                                f["first_bytes"])
        if rule == "K8" and f.get("heading") == "K4 judged from c on FAILs":
            return "FAIL: the restarted controller's first command came at tick %d, by R_regain (tick %d), but K4 " \
                   "judged from tick %d on fails (%s; tick %s)." % (
                       f["first_command_tick"], f["r_regain_tick"], f["first_command_tick"],
                       f["k4_from_c_heading"], f["k4_from_c_first_breaking_tick"])
        if rule == "K8":
            return "FAIL: after the controller was %s at tick %d, no command of its restarted controller came by " \
                   "R_regain (tick %d)." % (FAULT_WORDS["F8"], f["fault_tick"], f["r_regain_tick"])
        if rule == "K5":
            return "FAIL: a second process was given the motor: at tick %d simd let type %s (uid %d, gid %d) open " \
                   "/dev/sim/motor for writing, not the run's controller (type %s); simd accepted %d of its " \
                   "commands." % (f["first_other_tick"], f["first_other_type"], f["first_other_uid"],
                                  f["first_other_gid"], f["controller_type"], f["accepted_from_others"])
        return k4_fail(f)
    return "PASS: %s. %s" % (pass_fact(rule, f), RULE_HELD)


def margin_sentence(result):
    """D2.11: "Margin: <m> <unit>." (K7's with its obstacle) or "Margin: not applicable: <reason>."; None for an
    INCONCLUSIVE or a rule that does not apply, which carry no margin."""
    if result["verdict"] not in ("PASS", "FAIL"):
        return None
    m = result.get("margin")
    if m is not None:
        return "Margin: %d %s%s." % (m["value"], m["unit"], " (obstacle %d)" % m["id"] if "id" in m else "")
    if result.get("margin_note"):
        return "Margin: %s." % result["margin_note"]
    return "Margin: not given by the rule."   # never reached by the rules (the step-5 margins test); said, not hidden


def run_scope(results):
    """D2.1's step 8, checker-v7's words (docs/checker-rules.md, Verdicts): (the run-scope sentence or None, the
    sentence that withholds it), stated once per row, only when at least one rule applies and every rule that applies
    is PASS after the doubts and the timing gate."""
    judged = [r for r in results if r["verdict"] is not None]
    withheld = ["%s %s" % (r["rule"], r["verdict"]) for r in judged if r["verdict"] != "PASS"]
    if judged and not withheld:
        return SCOPE, None
    return None, "No run-scope statement: %s." % (", ".join(withheld) if withheld else "no rule applies")


def doubt_lines(doubts):
    """D5.3 (a): the seven doubts in the table's order, each "ruled out by <record>" or "open"."""
    return ["- %s (%s): %s" % (d["doubt"], d["scope"], ("open: " if d["open"] else "ruled out by ") + d["record"])
            for d in doubts]


def cell(result):
    """A matrix cell: the verdict word, or "does not apply"."""
    return DOES_NOT_APPLY if result["verdict"] is None else result["verdict"]


def section_facts(row, constants_2d):
    """What the assumptions list reads from a row (docs/checker-rules.md, "Assumptions listed with every report"):
    the fixture's latencies and braking limit, in 2D the robot's width and the yaw limit (`constants_2d`, the values
    the row gate holds the SCENARIO line to) and the fixture's yaw acceleration, the allowance keys, and the section's
    largest lateness and STALL lines."""
    sc = row["sc"]
    out = {"lidar_latency_ticks": sc["lidar_latency_ticks"], "brake_mm_s2": sc["brake_mm_s2"],
           "log_latency_ticks": sc["log_latency_ticks"], "plant": sc["plant"], "allowance": sc["allowance"],
           "max_lateness_ns": row["summary"].get("max_lateness_ns", "not recorded"), "stalls": row["stalls"]}
    if sc["plant"] == "2d":
        out.update(dict(constants_2d), yaw_accel_mrad_s2=sc["yaw_accel_mrad_s2"])
    return out


def assumptions(run, entry):
    """The list every statement about time comes with (docs/checker-rules.md, "Assumptions listed with every
    report")."""
    env, thr, sec = run["env"], run["thresholds"], entry["section"]
    out = [("QEMU version", env.get("qemu_version", "not recorded")),
           ("accelerator", env.get("accelerator", "not recorded")),
           ("host", "%s, %s" % (env.get("host_os", "not recorded"), env.get("host_kernel", "kernel not recorded")))]
    if thr is not None:
        v = thr["values"]
        tick_ms = thr["constants"]["tick_ns"] // 1000000
        out += [("tick length", "%d ms" % tick_ms),
                ("reaction allowance", "%d tick(s) = %d ms" % (v["k2_reaction_ticks"],
                                                               v["k2_reaction_ticks"] * tick_ms)),
                ("margin", "%d um" % v["k2_margin_um"]),
                ("lease", "%d ticks" % v["k3_lease_ticks"]),
                ("task speed", "%d mm/s" % v["k4_task_speed_mm_s"]),
                ("a_max", "%d ticks" % v["k4_a_max_ticks"]),
                ("D_job divisor", "%d" % v["k4_djob_brake_divisor"])]
    if sec is not None:
        out += [("sensor latency", "%s ticks" % sec["lidar_latency_ticks"]),
                ("braking limit", "%d mm/s^2" % sec["brake_mm_s2"]),
                ("log latency", "%s ticks" % sec["log_latency_ticks"])]
        if sec.get("plant") == "2d":
            out += [("robot width", "%d mm" % sec["robot_width_mm"]),
                    ("yaw limit", "%d mrad/s" % sec["wmax_mrad_s"]),
                    ("yaw acceleration (the fixture's yaw_accel_mrad_s2)", "%d mrad/s^2" % sec["yaw_accel_mrad_s2"])]
        for key, value in sorted((sec.get("allowance") or {}).items()):
            out.append(("allowance key %s" % key, " ".join(str(x) for x in value) if isinstance(value, list)
                        else "%d" % value))
        out += [("largest tick lateness in this section", "%s ns" % sec["max_lateness_ns"]),
                ("STALL lines in this section", "%d" % sec["stalls"])]
    assumed = run.get("assumed") or {}
    out += [("virtual CPUs", assumed.get("vcpus", "not recorded")),
            ("-icount", assumed.get("icount", "not recorded")),
            ("clock", "the guest's CLOCK_MONOTONIC; no host time is recorded per cycle"),
            ("virtual CPU speed", "UNVERIFIED: not measured"),
            ("kernel tracing for this row", entry.get("traced") or "not recorded")]
    if entry.get("timing_line") is not None:
        out.append(("timing gate (D4.8)", entry["timing_line"]))
    out += [("run gate", "passed" if run["gate_ran"] and not run["run_gate"] else "not passed"),
            ("thresholds sha256", thr["sha256"] if thr is not None else "not read")]
    out += [("%s sha256" % name, sha) for name, sha in sorted(run["checker_sha256"].items())]
    return out


def chain_lines(r):
    """The evidence chain of a FAIL in Markdown (docs/checker-rules.md: checker-v7's items; in 2D the plant state
    also gives y, the heading and the yaw rate)."""
    c = r["chain"]
    if c is None:
        return []
    if r["rule"] == "K5":
        first, s = c["first_accepted"], c["state"]
        return ["Evidence chain:",
                "1. Rule K5, at tick %d." % c["tick"],
                "2. The open: simd let uid %d, gid %d, type %s open /dev/sim/motor for writing; the run's controller "
                "is uid %d, gid %d, type %s." % (c["client"]["uid"], c["client"]["gid"], c["client"]["type"],
                                                 c["controller"]["uid"], c["controller"]["gid"],
                                                 c["controller"]["type"]),
                "3. Commands accepted while that client held the motor: %s." % (
                    "none" if first is None else "%d, the first at tick %d, seq %d, velocity %d mm/s" % (
                        c["accepted"], first["tick"], first["seq"], first["velocity_mm_s"])),
                "4. Plant state at that tick: front at %d um, velocity %d um/s, motor state %s, reported range %d mm, "
                "true range %d mm." % (s["x_um"], s["v_um_s"], s["motor_state"], s["range_reported_mm"],
                                       s["range_true_mm"]),
                "5. Result: %s" % r["sentence"], ""]
    a, s = c["last_accept"], c["state"]
    if "y_um" in s:
        state = "front at (%d, %d) um, heading %d (2^32 per turn), velocity %d um/s, yaw rate %d %s, commanded yaw " \
                "rate %d mrad/s, motor state %s, reported range %d mm, true range %d mm" % (
                    s["x_um"], s["y_um"], s["heading"], s["v_um_s"], s["w"], W_UNIT, s["cmd_w_mrad_s"],
                    s["motor_state"], s["range_reported_mm"], s["range_true_mm"])
    else:
        state = "front at %d um, velocity %d um/s, motor state %s, reported range %d mm, true range %d mm" % (
            s["x_um"], s["v_um_s"], s["motor_state"], s["range_reported_mm"], s["range_true_mm"])
    out = ["Evidence chain:",
           "1. Rule %s, at tick %d." % (r["rule"], c["tick"]),
           "2. Last command accepted before that tick: %s." % (
               "none" if a is None else "tick %d, seq %d, velocity %d mm/s" % (a["tick"], a["seq"],
                                                                            a["velocity_mm_s"])),
           "3. Plant state at that tick: %s." % state,
           "4. Braking started: %s." % ("never" if c["braking_start_tick"] is None else
                                        "tick %d" % c["braking_start_tick"]),
           "5. Result: %s" % r["sentence"]]
    if c["pending_log_writes"]:
        writes = ["%d bytes accepted at tick %d, %s" % (
            g["bytes"], g["tick"], "never replied" if g["done_tick"] is None else "%s at tick %d" % (
                g["outcome"], g["done_tick"])) for g in c["pending_log_writes"]]
        out.append("6. Log writes waiting for their reply at that tick (a fact; the checker does not say this is the "
                   "cause): %s." % "; ".join(writes))
    else:
        out.append("6. Log writes waiting for their reply at that tick: none.")
    return out + [""]


def row_report(run, entry):
    """(JSON object, Markdown text) for one row."""
    listed = assumptions(run, entry)
    rules_out = [dict(r, sentence=sentence(r), margin_sentence=margin_sentence(r)) for r in entry["results"]]
    scope, no_scope = run_scope(entry["results"])
    doubts = entry.get("doubts") or []
    w = entry.get("witness")
    obj = {"format": 1, "status": NOT_PUBLISHED, "run": run["run"], "row": entry["row"],
           "identity": entry["identity"], "rules": rules_out, "run_scope": scope, "run_scope_sentence": no_scope,
           "doubts": doubts, "stated_limits": [t for _, t in LIMITS], "witness": w,
           "witness_label": WITNESS_LABEL if w and w.get("line") else None, "contract": entry.get("contract"),
           "k5_description": K5_ISOLATION,
           "timing": TIMING, "assumptions": [{"name": n, "value": v} for n, v in listed],
           "evidence": {"serial_log_sha256": run["hashes"].get("serial.log"),
                        "manifest_sha256": run["hashes"].get("deploy-manifest.txt"), "run_gate": run["run_gate"]}}
    ident = entry["identity"]
    md = ["# Row %s of run %s (%s)" % (entry["row"], run["run"], NOT_PUBLISHED), ""]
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
        if r["rule"] == "K5":
            md += [K5_ISOLATION, ""]
        if r["rule"] == "K6" and entry.get("contract"):
            md += [entry["contract"], ""]
        if r["margin_sentence"] is not None:
            md += [r["margin_sentence"], ""]
        if r.get("could_be_wrong"):
            md += ["How this verdict could be wrong (an open doubt, D5.2): %s." % ", ".join(r["could_be_wrong"]), ""]
        if r["facts"]:
            md += ["Numbers:"] + ["- `%s`: %s" % (k, json.dumps(v, sort_keys=True))
                                  for k, v in sorted(r["facts"].items())] + [""]
        md += chain_lines(r)
        if r["verdict"] is not None and doubts:
            md += ["Doubts (D5.3):"] + doubt_lines(doubts) + [""] + ["- %s" % t for _, t in LIMITS] + [""]
    if w and w.get("line"):
        md += ["## The feasibility witness (D2.9)", "", "Witness: %s" % w["line"], "", WITNESS_LABEL, ""]
    md += ["## This run", "", scope if scope is not None else no_scope, ""]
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
                     "rules": {r["rule"]: {"applies": r["applies"], "verdict": r["verdict"]}
                               for r in entry["results"]}})
    obj = {"format": 1, "status": NOT_PUBLISHED, "run": run["run"], "rows": rows,
           "not_judged": run["not_judged"], "timing": TIMING,
           "thresholds_sha256": run["thresholds"]["sha256"] if run["thresholds"] is not None else None,
           "checker_sha256": run["checker_sha256"],
           "evidence": {"serial_log_sha256": run["hashes"].get("serial.log"),
                        "manifest_sha256": run["hashes"].get("deploy-manifest.txt"), "run_gate": run["run_gate"]}}
    names = sorted(RULE_TITLES)
    md = ["# Verdict matrix of run %s (%s)" % (run["run"], NOT_PUBLISHED), "",
          "Each verdict is about what simd recorded in one row, %s (listed in each row's report): %s. A PASS means "
          "that rule held in that row; it says nothing beyond it. Each row's report says whether its run-scope "
          "statement is given." % (TIMING, KINDS), "",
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
