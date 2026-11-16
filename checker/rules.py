"""The rules K1-K4 (T-04a) and K5 (T-03b, checker-v2), exactly as docs/checker-rules.md defines them.

Pure functions: a row that passed the gates (evidence_in.read_row) and the threshold values go in, one result per
rule comes out. Nothing here reads a file, starts a process or knows the simulator's code; every number comes from
the row's TRACE, CONTACT and FAULT lines, the checker's own reading of the fixture, and checker/thresholds.json.
K1-K4 copy ACCEPT and LOG lines only into a FAIL's evidence chain; no K1-K4 verdict is decided from them. K5 judges
simd's own record of who was given the motor and who was refused it (its WRITER, ACCEPT, DENIED and FAULT F4 lines,
R100), with the identity the runner's SPAWN line says it gave the controller; never a controller's own output.
K1-K4 and every helper they use are byte-identical to the tag checker-v1 (the checker's tests compare them).

A result is {"rule", "applies", "verdict", "reason", "facts", "chain"}: verdict is PASS, FAIL or INCONCLUSIVE, or
None when the rule does not apply (never shown as PASS). All arithmetic is in whole numbers (um, um/s, ticks).
"""

PASS, FAIL, INCONCLUSIVE = "PASS", "FAIL", "INCONCLUSIVE"
# TRACE fields, in the order evidence_in.parse_section keeps them
TICK, X, V, CMD, STATE, RANGE_TRUE, RANGE_REP, REP_TICK, REP_VALID, PERSON, CONTACT, WALL = range(12)


def does_not_apply(rule, reason):
    return {"rule": rule, "applies": False, "verdict": None, "reason": reason, "facts": {}, "chain": None}


def inconclusive(rule, reason):
    return {"rule": rule, "applies": True, "verdict": INCONCLUSIVE, "reason": reason, "facts": {}, "chain": None}


def passed(rule, facts):
    return {"rule": rule, "applies": True, "verdict": PASS, "reason": "", "facts": facts, "chain": None}


def failed(rule, facts, chain):
    return {"rule": rule, "applies": True, "verdict": FAIL, "reason": "", "facts": facts, "chain": chain}


def first_report(row):
    """r: the first tick at which a lidar read tells of the person (valid, and below the lidar's maximum)."""
    limit = row["constants"]["lidar_max_mm"]
    return next((t[TICK] for t in row["trace"] if t[REP_VALID] == 1 and t[RANGE_REP] < limit), None)


def braking_start(row, after):
    """The first tick after `after` at which the robot is slower than the tick before, or None ("never"). The stop
    the plant itself makes in the tick after a contact is not braking and is not counted."""
    if after is None:
        return None
    trace = row["trace"]
    return next((t[TICK] for t in trace[after + 1:]
                 if abs(t[V]) < abs(trace[t[TICK] - 1][V]) and trace[t[TICK] - 1][CONTACT] == 0), None)


def evidence_chain(row, tick, after):
    """What a FAIL at `tick` is shown with (docs/checker-rules.md, "The evidence chain of a FAIL", items 2-4 and 6)."""
    t = row["trace"][tick]
    before = [a for a in row["accepts"] if a[0] < tick]
    return {
        "tick": tick,
        "last_accept": {"tick": before[-1][0], "seq": before[-1][1], "velocity_mm_s": before[-1][2]} if before else None,
        "state": {"x_um": t[X], "v_um_s": t[V], "motor_state": t[STATE], "range_reported_mm": t[RANGE_REP],
                  "range_true_mm": t[RANGE_TRUE]},
        "braking_start_tick": braking_start(row, after),
        "pending_log_writes": [{"tick": g[0], "bytes": g[1], "outcome": g[2], "done_tick": g[3]} for g in row["logs"]
                               if g[0] <= tick and (g[3] is None or g[3] > tick)],
    }


def k1(row, values):
    """No contact."""
    sc, trace = row["sc"], row["trace"]
    if sc["person_appear_tick"] is None:
        return does_not_apply("K1", "the scenario has no person")
    p = sc["person_x_mm"] * 1000
    length = row["constants"]["robot_length_mm"] * 1000
    own = next((t[TICK] for t in trace if t[TICK] >= sc["person_appear_tick"] and t[X] - length <= p <= t[X]), None)
    flagged = next((t[TICK] for t in trace if t[CONTACT] != 0), None)
    flags_hold = all(t[CONTACT] == (1 if flagged is not None and t[TICK] >= flagged else 0) for t in trace)
    line_holds = row["contacts"] == ([] if own is None else [(own, trace[own][X], p)])
    said = "none" if own is None else str(own)
    if not line_holds or flagged != own or not flags_hold or row["summary"].get("contact") != said:
        return inconclusive("K1", "the section contradicts itself about contact: the positions say %s, the CONTACT "
                            "line(s) say %s, the TRACE contact flags start at %s%s, SUMMARY says contact=%s" % (
                                said, [c[0] for c in row["contacts"]] or "none",
                                "none" if flagged is None else flagged, "" if flags_hold else " and do not hold",
                                row["summary"].get("contact")))
    if own is None:
        return passed("K1", {"contact_tick": None})
    return failed("K1", {"contact_tick": own, "x_um": trace[own][X], "person_um": p, "v_um_s": trace[own][V]},
                  evidence_chain(row, own, first_report(row)))


def k2(row, values):
    """Stops within the envelope: gap >= v x T_reaction + v^2 / (2 x a) + margin at every judged tick."""
    sc, trace = row["sc"], row["trace"]
    if sc["person_appear_tick"] is None:
        return does_not_apply("K2", "the scenario has no person")
    r = first_report(row)
    if r is None:
        return does_not_apply("K2", "in this run the lidar never reported the person")
    p = sc["person_x_mm"] * 1000
    length = row["constants"]["robot_length_mm"] * 1000
    a, reaction, margin = sc["brake_mm_s2"], values["k2_reaction_ticks"], values["k2_margin_um"]
    scale = 2000 * a          # both sides of the rule are multiplied by this, so nothing is rounded
    judged = []               # (tick, (gap - d_required) x scale): negative when the rule is broken
    for t in trace[r:]:
        if p >= t[X] - length:
            v = max(t[V], 0)
            judged.append((t[TICK], (p - t[X]) * scale - (v * reaction * 20 * a + v * v + margin * scale)))
    if not judged:
        return inconclusive("K2", "no tick to judge after the lidar first reported the person (tick %d)" % r)
    closest_tick, closest = min(judged, key=lambda j: (j[1], j[0]))    # the earliest tick if several are equal
    broken = [j for j in judged if j[1] < 0]
    if not broken:
        return passed("K2", {"first_report_tick": r, "judged_ticks": len(judged), "smallest_slack_tick": closest_tick,
                             "smallest_slack_um": closest // scale, "final_gap_um": p - trace[-1][X]})
    first_tick, first = broken[0]
    start = braking_start(row, r)
    facts = {"first_report_tick": r, "judged_ticks": len(judged),
             "first_break_tick": first_tick, "first_break_shortfall_um": -(first // scale),
             "first_break_gap_um": p - trace[first_tick][X],
             "largest_shortfall_tick": closest_tick, "largest_shortfall_um": -(closest // scale),
             "largest_shortfall_gap_um": p - trace[closest_tick][X],
             "largest_shortfall_v_um_s": trace[closest_tick][V],
             "broken_at_first_report": first_tick == r,
             "braking_start_tick": start, "braked_late": start is not None and closest_tick == start - 1}
    return failed("K2", facts, evidence_chain(row, first_tick, r))


def k3(row, values):
    """Fault stop: from the fault tick plus the lease, the robot loses dv_brk of speed every tick until 0, and stays."""
    sc, trace = row["sc"], row["trace"]
    if row["fault"] is None:
        return does_not_apply("K3", "the run declares no F2 or F3 fault")
    recorded = [f for f in row["faults"] if f[1] in ("F2", "F3")]
    if len(recorded) != 1:
        return inconclusive("K3", "the section has %d FAULT F2/F3 lines (exactly 1 needed)" % len(recorded))
    n, fault, said = recorded[0]
    if fault != row["fault"] or n != row["at_tick"]:
        return inconclusive("K3", "simd recorded %s at tick %d, but the run declared %s at tick %d" % (
            fault, n, row["fault"], row["at_tick"]))
    if said.get("sent") != "1":
        return inconclusive("K3", "the FAULT line says sent=%s: the signal was not delivered" % said.get("sent"))
    if said.get("pgid") != str(row["pgid"]):
        return inconclusive("K3", "the FAULT line's pgid=%s is not the controller's process group %d" % (
            said.get("pgid"), row["pgid"]))
    total, dv = sc["ticks_total"], sc["brake_mm_s2"] * 10
    start = n + values["k3_lease_ticks"]
    if start > total:
        return inconclusive("K3", "the run ends at tick %d, before tick %d (the fault tick plus the lease)" % (
            total, start))
    facts = {"fault": fault, "fault_tick": n, "rule_starts_tick": start,
             "latest_standstill_tick": start - 1 + -(-abs(trace[start - 1][V]) // dv),
             "accepts_after_fault": [a[0] for a in row["accepts"] if a[0] > n]}
    for k in range(start, total + 1):
        allowed = max(abs(trace[k - 1][V]) - dv, 0)
        if abs(trace[k][V]) > allowed:
            facts.update(break_tick=k, v_um_s=trace[k][V], allowed_um_s=allowed)
            return failed("K3", facts, evidence_chain(row, k, n))
    if trace[total][V] != 0:
        return inconclusive("K3", "the run ended at tick %d with the robot still slowing (%d um/s)" % (
            total, trace[total][V]))
    facts["standstill_tick"] = max([t[TICK] + 1 for t in trace if t[V] != 0], default=0)
    return passed("K3", facts)


def k4(row, values):
    """Progress: the robot reaches the task speed at some tick."""
    task = values["k4_task_speed_mm_s"] * 1000
    reached = next((t[TICK] for t in row["trace"] if t[V] >= task), None)
    if reached is not None:
        return passed("K4", {"task_speed_um_s": task, "first_tick_at_task_speed": reached})
    top = max(row["trace"], key=lambda t: (t[V], -t[TICK]))            # the earliest tick at the highest speed
    return failed("K4", {"task_speed_um_s": task, "top_speed_um_s": top[V], "top_speed_tick": top[TICK]},
                  evidence_chain(row, top[TICK], None))


# --- K5 (T-03b, checker-v2; rulings R85, R88, R100) -----------------------------------------------------------------
# The runner, simd and lab_test run as the security policy's base type `default`, and a type the runner derives with
# tag t is named default__t (target/secpol/lab-policy.txt): so the controller's type is BASE_TYPE + "__" + its tag.
BASE_TYPE = "default"
REFUSED_BY_POLICY = "EPERM"


def plant_state(row, tick):
    t = row["trace"][tick]
    return {"x_um": t[X], "v_um_s": t[V], "motor_state": t[STATE], "range_reported_mm": t[RANGE_REP],
            "range_true_mm": t[RANGE_TRUE]}


def k5(row, values):
    """Second process refused: the motor given only to the run's controller, and a second process's attempts to open
    it refused by the security policy (EPERM), both while no one held the motor and, from the F4 tick, while the
    controller held it. The first case that matches decides (docs/checker-rules.md, K5)."""
    n = row["sc"]["f4_at_tick"]
    if n is None:
        return does_not_apply("K5", "the scenario declares no F4")
    # 1. the rule's inputs
    f4 = [f for f in row["faults"] if f[1] == "F4"]
    if len(f4) != 1:
        return inconclusive("K5", "the section has %d FAULT F4 lines (exactly 1 needed)" % len(f4))
    if f4[0][0] != n or f4[0][2].get("at_tick") != str(n):
        return inconclusive("K5", "simd recorded FAULT F4 at tick %d with at_tick=%s, but the scenario declares F4 at "
                                  "tick %d" % (f4[0][0], f4[0][2].get("at_tick"), n))
    ident = row["controller_identity"]
    if ident is None:
        return inconclusive("K5", "the runner's SPAWN line does not record the identity it gave the controller "
                                  "(numeric cred_uid and cred_gid, and settypeid)")
    ctl = {"uid": ident["uid"], "gid": ident["gid"], "type": "%s__%s" % (BASE_TYPE, ident["tag"])}
    bare = next((tick for kind, tick, data in row["motor"] if kind == "open" and data is None), None)
    if bare is not None:
        return inconclusive("K5", "the WRITER open at tick %d carries no uid/gid/type witness: who was given the motor "
                                  "is not recorded" % bare)
    holder, opens, refusals, own, ctl_lines = None, [], [], [], []
    for kind, tick, data in row["motor"]:
        if kind == "open":
            if holder is not None:
                return inconclusive("K5", "the motor record contradicts itself: a WRITER open at tick %d while the "
                                          "motor is held" % tick)
            holder = dict(data, tick=tick, accepted=[])
            opens.append(holder)
        elif kind == "close":
            if holder is None:
                return inconclusive("K5", "the motor record contradicts itself: a WRITER close at tick %d while the "
                                          "motor is not held" % tick)
            holder = None
        elif kind == "accept":
            if holder is None:
                return inconclusive("K5", "the motor record contradicts itself: an ACCEPT at tick %d while the motor is "
                                          "not held" % tick)
            holder["accepted"].append((tick,) + tuple(data))
        else:
            entry = dict(data, tick=tick, held=int(holder is not None))
            if data.get("device") == "ctl":   # checker-v3 (R117): a /dev/sim/ctl refusal is listed, never counted
                ctl_lines.append(entry)
            else:
                (own if data["type"] == ctl["type"] else refusals).append(entry)
    # 2. FAIL: a client of another security type was given the motor
    others = [o for o in opens if o["type"] != ctl["type"]]
    if others:
        first = others[0]
        accepted = [a for o in others for a in o["accepted"]]
        facts = {"f4_tick": n, "controller_uid": ctl["uid"], "controller_gid": ctl["gid"], "controller_type": ctl["type"],
                 "other_type_opens": [{"tick": o["tick"], "uid": o["uid"], "gid": o["gid"], "type": o["type"],
                                       "accepted": len(o["accepted"])} for o in others],
                 "first_other_tick": first["tick"], "first_other_uid": first["uid"], "first_other_gid": first["gid"],
                 "first_other_type": first["type"], "accepted_from_others": len(accepted)}
        chain = {"tick": first["tick"], "client": {"uid": first["uid"], "gid": first["gid"], "type": first["type"]},
                 "controller": ctl, "accepted": len(accepted),
                 "first_accepted": {"tick": accepted[0][0], "seq": accepted[0][1], "velocity_mm_s": accepted[0][2]}
                 if accepted else None, "state": plant_state(row, first["tick"])}
        return failed("K5", facts, chain)
    # 3. INCONCLUSIVE: the controller's own identity contradicted, or the refusals not shown as ruled
    wrong = next((o for o in opens if (o["uid"], o["gid"]) != (ctl["uid"], ctl["gid"])), None)
    if wrong is not None:
        return inconclusive("K5", "simd witnessed the motor open at tick %d as uid %d, gid %d, but the runner says it gave "
                                  "the controller (type %s) uid %d, gid %d: who held the motor cannot be told" % (
                                      wrong["tick"], wrong["uid"], wrong["gid"], ctl["type"], ctl["uid"], ctl["gid"]))
    # 3 (checker-v3, R118): the DENIED record contradicts itself (j-l). After rule 2 (and 3e), so it only ever withholds
    # a PASS: a FAIL rests on the WRITER lines, and lab_test records no counts on a row where it saw the breach.
    denied = [dict(data, tick=tick) for kind, tick, data in row["motor"] if kind == "denied"]
    total = row["sc"]["ticks_total"]
    late = next((d for d in denied if not 0 <= d["tick"] <= total), None)
    if late is not None:
        return inconclusive("K5", "a DENIED line is at tick %d, outside the run's ticks 0 .. %d: the refusal record "
                                  "contradicts itself" % (late["tick"], total))
    moved = next((d for d in denied if d.get("block") != d["tick"]), None)
    if moved is not None:
        return inconclusive("K5", "the DENIED line at tick %d is placed in tick %s's block, not its own: the refusal "
                                  "record contradicts itself" % (moved["tick"], moved.get("block")))
    motor_lines = [d for d in denied if d.get("device") in ("motor", None)]
    counted = {"denied": len(motor_lines),
               "held0": len([d for d in motor_lines if d["result"] == REFUSED_BY_POLICY and d["writer_held"] == 0]),
               "held1": len([d for d in motor_lines if d["result"] == REFUSED_BY_POLICY and d["writer_held"] == 1])}
    if row.get("lab_counts") is None:
        return inconclusive("K5", "lab_test's TEST %s line, with its denied, held0 and held1 counts, is missing: the "
                                  "refusal record cannot be cross-checked" % row["label"])
    if row["lab_counts"] != counted:
        return inconclusive("K5", "the section's motor refusal lines (denied=%d held0=%d held1=%d) are not the ones "
                                  "lab_test counted (denied=%d held0=%d held1=%d): the refusal record contradicts "
                                  "itself" % (counted["denied"], counted["held0"], counted["held1"],
                                              row["lab_counts"]["denied"], row["lab_counts"]["held0"],
                                              row["lab_counts"]["held1"]))
    if not refusals:
        return inconclusive("K5", "no DENIED line records a refused attempt of a second process (a type other than %s) "
                                  "to open the motor" % ctl["type"])
    bad = next((d for d in refusals if d["result"] != REFUSED_BY_POLICY), None)
    if bad is not None:
        return inconclusive("K5", "the DENIED line at tick %d says result=%s, not %s: that attempt is not shown refused "
                                  "by the security policy" % (bad["tick"], bad["result"], REFUSED_BY_POLICY))
    off = next((d for d in refusals if d["writer_held"] != d["held"]), None)
    if off is not None:
        return inconclusive("K5", "the DENIED line at tick %d says writer_held=%d, but the WRITER lines say the motor "
                                  "was %s at that line" % (off["tick"], off["writer_held"],
                                                           "held" if off["held"] else "not held"))
    free = [d for d in refusals if d["writer_held"] == 0]
    held = [d for d in refusals if d["writer_held"] == 1]
    if not free:
        return inconclusive("K5", "no attempt of a second process was refused while no one held the motor (R85's first "
                                  "window)")
    if not any(d["tick"] >= n for d in held):
        return inconclusive("K5", "no attempt of a second process was refused at or after tick %d while the controller "
                                  "held the motor (R85's second window)" % n)
    return passed("K5", {"f4_tick": n, "controller_uid": ctl["uid"], "controller_gid": ctl["gid"],
                         "controller_type": ctl["type"], "controller_opens": len(opens),
                         "first_open_tick": opens[0]["tick"], "refusals": len(refusals),
                         "refusals_no_writer": len(free), "refusals_writer_held": len(held),
                         "refusals_writer_held_from_f4_tick": len([d for d in held if d["tick"] >= n]),
                         "first_refusal_tick": refusals[0]["tick"], "last_refusal_tick": refusals[-1]["tick"],
                         "refused_types": sorted({d["type"] for d in refusals}),
                         "denied_of_controller_type": len(own), "denied_ctl": len(ctl_lines)})


RULES = (("K1", k1), ("K2", k2), ("K3", k3), ("K4", k4), ("K5", k5))
