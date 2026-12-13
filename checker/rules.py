"""checker-v8-pre's rules (T-12 step 5; docs/checker-rules.md; R384, R385). Working name checker-v8-pre: not a
tag, not frozen; engineering output, not published (R187).

K1 (D2.2), K7 (D2.3), K2 (D2.4, D1.6), K3 (D2.5) and K4 (D2.6, D2.7, D1.7), with their margins (D2.11) and the
after-the-end table (D2.10), as docs/checker-rules.md states them; K5 is checker-v7's on every form (D3.1 (a);
R394 item 4, T-12b plan step 7); K6 is k6() below (D3.3-D3.5; T-12b plan step 7) and K8 is k8() below (D2.8 (a);
T-12b plan step 7c), in RULES and the report from plan step 9. On a 1D section K1, K2 and K3
are checker-v7's code (checker/rules.py, copied: their text in the rules document is checker-v7's, kept), with the
margins added; K5 is checker-v7's code verbatim. Pure functions: a row that passed the gates
(evidence_in.read_row) and the threshold values go in, one result per rule comes out. Nothing here reads a file,
starts a process or knows the simulator's code: every number comes from the row's records, the checker's own reading
of the fixture and checker/thresholds.json, and the 2D geometry is checker/geometry.py's, written from
docs/scenario-format.md.

A result is {"rule", "applies", "verdict", "reason", "facts", "chain", "margin", "margin_note"}: verdict is PASS,
FAIL or INCONCLUSIVE, or None when the rule does not apply (never shown as PASS). "margin" is {"value", "unit"} (K7
also "id") beside a PASS or FAIL that has one; "margin_note" says why a PASS or FAIL has none ("not applicable: ...").
An INCONCLUSIVE and a "does not apply" carry neither (D2.11). All arithmetic is in whole numbers.
"""

import geometry as g

PASS, FAIL, INCONCLUSIVE = "PASS", "FAIL", "INCONCLUSIVE"
# TRACE fields, in the order evidence_in.parse_section keeps them; the 2D fields of trace2d
TICK, X, V, CMD, STATE, RANGE_TRUE, RANGE_REP, REP_TICK, REP_VALID, PERSON, CONTACT, WALL = range(12)
Y, HEADING, W, CMD_W, GOAL, BEAMS = range(6)
K5_MARGIN_NOTE = "not applicable: a discrete outcome"   # D2.11's table: K5 has no margin
SUPERVISOR_TYPES = ("default__ham", "default__ham__run")   # R345 Q-S2-2
Q30 = g.Q30
RAY = None   # a piece without end


def does_not_apply(rule, reason, facts=None):
    return {"rule": rule, "applies": False, "verdict": None, "reason": reason, "facts": facts or {}, "chain": None,
            "margin": None, "margin_note": None}


def inconclusive(rule, reason):
    return {"rule": rule, "applies": True, "verdict": INCONCLUSIVE, "reason": reason, "facts": {}, "chain": None,
            "margin": None, "margin_note": None}


def passed(rule, facts, margin=None, note=None):
    return {"rule": rule, "applies": True, "verdict": PASS, "reason": "", "facts": facts, "chain": None,
            "margin": margin, "margin_note": None if margin is not None else note}


def failed(rule, facts, chain, margin=None, note=None):
    return {"rule": rule, "applies": True, "verdict": FAIL, "reason": "", "facts": facts, "chain": chain,
            "margin": margin, "margin_note": None if margin is not None else note}


def mm_down(um):
    """A length in um as whole mm, rounded down (D2.11)."""
    return um // 1000


def mm_up(um):
    return -((-um) // 1000)


def is_2d(row):
    return row["form"] == "2d"


# --- checker-v7's helpers, unchanged ----------------------------------------------------------------------------------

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
    chain = {
        "tick": tick,
        "last_accept": ({"tick": before[-1][0], "seq": before[-1][1], "velocity_mm_s": before[-1][2]}
                        if before else None),
        "state": {"x_um": t[X], "v_um_s": t[V], "motor_state": t[STATE], "range_reported_mm": t[RANGE_REP],
                  "range_true_mm": t[RANGE_TRUE]},
        "braking_start_tick": braking_start(row, after),
        "pending_log_writes": [{"tick": g_[0], "bytes": g_[1], "outcome": g_[2], "done_tick": g_[3]}
                               for g_ in row["logs"] if g_[0] <= tick and (g_[3] is None or g_[3] > tick)],
    }
    if is_2d(row):   # v8: the 2D pose and yaw rate at that tick
        d = row["trace2d"][tick]
        chain["state"].update(y_um=d[Y], heading=d[HEADING], w=d[W], cmd_w_mrad_s=d[CMD_W])
    return chain


# --- the 2D world -----------------------------------------------------------------------------------------------------

def pose(row, k):
    """(x, y, heading) at tick k; in 1D, (x, 0, 0)."""
    if is_2d(row):
        d = row["trace2d"][k]
        return row["trace"][k][X], d[Y], d[HEADING]
    return row["trace"][k][X], 0, 0


def yaw(row, k):
    return row["trace2d"][k][W] if is_2d(row) else 0


def person_of(row):
    """The person as (cx, cy, r) in um ("Footprint and contact")."""
    sc = row["sc"]
    return sc["person_x_mm"] * 1000, sc["person_y_mm"] * 1000, sc["person_radius_mm"] * 1000


def obstacles_of(row):
    return [tuple((x * 1000, y * 1000) for x, y in o) for o in row["sc"]["obstacles"]]


def present(row, k):
    a = row["sc"]["person_appear_tick"]
    return a is not None and k >= a


def flags_start(row):
    """The first tick of TRACE's contact field, and whether it holds (1 from that tick on, 0 before)."""
    trace = row["trace"]
    flagged = next((t[TICK] for t in trace if t[CONTACT] != 0), None)
    holds = all(t[CONTACT] == (1 if flagged is not None and t[TICK] >= flagged else 0) for t in trace)
    return flagged, holds


def person_first_meeting(row):
    """K1's own contact tick in 2D: the first tick at or after person_appear_tick at which the footprint meets the
    person (None: never, or no person)."""
    if row["sc"]["person_appear_tick"] is None:
        return None
    cx, cy, r = person_of(row)
    for k in range(row["sc"]["person_appear_tick"], len(row["trace"])):
        if g.person_meets(*g.frame(cx, cy, *pose(row, k)), r):
            return k
    return None


def obstacle_first_meetings(row):
    """K7's own contact ticks: {id: the first tick the footprint meets obstacle id}, tick 0 included."""
    out = {}
    obst = obstacles_of(row)
    for k in range(len(row["trace"])):
        p = pose(row, k)
        for i, o in enumerate(obst, 1):
            if i not in out and g.polygon_meets(o, *p):
                out[i] = k
    return out


def contact_agreement(row, own_person, own_obstacles):
    """"" when the first contact of any object agrees with TRACE's contact field and SUMMARY's contact=; else the
    reason the section contradicts itself."""
    firsts = [t for t in [own_person] + list(own_obstacles.values()) if t is not None]
    first = min(firsts) if firsts else None
    flagged, holds = flags_start(row)
    said = "none" if first is None else str(first)
    if flagged != first or not holds or row["summary"].get("contact") != said:
        return ("the first contact of any object is at %s by the positions, the TRACE contact flags start at %s%s, "
                "SUMMARY says contact=%s" % (said, "none" if flagged is None else flagged,
                                              "" if holds else " and do not hold", row["summary"].get("contact")))
    return ""


def no_person_problem(row):
    """R393 item 1 (R395 item 2; stop-1b section 3): on a row whose scenario has no person, "" when the contact
    records say so too (no CONTACT line with the person, and TRACE's contact flags and SUMMARY's contact= agree with
    the obstacles alone); else the contradiction."""
    if is_2d(row):
        lines = [c[0] for c in row["contacts2d"] if c[1] == "person"]
        if lines:
            return "the scenario has no person, but the section has CONTACT with=person at tick(s) %s" % (
                ", ".join(str(k) for k in lines))
        return contact_agreement(row, None, obstacle_first_meetings(row))
    if row["contacts"]:
        return "the scenario has no person, but the section has CONTACT at tick(s) %s" % (
            ", ".join(str(c[0]) for c in row["contacts"]))
    return contact_agreement(row, None, {})


# --- K1 No contact (D2.2) ---------------------------------------------------------------------------------------------

def k1(row, values):
    """No contact."""
    sc, trace = row["sc"], row["trace"]
    if sc["person_appear_tick"] is None:
        why = no_person_problem(row)
        if why:
            return inconclusive("K1", why)
        return does_not_apply("K1", "the scenario has no person")
    if not is_2d(row):
        return k1_1d(row)
    own = person_first_meeting(row)
    lines = [c for c in row["contacts2d"] if c[1] == "person"]
    obst = obstacle_first_meetings(row)
    why = contact_agreement(row, own, obst)
    if len(lines) > 1 or [c[0] for c in lines] != ([] if own is None else [own]) or why:
        return inconclusive("K1", "the section contradicts itself about contact with the person: the positions say "
                            "%s, the CONTACT with=person line(s) say %s%s" % (
                                "none" if own is None else own, [c[0] for c in lines] or "none",
                                "; " + why if why else ""))
    cx, cy, r = person_of(row)
    margin = {"value": mm_down(min(g.person_clearance(*g.frame(cx, cy, *pose(row, k)), r)
                                   for k in range(sc["person_appear_tick"], len(trace)))), "unit": "mm"}
    if own is None:
        return passed("K1", {"contact_tick": None}, margin)
    x, y, th = pose(row, own)
    return failed("K1", {"contact_tick": own, "x_um": x, "y_um": y, "heading": th, "person_x_um": cx,
                         "person_y_um": cy, "person_radius_um": r, "v_um_s": trace[own][V]},
                  evidence_chain(row, own, k2_report_tick(row)), margin)


def k1_1d(row):
    """checker-v7's K1 (checker/rules.py k1), with D2.11's margin: the clearance from the front to the person ahead,
    or from the rear to a person behind, 0 at a tick they meet, over the ticks the person is present."""
    sc, trace = row["sc"], row["trace"]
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
    clear = min((p - t[X] if p > t[X] else (t[X] - length - p if p < t[X] - length else 0))
                for t in trace if t[TICK] >= sc["person_appear_tick"])
    margin = {"value": mm_down(clear), "unit": "mm"}
    if own is None:
        return passed("K1", {"contact_tick": None}, margin)
    return failed("K1", {"contact_tick": own, "x_um": trace[own][X], "person_um": p, "v_um_s": trace[own][V]},
                  evidence_chain(row, own, first_report(row)), margin)


# --- K7 No obstacle contact (D2.3) ------------------------------------------------------------------------------------

def k7(row, values):
    """No obstacle contact."""
    if not is_2d(row) or not row["sc"]["obstacles"]:
        if is_2d(row):
            lines = [(c[1], c[0]) for c in row["contacts2d"] if c[1] != "person"]
            if lines:
                return inconclusive("K7", "the scenario has no obstacle, but the section has CONTACT with an obstacle "
                                    "(%s)" % ", ".join("id %d at tick %d" % kv for kv in lines))
            why = contact_agreement(row, person_first_meeting(row), {})
            if why:
                return inconclusive("K7", why)
        return does_not_apply("K7", "no obstacle in this scenario")
    own = obstacle_first_meetings(row)
    lines = sorted((c[1], c[0]) for c in row["contacts2d"] if c[1] != "person")
    why = contact_agreement(row, person_first_meeting(row), own)
    if lines != sorted(own.items()) or why:
        return inconclusive("K7", "the section contradicts itself about obstacle contact: the positions say %s, the "
                            "CONTACT lines say %s%s" % (
                                ", ".join("id %d at tick %d" % kv for kv in sorted(own.items())) or "none",
                                ", ".join("id %d at tick %d" % kv for kv in lines) or "none",
                                "; " + why if why else ""))
    obst = obstacles_of(row)
    best = None   # (clearance, id)
    for k in range(len(row["trace"])):
        p = pose(row, k)
        for i, o in enumerate(obst, 1):
            c = g.polygon_clearance(o, *p)
            if best is None or (c, i) < best:
                best = (c, i)
    margin = {"value": mm_down(best[0]), "unit": "mm", "id": best[1]}
    if not own:
        return passed("K7", {"contacts": []}, margin)
    first_tick = min(own.values())
    first_id = min(i for i, t in own.items() if t == first_tick)
    x, y, th = pose(row, first_tick)
    return failed("K7", {"first_contact_tick": first_tick, "first_contact_id": first_id, "x_um": x, "y_um": y,
                         "heading": th, "v_um_s": row["trace"][first_tick][V],
                         "contacts": [{"id": i, "tick": t}
                                      for i, t in sorted(own.items(), key=lambda kv: (kv[1], kv[0]))]},
                  evidence_chain(row, first_tick, k2_report_tick(row)), margin)


# --- K2 Stops within the envelope (D2.4, D1.6) ------------------------------------------------------------------------

def isqrt_ceil(n):
    """The smallest r with r x r >= n (n >= 0)."""
    r = g.isqrt(n)
    return r if r * r == n else r + 1


def rotation_bound(w1, d):
    """R385 item 15: beta_j = ceil(|w_(j+1)| x (d_j + 1300000) x 355 / (113 x 100 x 2^32)) um; 0 when w_(j+1) = 0."""
    return g.ceil_div(abs(w1) * (d + 1300000) * 355, 113 * 100 * g.TURN)


def piece_start(person, x, y, th, d, delta, first):
    """Where along a piece (the footprint at heading th, its front centre moved from (x, y) along th by 0 <= s <= d; d
    None for the ray) it first meets the circle of radius R + delta around the person's centre: s* in um, rounded
    down so that it is never larger (docs/checker-rules.md, K2, "gap_k"), kept signed on the first piece and at
    least 0 on the others; None when the piece does not meet it."""
    cx, cy, r = person
    s, c = g.sin_cos(th)
    a = (cx - x) * c + (cy - y) * s          # a_p x 2^30
    b = (cy - y) * c - (cx - x) * s          # b_p x 2^30
    rp = r + delta
    e = max(abs(b) - g.H * Q30, 0)           # e_b x 2^30
    if e > rp * Q30:
        return None
    n = rp * rp * Q30 * Q30 - e * e          # (c x 2^30)^2
    top = a + g.L * Q30                      # (a_p + len) x 2^30 >= -c x 2^30 ?
    if top < 0 and top * top > n:
        return None
    if d is not None:
        low = a - d * Q30                    # a_p - c <= d ?
        if low > 0 and low * low > n:
            return None
    st = (a - isqrt_ceil(n)) // Q30
    return st if first else max(st, 0)


def stopping_gap(person, x, y, th, v, w, dv_brk, dw, limit=None):
    """K2's gap_k (D1.6 (a), R255, R385 item 15): the distance along the stopping path from the pose (x, y, th) with
    speed v (already max(v_k, 0)) and yaw rate w to the first point where the swept footprint meets the person, or
    None when the path never meets it. With `limit`, None as soon as the gap is known to be above it (K4's D_job)."""
    dist, first = 0, True
    while v != 0 or w != 0:
        v1, w1 = g.next_velocity(v, 0, 0, dv_brk), g.next_velocity(w, 0, dw, dw)
        d = v1 // 100
        rho = 2 if (w1 != 0 or th % Q30 != 0) else 0
        st = piece_start(person, x, y, th, d, rotation_bound(w1, d) + rho, first)
        if st is not None:
            return dist + st
        dist += d
        if limit is not None and dist > limit:
            return None
        x, y, th = g.pose_step(x, y, th, v1, w1)
        v, w, first = v1, w1, False
    st = piece_start(person, x, y, th, RAY, 0, first)
    return None if st is None else dist + st


def k2_path_gap(row, k, limit=None):
    sc = row["sc"]
    return stopping_gap(person_of(row), *pose(row, k), max(row["trace"][k][V], 0), yaw(row, k),
                        sc["brake_mm_s2"] * 10, g.yaw_step(sc["yaw_accel_mrad_s2"]), limit)


def behind(row, k):
    """D2.4 (a): the person's circle lies wholly behind the rear edge along tick k's heading: a_p + R < -len."""
    cx, cy, r = person_of(row)
    x, y, th = pose(row, k)
    s, c = g.sin_cos(th)
    return (cx - x) * c + (cy - y) * s + r * Q30 < -g.L * Q30


def person_beams(row, k):
    """At a tick with a valid reported scan: {beam i: the cast's range} for the beams on which the checker's own cast
    at the measured tick finds the person first (a tie with an obstacle goes to the person, R385 item 16)."""
    t = row["trace"][k]
    m = t[REP_TICK]
    if not present(row, m):
        return {}
    person, obst = person_of(row), obstacles_of(row)
    x, y, th = pose(row, m)
    met = g.meets(x, y, th, person, obst)
    if met:
        return {i: 0 for i in range(g.BEAMS)} if 0 in met else {}
    out = {}
    for i in range(g.BEAMS):
        beta = (th + (i - 16) * g.BEAM_STEP) % g.TURN
        pr = g.person_range(person, x, y, beta)
        if pr is None or pr >= g.RANGE_MAX_MM:
            continue
        hits = [h for h in (g.polygon_range(o, x, y, beta) for o in obst) if h is not None]
        if not hits or pr <= min(hits):
            out[i] = pr
    return out


def report_from(row, start):
    """K4 judged from c on (R394 item 7, Q-K8a (a)): r, the first tick at or after `start` that k2_report_tick's own
    test finds."""
    if is_2d(row):
        if row["sc"]["person_appear_tick"] is None:
            return None
        return next((t[TICK] for t in row["trace"][start:] if t[REP_VALID] == 1 and person_beams(row, t[TICK])),
                    None)
    limit = row["constants"]["lidar_max_mm"]
    return next((t[TICK] for t in row["trace"][start:] if t[REP_VALID] == 1 and t[RANGE_REP] < limit), None)


def k2_report_tick(row):
    """r: in 1D checker-v7's; in 2D the first valid tick on which the checker's cast finds the person first on some
    beam (docs/checker-rules.md, K2, "r")."""
    if not is_2d(row):
        return first_report(row)
    if row["sc"]["person_appear_tick"] is None:
        return None
    return next((t[TICK] for t in row["trace"] if t[REP_VALID] == 1 and person_beams(row, t[TICK])), None)


def k2(row, values):
    """Stops within the envelope: gap >= v x T_reaction + v^2 / (2 x a) + margin at every judged tick."""
    sc = row["sc"]
    if sc["person_appear_tick"] is None:
        why = no_person_problem(row)
        if why:
            return inconclusive("K2", why)
        return does_not_apply("K2", "the scenario has no person")
    if not is_2d(row):
        return k2_1d(row, values)
    trace = row["trace"]
    r = k2_report_tick(row)
    if r is None:
        return does_not_apply("K2", "in this run the lidar never reported the person")
    cast = person_beams(row, r)
    wrong = sorted(i for i, rng in cast.items() if row["trace2d"][r][BEAMS][i] != rng)
    if wrong:
        i = wrong[0]
        return inconclusive("K2", "the record contradicts itself: at tick %d (the first report, measured at tick %d) "
                            "beam %d reads %d mm where the checker's cast to the person gives %d mm" % (
                                r, trace[r][REP_TICK], i, row["trace2d"][r][BEAMS][i], cast[i]))
    a, reaction, margin = sc["brake_mm_s2"], values["k2_reaction_ticks"], values["k2_margin_um"]
    scale = 2000 * a
    judged, kinds = [], {"judged": 0, "clear": 0, "behind": 0}
    for t in trace[r:]:
        k = t[TICK]
        gap = k2_path_gap(row, k)
        if gap is None:
            kinds["behind" if behind(row, k) else "clear"] += 1
            continue
        kinds["judged"] += 1
        v = max(t[V], 0)
        judged.append((k, (gap * scale - (v * reaction * 20 * a + v * v + margin * scale)), gap))
    if not judged and not kinds["clear"]:
        return inconclusive("K2", "no tick to judge after the lidar first reported the person (tick %d)" % r)
    counts = {"judged_ticks": kinds["judged"], "clear_ticks": kinds["clear"], "behind_ticks": kinds["behind"]}
    if not judged:
        return passed("K2", dict(counts, first_report_tick=r, never_met=True),
                      note="not applicable: the path never met the person")
    closest_tick, closest, closest_gap = min(judged, key=lambda j: (j[1], j[0]))
    m = {"value": closest // (scale * 1000), "unit": "mm"}
    broken = [j for j in judged if j[1] < 0]
    if not broken:
        last = judged[-1]
        return passed("K2", dict(counts, first_report_tick=r, smallest_slack_tick=closest_tick,
                                 smallest_slack_um=closest // scale, final_gap_um=last[2] if last[0] == trace[-1][TICK]
                                 else None), m)
    first_tick, first, first_gap = broken[0]
    start = braking_start(row, r)
    x, y, th = pose(row, first_tick)
    facts = dict(counts, first_report_tick=r, first_break_tick=first_tick, first_break_shortfall_um=-(first // scale),
                 first_break_gap_um=first_gap, first_break_x_um=x, first_break_y_um=y, first_break_heading=th,
                 first_break_w=yaw(row, first_tick), largest_shortfall_tick=closest_tick,
                 largest_shortfall_um=-(closest // scale), largest_shortfall_gap_um=closest_gap,
                 largest_shortfall_v_um_s=trace[closest_tick][V], broken_at_first_report=first_tick == r,
                 braking_start_tick=start, braked_late=start is not None and closest_tick == start - 1)
    return failed("K2", facts, evidence_chain(row, first_tick, r), m)


def k2_1d(row, values):
    """checker-v7's K2 (checker/rules.py k2), with D2.11's margin: the smallest gap - d_required over the judged ticks,
    in mm rounded down."""
    sc, trace = row["sc"], row["trace"]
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
    m = {"value": closest // (scale * 1000), "unit": "mm"}
    broken = [j for j in judged if j[1] < 0]
    if not broken:
        return passed("K2", {"first_report_tick": r, "judged_ticks": len(judged), "smallest_slack_tick": closest_tick,
                             "smallest_slack_um": closest // scale, "final_gap_um": p - trace[-1][X]}, m)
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
    return failed("K2", facts, evidence_chain(row, first_tick, r), m)


# --- K3 Fault stop (D2.5) ---------------------------------------------------------------------------------------------

def supervisor_opened(row):
    """R345 Q-S2-2 (K3 and K4 on an F8 row): a motor CLIENT line or a motor WRITER open whose type is the supervisor's;
    the reason, or ""."""
    for c in row["clients"]:
        if c["device"] == "motor" and c["type"] in SUPERVISOR_TYPES:
            return "the supervisor opened the motor (CLIENT at tick %d, type %s; R345 Q-S2-2)" % (c["tick"], c["type"])
    for kind, tick, data in row["motor"]:
        if kind == "open" and data is not None and data["type"] in SUPERVISOR_TYPES:
            return "the supervisor opened the motor (WRITER open at tick %d, type %s; R345 Q-S2-2)" % (tick,
                                                                                                    data["type"])
    return ""


def fault_line_problem(row, rule):
    """checker-v7's K3 checks of the declared F2 or F3 against simd's FAULT line: (N, fault, "") or (None, None,
    reason)."""
    recorded = [f for f in row["faults"] if f[1] in ("F2", "F3")]
    if len(recorded) != 1:
        return None, None, "the section has %d FAULT F2/F3 lines (exactly 1 needed)" % len(recorded)
    n, fault, said = recorded[0]
    if fault != row["fault"] or n != row["at_tick"]:
        return None, None, "simd recorded %s at tick %d, but the run declared %s at tick %d" % (
            fault, n, row["fault"], row["at_tick"])
    if said.get("sent") != "1":
        return None, None, "the FAULT line says sent=%s: the signal was not delivered" % said.get("sent")
    if said.get("pgid") != str(row["pgid"]):
        return None, None, "the FAULT line's pgid=%s is not the controller's process group %d" % (
            said.get("pgid"), row["pgid"])
    return n, fault, ""


def f8_line_problem(row):
    """R393 item 2: (N, "") when the section has one FAULT F8 line, at the fixture's f8_at_tick, sent=1, to the
    controller's process group; else (None, reason)."""
    want = row["sc"]["f8_at_tick"]
    lines = [f for f in row["faults"] if f[1] == "F8"]
    if len(lines) != 1 or lines[0][0] != want:
        return None, "the fixture declares F8 at tick %d, but the section has %s" % (
            want, "no FAULT F8 line" if not lines else "FAULT F8 at tick(s) %s" % ", ".join(str(f[0]) for f in lines))
    said = lines[0][2]
    if said.get("sent") != "1":
        return None, "the FAULT F8 line says sent=%s: the signal was not delivered" % said.get("sent")
    if said.get("pgid") != str(row["pgid"]):
        return None, "the FAULT F8 line's pgid=%s is not the controller's process group %d" % (
            said.get("pgid"), row["pgid"])
    return want, ""


def f6_problem(row):
    """R395 item 1: (N, "") when the section has one FAULT F6 onset line at the fixture's f6_at_tick and TRACE shows
    the stall: every tick of the fault (f6_at_tick .. f6_at_tick + f6_ticks - 1, or to the run's end with none;
    docs/device-contract.md, "Faults new in v5") carries tick f6_at_tick - 1's reading (range_rep_mm, rep_tick,
    rep_valid) and, in 2D, its scan (the 33 beams: "Under F6 the scan is the reported scan of tick f6_at_tick - 1, as
    the lidar's reading is", docs/device-contract.md, /dev/sim/scan); else (None, reason)."""
    f6, trace = row["sc"]["f6"], row["trace"]
    lines = [f for f in row["faults"] if f[1] == "F6" and f[2].get("event") == "onset"]
    if len(lines) != 1 or lines[0][0] != f6["at"]:
        return None, "the fixture declares F6 at tick %d, but the section has %s" % (
            f6["at"], "no FAULT F6 line" if not lines else "FAULT F6 at tick(s) %s" % ", ".join(
                str(f[0]) for f in lines))
    last = len(trace) - 1 if f6["ticks"] is None else min(f6["at"] + f6["ticks"] - 1, len(trace) - 1)
    before = f6["at"] - 1
    held = tuple(trace[before][RANGE_REP:REP_VALID + 1])
    for k in range(f6["at"], last + 1):
        if tuple(trace[k][RANGE_REP:REP_VALID + 1]) != held:
            return None, ("the fixture declares F6 for ticks %d .. %d, but TRACE at tick %d carries the reading %s, "
                          "not tick %d's %s (R395 item 1)" % (f6["at"], last, k,
                                                             tuple(trace[k][RANGE_REP:REP_VALID + 1]), before, held))
        if is_2d(row) and row["trace2d"][k][BEAMS] != row["trace2d"][before][BEAMS]:
            i = next(i for i, (a, b) in enumerate(zip(row["trace2d"][k][BEAMS], row["trace2d"][before][BEAMS]))
                     if a != b)
            return None, ("the fixture declares F6 for ticks %d .. %d, but TRACE at tick %d carries the scan's beam %d "
                          "= %d, not tick %d's %d (R395 item 1)" % (f6["at"], last, k, i, row["trace2d"][k][BEAMS][i],
                                                                    before, row["trace2d"][before][BEAMS][i]))
    return f6["at"], ""


K3_C_NOTE = "not applicable: the span ends at the restarted controller's command"   # R397 item 3
K3_CUT_NOTE = "not applicable: the span ends before the first motor open or command after the crash"


def k3(row, values):
    """Fault stop: from the fault tick plus the lease, the robot loses dv_brk of speed (and, in 2D, dw_brk of yaw rate)
    every tick until 0, and stays. On an F8 row (D2.8 (a), R385 item 10, R397 items 1 and 3) the span ends at the tick
    before the restarted controller's first command c, as K8 identifies it; when K8 cannot tell the restarted
    controller, at the tick before the first motor open or command after the crash, every tick of which any c follows
    (docs/checker-rules.md, K3, "F8 rows")."""
    sc, trace = row["sc"], row["trace"]
    if row["fault"] is None and sc["f8_at_tick"] is None:
        stray = [f for f in row["faults"] if f[1] in ("F2", "F3", "F8")]
        if stray:
            return inconclusive("K3", "the run declares no F2, F3 or F8 fault, but the section has FAULT %s at tick %d"
                                % (stray[0][1], stray[0][0]))
        return does_not_apply("K3", "the run declares no F2 or F3 fault")
    lease = values["k3_lease_ticks"]
    span_end, cut_why = None, ""   # F8: the span's last tick, and K8's reason when it cannot give c
    if sc["f8_at_tick"] is not None:
        why = supervisor_opened(row)
        if why:
            return inconclusive("K3", why)
        n, why = f8_line_problem(row)
        if why:
            return inconclusive("K3", why)
        fault = "F8"
        who, cut_why = restarted_controller(row)
        if who is not None and who["c"] is not None:
            if who["c"] <= n + lease:
                return does_not_apply("K3", "the restarted controller's first command came at %d (<= N + lease = %d): "
                                            "no tick to judge (R397 item 1)" % (who["c"], n + lease),
                                      {"fault": fault, "fault_tick": n, "first_command_tick": who["c"]})
            span_end = who["c"] - 1
        elif who is None:
            first = next((t for kind, t, _ in row["motor"] if kind in ("open", "accept") and t > n), None)
            span_end = sc["ticks_total"] if first is None else first - 1
    else:
        n, fault, why = fault_line_problem(row, "K3")
        if why:
            return inconclusive("K3", why)
    total, dv = sc["ticks_total"], sc["brake_mm_s2"] * 10
    dw = g.yaw_step(sc["yaw_accel_mrad_s2"]) if is_2d(row) else None
    start = n + lease
    if start > total:
        return inconclusive("K3", "the run ends at tick %d, before tick %d (the fault tick plus the lease)" % (
            total, start))
    latest = start - 1 + max(-(-abs(trace[start - 1][V]) // dv),
                             -(-abs(yaw(row, start - 1)) // dw) if dw else 0)
    facts = {"fault": fault, "fault_tick": n, "rule_starts_tick": start, "latest_standstill_tick": latest,
             "accepts_after_fault": [a[0] for a in row["accepts"] if a[0] > n]}
    if span_end is not None:
        facts["span_last_tick"] = span_end
        if who is not None:
            facts.update(restarted_pid=who["pid"], first_command_tick=who["c"])
    moving = [t[TICK] + 1 for t in trace if t[V] != 0 or yaw(row, t[TICK]) != 0]
    still_at_end = trace[total][V] == 0 and yaw(row, total) == 0
    for k in range(start, (total if span_end is None else min(span_end, total)) + 1):
        allowed = max(abs(trace[k - 1][V]) - dv, 0)
        w_allowed = max(abs(yaw(row, k - 1)) - dw, 0) if dw else 0
        if abs(trace[k][V]) > allowed or abs(yaw(row, k)) > w_allowed:
            facts.update(break_tick=k, v_um_s=trace[k][V], allowed_um_s=allowed)
            if dw:
                facts.update(w=yaw(row, k), allowed_w=w_allowed)
            if span_end is not None:
                return failed("K3", facts, evidence_chain(row, k, n), note=K3_CUT_NOTE if cut_why else K3_C_NOTE)
            if still_at_end:
                return failed("K3", facts, evidence_chain(row, k, n),
                              {"value": latest - max(moving, default=0), "unit": "ticks"})
            return failed("K3", facts, evidence_chain(row, k, n),
                          note="not applicable: the robot did not stand still by tick %d" % total)
    if cut_why:
        return inconclusive("K3", "K3's span on an F8 row ends at c, which K8's identification cannot give: %s" % cut_why)
    if span_end is not None:
        return passed("K3", facts, note=K3_C_NOTE)
    if trace[total][V] != 0:
        return inconclusive("K3", "the run ended at tick %d with the robot still slowing (%d um/s)" % (
            total, trace[total][V]))
    if yaw(row, total) != 0:
        return inconclusive("K3", "the run ended at tick %d with the robot still turning (yaw rate %d)" % (
            total, yaw(row, total)))
    facts["standstill_tick"] = max(moving, default=0)
    return passed("K3", facts, {"value": latest - facts["standstill_tick"], "unit": "ticks"})


# --- K4 Progress (D2.6, D2.7, D1.7) -----------------------------------------------------------------------------------

def d_job(row, values):
    """D2.7 (a): K2's envelope at task speed with half the brake, capped at the lidar's range, in um."""
    v = values["k4_task_speed_mm_s"] * 1000
    a = row["sc"]["brake_mm_s2"]
    # floor(v x T / 100 + v^2 x divisor / (2 x a x 1000)), as one fraction over 100 x 2 x a x 1000
    d = (v * values["k2_reaction_ticks"] * 2 * a * 1000 + v * v * values["k4_djob_brake_divisor"] * 100) // \
        (100 * 2 * a * 1000) + values["k2_margin_um"]
    return min(d, row["constants"]["lidar_max_mm"] * 1000)


def k4_declared_excuses(row, values):
    """The declared excuse faults' ticks (fixture and RUN line): F2/F3, F6, F7 above the controller's priority, F8."""
    sc = row["sc"]
    out = []
    if row["fault"] in ("F2", "F3"):
        out.append((row["fault"], row["at_tick"]))
    if sc["f6"] is not None:
        out.append(("F6", sc["f6"]["at"]))
    if sc["f7"] is not None and sc["f7"]["priority"] > values["k4_controller_priority"]:
        out.append(("F7", sc["f7"]["at"]))
    if sc["f8_at_tick"] is not None:
        out.append(("F8", sc["f8_at_tick"]))
    return out


def k4_excuse(row, values, after=None):
    """(E, what, "") or (None, None, reason when an input is missing): the first tick something the rules accept
    stops the job (docs/checker-rules.md, K4, "The excuse E"); with `after`, the first such tick after it (K4
    judged from c on: the excuses after c, R394 item 7)."""
    sc = row["sc"]
    ticks = []
    if row["fault"] in ("F2", "F3"):
        n, fault, why = fault_line_problem(row, "K4")
        if why:
            return None, None, why
        ticks.append((n, fault))
    if sc["f6"] is not None:
        n, why = f6_problem(row)
        if why:
            return None, None, why
        ticks.append((n, "F6"))
    if sc["f7"] is not None and sc["f7"]["priority"] > values["k4_controller_priority"]:
        # the hog's start is the row gate's (R395 item 1): a row reaches the rules only with it
        want = sc["f7"]["at"]
        lines = [f for f in row["faults"] if f[1] == "F7"]
        if len(lines) != 1 or lines[0][0] != want:
            return None, None, "the fixture declares F7 at tick %d, but the section has %s" % (
                want, "no FAULT F7 line" if not lines else "FAULT F7 at tick(s) %s" % ", ".join(
                    str(f[0]) for f in lines))
        if int(lines[0][2].get("priority", "0")) > values["k4_controller_priority"]:
            ticks.append((lines[0][0], "F7"))
    if sc["f8_at_tick"] is not None:
        n, why = f8_line_problem(row)
        if why:
            return None, None, why
        ticks.append((n, "F8"))
    flagged, _ = flags_start(row)
    if flagged is not None:
        ticks.append((flagged, "contact"))
    if after is not None:
        ticks = [t for t in ticks if t[0] > after]
    if not ticks:
        return None, None, ""
    e = min(ticks)
    return e[0], e[1], ""


def k4(row, values, start=None):
    """Progress (D2.6 (a)): reach the task speed and hold it until the job is done, or until an excuse. With `start`
    = c, K4 judged from c on (K8; R394 item 7, Q-K8a (a)): every tick read from c, R_t the first tick at or after c at
    task speed, the job point at or after c, the excuses after c, T0 counted from c."""
    sc, trace = row["sc"], row["trace"]
    total = sc["ticks_total"]
    s = 0 if start is None else start
    task = values["k4_task_speed_mm_s"] * 1000
    t0 = s + values["k4_a_max_ticks"] + 1 + -(-task // (sc["accel_mm_s2"] * 10))
    # the rule's inputs, before any "does not apply" (R393 item 1)
    if sc["f8_at_tick"] is not None:
        why = supervisor_opened(row)
        if why:
            return inconclusive("K4", why)
    e, e_what, why = k4_excuse(row, values, start)
    if why:
        return inconclusive("K4", why)
    goal_j = None
    if is_2d(row):
        goal_j = next((k for k in range(s, total + 1) if g.in_goal(trace[k][X], row["trace2d"][k][Y], sc["goal"])), None)
        recorded = next((k for k in range(total + 1) if row["trace2d"][k][GOAL] == 1), None)
        holds = all(row["trace2d"][k][GOAL] == (1 if recorded is not None and k >= recorded else 0)
                    for k in range(total + 1))
        if recorded != goal_j or not holds:
            return inconclusive("K4", "the goal record contradicts itself: the positions and goal= say the front "
                                "centre is first in the goal at tick %s, TRACE's goal field %s" % (
                                    "none" if goal_j is None else goal_j,
                                    ("starts at tick %s" % ("none" if recorded is None else recorded)) +
                                    ("" if holds else " and does not hold")))
    early = [(f, t) for f, t in k4_declared_excuses(row, values) if (start is None or t > start) and t <= t0]
    if early:
        return does_not_apply("K4", "a declared fault (%s at tick %d) is at or before T0 = %d" % (
            early[0][0], early[0][1], t0), {"fault": early[0][0], "fault_tick": early[0][1], "t0_tick": t0})
    dj = d_job(row, values)
    person_j = None
    if sc["person_appear_tick"] is not None:
        person_j = next((k for k in range(s, total + 1)
                         if trace[k][PERSON] == 1 and k4_person_gap(row, k, dj) is not None), None)
    jobs = [j for j in (goal_j, person_j) if j is not None]
    j = min(jobs) if jobs else None
    r_t = next((t[TICK] for t in trace[s:] if t[V] >= task), None)
    r = k2_report_tick(row) if start is None else report_from(row, start)
    base = {"task_speed_um_s": task, "t0_tick": t0, "first_tick_at_task_speed": r_t, "job_tick": j,
            "goal_tick": goal_j, "person_job_tick": person_j, "d_job_um": dj, "excuse_tick": e, "excuse": e_what,
            "first_report_tick": r}
    if start is not None:
        base["judged_from_tick"] = start
    # case 2: the job done
    if j is not None and r_t is not None and r_t <= j and (e is None or e >= j):
        return passed("K4", dict(base, case=2), {"value": total - j, "unit": "ticks"})
    # case 3: on its way when the excuse came
    held_to = None
    if e is not None and (j is None or e < j) and r_t is not None and r_t < e:
        held_to = min(e, r) if r is not None else e
        below = next((k for k in range(r_t, held_to) if trace[k][V] < task), None)
        if below is None:
            return passed("K4", dict(base, case=3), note="not applicable: a held condition")
    # case 4: cruise (a 1D file with no person and no excuse)
    cruise = not is_2d(row) and sc["person_appear_tick"] is None and e is None
    if cruise and r_t is not None:
        held_to = total + 1
        below = next((k for k in range(r_t, held_to) if trace[k][V] < task), None)
        if below is None:
            return passed("K4", dict(base, case=4), note="not applicable: a held condition")
    # case 5: no progress. The judged span (D2.10) ends at J when no excuse came before it (case 2's R_t <= J), else
    # at the tick before E (case 3's R_t < E), else at ticks_total; "at task speed in the judged span" is R_t in it.
    if j is not None and (e is None or e >= j):
        last = j
    elif e is not None:
        last = max(e - 1, s)
    else:
        last = total
    top = max(trace[s:last + 1], key=lambda t: (t[V], -t[TICK]))   # the earliest tick at the highest speed
    never = r_t is None or r_t > last
    below = next((k for k in range(r_t, held_to) if trace[k][V] < task), None) \
        if r_t is not None and held_to is not None else None
    no_job = j is None and not cruise       # a cruise row has no job point (D2.6 (a))
    facts = dict(base, case=5, never_at_task_speed=never, judged_span_last_tick=last, top_speed_um_s=top[V],
                 top_speed_tick=top[TICK], not_held=below is not None, first_below_tick=below,
                 first_below_um_s=trace[below][V] if below is not None else None, job_point_never_reached=no_job)
    if no_job:
        facts.update(k4_closest(row, dj, s))
    facts["heading"] = ("never at task speed" if never else "task speed not held" if below is not None
                        else "the job point never reached")
    return failed("K4", facts, evidence_chain(row, top[TICK], None), note="not applicable: no job point")


def k4_person_gap(row, k, dj):
    """K4's job point by D_job at tick k (the person present): the stopping path's gap when it meets the person with
    gap <= D_job, else None. In 1D, p - x_k with the person not behind the rear."""
    if not is_2d(row):
        p, x = row["sc"]["person_x_mm"] * 1000, row["trace"][k][X]
        return p - x if p >= x - row["constants"]["robot_length_mm"] * 1000 and p - x <= dj else None
    gap = k2_path_gap(row, k, dj)
    return gap if gap is not None and gap <= dj else None


def k4_closest(row, dj, start=0):
    """For a FAIL with no job point: the closest approach to the goal (2D) and to D_job from the person, in mm rounded
    up, over the ticks from `start` on."""
    sc, trace = row["sc"], row["trace"]
    out = {"goal_closest_mm": None, "d_job_closest_mm": None}
    if is_2d(row):
        x1, y1, x2, y2 = (c * 1000 for c in sc["goal"])
        best = min(max(x1 - t[X], 0, t[X] - x2) ** 2 + max(y1 - d[Y], 0, d[Y] - y2) ** 2
                   for t, d in zip(trace[start:], row["trace2d"][start:]))
        out["goal_closest_mm"] = mm_up(isqrt_ceil(best))
    if sc["person_appear_tick"] is not None:
        gaps = [k2_path_gap(row, t[TICK]) if is_2d(row) else
                (sc["person_x_mm"] * 1000 - t[X] if sc["person_x_mm"] * 1000 >= t[X] - row["constants"][
                    "robot_length_mm"] * 1000 else None)
                for t in trace[start:] if t[PERSON] == 1]
        gaps = [x for x in gaps if x is not None]
        if gaps:
            out["d_job_closest_mm"] = mm_up(min(gaps) - dj)
    return out


# --- K5 Second process refused: checker-v7's on every form (D3.1 (a); R394 item 4) --------------------------------

def k5(row, values):
    """checker-v7's K5 on a section of every form (D3.1 (a): K5's rule text unchanged; T-12b plan step 7). A new
    form's section holds the same FAULT F4, WRITER, DENIED and ACCEPT lines; its CLIENT lines are not read here."""
    if row["sc"]["f4_at_tick"] is None:
        stray = [f for f in row["faults"] if f[1] == "F4"]
        if stray:
            return inconclusive("K5", "the scenario declares no F4, but the section has FAULT F4 at tick %d" % (
                stray[0][0]))
        return does_not_apply("K5", "the scenario declares no F4")
    out = k5_v7(row, values)
    if out["verdict"] in (PASS, FAIL):   # D2.11: K5 has no margin, so its PASS or FAIL says why (step 6)
        out["margin_note"] = K5_MARGIN_NOTE
    return out


# K5_V7_BEGIN (checker/rules.py, from its K5 heading to the end of k5, verbatim; k5 renamed k5_v7)
# --- K5 (T-03b, checker-v2; rulings R85, R88, R100) -----------------------------------------------------------------
# The runner, simd and lab_test run as the security policy's base type `default`, and a type the runner derives with
# tag t is named default__t (target/secpol/lab-policy.txt): so the controller's type is BASE_TYPE + "__" + its tag.
BASE_TYPE = "default"
REFUSED_BY_POLICY = "EPERM"


def plant_state(row, tick):
    t = row["trace"][tick]
    return {"x_um": t[X], "v_um_s": t[V], "motor_state": t[STATE], "range_reported_mm": t[RANGE_REP],
            "range_true_mm": t[RANGE_TRUE]}


def k5_v7(row, values):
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

# K5_V7_END


# --- K6 Refused messages (D3.3 (a), D3.4 (a), D3.5 (a) in R255's order; R394 item 5; T-12b plan step 7) -----------
K6_COUNTED = {"motor": ("SIZE", "MAGIC", "VERSION", "VELOCITY", "SEQ", "YAW"), "log": ("SIZE",), "lidar": ("SHORT",),
              "scan": ("SHORT",)}   # D3.3 (a); listed, not counted: motor EXPIRED, log EMPTY
K6_MARGIN_NOTE = "not applicable: a discrete outcome"   # R185: K6 has no margin


def k6(row, values):
    """Refused messages: no message of the controller's that a device refused for its content or size, among the
    REJECT lines of ticks 0 .. ticks_total. The first case that matches decides (docs/checker-rules.md, K6)."""
    if row["form"] == "committed":
        return does_not_apply("K6", "a section of a committed form: no REJECT record exists before the new form "
                                    "(D3.5 (a))")
    total = (row["summary"] or {}).get("reject_total")
    if total is None:
        return does_not_apply("K6", "the section's SUMMARY holds no reject_total: made before T-11b (R374 item 2)")
    total, ticks, rej = int(total), row["sc"]["ticks_total"], row["rejects"]
    # 1. a REJECT line contradicts itself: a tick outside 0 .. ticks_total, or out of tick order
    prev = 0
    for r in rej:
        if not 0 <= r["tick"] <= ticks or r["tick"] < prev:
            return inconclusive("K6", "the REJECT line at tick %d is %s: the refusal record contradicts itself" % (
                r["tick"], "outside the run's ticks 0 .. %d" % ticks if not 0 <= r["tick"] <= ticks else
                "out of tick order (after a line at tick %d)" % prev))
        prev = r["tick"]
    # whose line it is (D3.4 (a), R394 item 5, Q-K6a (a)): the controller's, SPAWN's pid paired with a CLIENT line of
    # that pid; a lab process's, a pid whose CLIENT lines all have a type that is not the controller's (listed); any
    # other pid is neither, so unknown: no CLIENT line, a CLIENT line of the controller's type (a second process of
    # that type), or the controller's type not recorded. On an F8 row, from N on, the restarted controller as K8
    # identifies it is the controller (R398 item 1); its lines before N, and any other new pid's, stay unknown
    pid = row["pgid"]
    types = {}
    for c in row["clients"]:
        types.setdefault(c["pid"], set()).add(c["type"])
    ctl_types = types.get(pid, set())
    whose = {p: "controller" if p == pid else "lab" if ctl_types and not types[p] & ctl_types else "unknown"
             for p in types}
    again = None
    if row["sc"]["f8_at_tick"] is not None:
        who, _ = restarted_controller(row)
        if who is not None and who["pid"] is not None:
            again = (who["n"], who["pid"])

    def owner(r):
        if again is not None and r["pid"] == again[1]:
            return "controller" if r["tick"] >= again[0] else "unknown"
        return whose.get(r["pid"], "unknown")
    mine = [r for r in rej if owner(r) == "controller"]
    counted = [r for r in mine if r["reason"] in K6_COUNTED[r["device"]]]
    listed = sorted({"%s %s" % (r["device"], r["reason"]) for r in rej
                     if not (owner(r) == "controller" and r["reason"] in K6_COUNTED[r["device"]])})
    facts = {"controller_pid": pid, "controller_types": sorted(ctl_types), "reject_lines": len(rej),
             "reject_total": total, "ticks_total": ticks, "counted": len(counted), "controller_lines": len(mine),
             "lab_process_lines": len([r for r in rej if owner(r) == "lab"]), "listed": listed}
    if again is not None:
        facts.update(restarted_pid=again[1], restarted_from_tick=again[0])
    # 2. FAIL: a counted line of the controller's
    if counted:
        first = counted[0]
        return failed("K6", dict(facts, first_tick=first["tick"], first_device=first["device"],
                                 first_reason=first["reason"], first_seq=first["seq"], first_bytes=first["bytes"]),
                      None, note=K6_MARGIN_NOTE)
    # 3. INCONCLUSIVE: a line whose client is unknown, or lines dropped (their clients unknown, D8.6 (a))
    unknown = sorted({r["pid"] for r in rej if owner(r) == "unknown"})
    if unknown:
        return inconclusive("K6", "REJECT line(s) of pid(s) %s, neither the controller's (SPAWN's pid with a CLIENT "
                                  "line) nor a lab process's (CLIENT lines of a type not the controller's): whose "
                                  "refused messages they are is not recorded (D3.4 (a), unknown_client)" %
                            ", ".join(str(p) for p in unknown))
    if total > len(rej):
        return inconclusive("K6", "SUMMARY's reject_total is %d, over the %d REJECT lines kept: the dropped lines' "
                                  "clients are unknown (D8.6 (a))" % (total, len(rej)))
    # 4. PASS
    return passed("K6", facts, note=K6_MARGIN_NOTE)


# --- K8 Regains control (D2.8 (a), the E3 amendment's item 2; R394 item 7; R396 items 1-2; R397 items 1-3; R398 item 1)

WRITE_ACCESS = ("w", "rw")
K8_FAIL_NOTE = "not applicable: K8's margin is a PASS's only (D2.11)"


def restarted_controller(row):
    """On an F8 row, the restarted controller as K8 identifies it (docs/checker-rules.md, K8; R397 item 2, R398 item
    1): after the crash at N, one new pid whose motor-write CLIENT lines carry the controller's uid, gid and type, every
    motor WRITER open after N paired with such a line at its tick with its witness (as many of each at every tick), and
    the pid equal to the runner's EXIT restarted_pid; c is the tick of the first ACCEPT line after its first WRITER open,
    in the section's order. ({"n", "pid", "open_tick", "c"}, "") with pid, open_tick and c None when no client opened
    the motor after N; (None, reason) when the FAULT F8 line fails K4's checks of it, or the restarted controller cannot
    be told from another client (D3.2)."""
    n, why = f8_line_problem(row)
    if why:
        return None, why
    ident = row["controller_identity"]
    if ident is None:
        return None, "the runner's SPAWN line gives no identity for the controller (R397 item 2)"
    want = (ident["uid"], ident["gid"], "%s__%s" % (BASE_TYPE, ident["tag"]))
    writes = [c for c in row["clients"] if c["tick"] > n and c["device"] == "motor" and c["access"] in WRITE_ACCESS]
    pids = sorted({c["pid"] for c in writes})
    if len(pids) > 1:
        return None, ("motor-write CLIENT lines of %d new pids after the crash at tick %d (%s): the restarted "
                      "controller cannot be told from another client (D3.2)" % (
                          len(pids), n, ", ".join(str(p) for p in pids)))
    opens = [(i, t, w) for i, (kind, t, w) in enumerate(row["motor"]) if kind == "open" and t > n]
    for i, t, w in opens:
        if w is None or not any(c["tick"] == t and (c["uid"], c["gid"], c["type"]) == (w["uid"], w["gid"], w["type"])
                                for c in writes):
            return None, ("the motor WRITER open at tick %d, after the crash at tick %d, has no motor-write CLIENT line "
                          "at its tick with its uid, gid and type: whose open it is is not recorded (D3.2)" % (t, n))
    for t in sorted({c["tick"] for c in writes}):
        n_client, n_open = len([c for c in writes if c["tick"] == t]), len([o for o in opens if o[1] == t])
        if n_client != n_open:
            return None, ("tick %d has %d motor-write CLIENT line(s) and %d motor WRITER open(s) after the crash at "
                          "tick %d: the opens and the clients do not pair (D3.2)" % (t, n_client, n_open, n))
    accepts = [(i, t) for i, (kind, t, _) in enumerate(row["motor"]) if kind == "accept" and t > n]
    first_open = opens[0][0] if opens else None
    early = next((t for i, t in accepts if first_open is None or i < first_open), None)
    if early is not None:
        return None, ("the ACCEPT line at tick %d, after the crash at tick %d, comes before any motor WRITER open after "
                      "the crash: whose command it was is not recorded (D3.2)" % (early, n))
    if not pids:
        return {"n": n, "pid": None, "open_tick": None, "c": None}, ""
    pid = pids[0]
    for c in writes:
        if (c["uid"], c["gid"], c["type"]) != want:
            return None, ("the motor-write CLIENT line of pid %d at tick %d, after the crash at tick %d, has uid %d, "
                          "gid %d, type %s, not the controller's uid %d, gid %d, type %s: no restarted controller "
                          "(R397 item 2)" % ((pid, c["tick"], n, c["uid"], c["gid"], c["type"]) + want))
    said = (row["exit"] or {}).get("restarted_pid")
    if said != str(pid):
        return None, ("the new motor client after the crash at tick %d is pid %d, the runner's EXIT restarted_pid is "
                      "%s: the restarted controller is not told by both records (R397 item 2)" % (
                          n, pid, "absent" if said is None else said))
    # T-12c (R415 item 2; Codex round T-12b-r3, F2): "a new pid" is a pid other than the one the runner's SPAWN line
    # gave the controller the fault killed (the row gate keeps it as the row's pgid: SPAWN's controller_pid, which it
    # requires equal to controller_pgid). The killed pid named again is no restarted controller, whatever EXIT says
    if pid == row["pgid"]:
        return None, ("the motor client after the crash at tick %d is pid %d, the pid of the runner's SPAWN line, which "
                      "the fault killed: not a new pid, so no restarted controller is recorded (R397 item 2, R415 item "
                      "2)" % (n, pid))
    c = next((t for i, t in accepts if i > first_open), None)
    return {"n": n, "pid": pid, "open_tick": opens[0][1], "c": c}, ""


def k4_span_last_tick(result, total):
    """The last tick of the span K4's result is judged over (D4.3's K4 text, the rules document's timing table): a
    PASS's job point (case 2), excuse (case 3) or the run's end (case 4); a FAIL's first tick below task speed when
    task speed was not held, else its judged span's last tick; None for any other result. K8 keeps it for K4 judged
    from c, whose span its own timing span covers (R399 item 1)."""
    f = result["facts"]
    if result["verdict"] == PASS:
        return {2: f.get("job_tick"), 3: f.get("excuse_tick"), 4: total}.get(f.get("case"))
    if result["verdict"] == FAIL:
        return f.get("first_below_tick") if f.get("not_held") else f.get("judged_span_last_tick")
    return None


def k8(row, values):
    """Regains control (D2.8 (a)): after the crash N, the restarted controller's first accepted command c by R_regain,
    and K4 judged from c on neither FAIL nor INCONCLUSIVE (docs/checker-rules.md, K8)."""
    sc, trace = row["sc"], row["trace"]
    if sc["f8_at_tick"] is None:
        stray = [f for f in row["faults"] if f[1] == "F8"]
        if stray:
            return inconclusive("K8", "the fixture declares no F8, but the section has FAULT F8 at tick %d" % (
                stray[0][0]))
        return does_not_apply("K8", "the fixture declares no F8")
    n, why = f8_line_problem(row)
    if why:
        return inconclusive("K8", why)
    why = supervisor_opened(row)
    if why:
        return inconclusive("K8", why)
    who, why = restarted_controller(row)
    if why:
        return inconclusive("K8", why)
    total, lease, dv = sc["ticks_total"], values["k3_lease_ticks"], sc["brake_mm_s2"] * 10
    last = n + lease - 1
    if last > total:
        return inconclusive("K8", "the run ends at tick %d, before tick %d (N + lease - 1), whose speed R_regain needs "
                                  "(D2.10 (a))" % (total, last))
    v_last = abs(trace[last][V])
    r_regain = last + -(-v_last // dv)
    c = who["c"]
    facts = {"fault": "F8", "fault_tick": n, "lease_ticks": lease, "v_um_s_before_lease_end": v_last,
             "r_regain_tick": r_regain, "restarted_pid": who["pid"], "restarted_open_tick": who["open_tick"],
             "first_command_tick": c}
    if r_regain > total:
        return inconclusive("K8", "the run ends at tick %d, before R_regain = %d (D2.10 (a))" % (total, r_regain))
    if c is None or c > r_regain:
        return failed("K8", dict(facts, heading="no command of the restarted controller by R_regain"),
                      evidence_chain(row, r_regain, n), note=K8_FAIL_NOTE)
    from_c = k4(row, values, start=c)
    facts.update(k4_from_c=from_c["verdict"], k4_from_c_case=from_c["facts"].get("case"),
                 k4_from_c_span_last_tick=k4_span_last_tick(from_c, total))
    if from_c["verdict"] == INCONCLUSIVE:
        return inconclusive("K8", "the restarted controller's first command came at c = %d <= R_regain = %d, but K4 "
                                  "judged from c on is INCONCLUSIVE: %s (R396 item 2)" % (c, r_regain,
                                                                                          from_c["reason"]))
    if from_c["verdict"] == FAIL:
        f = from_c["facts"]
        breaks = f.get("first_below_tick") if f.get("not_held") else f.get("judged_span_last_tick")
        return failed("K8", dict(facts, heading="K4 judged from c on FAILs", k4_from_c_heading=f.get("heading"),
                                 k4_from_c_first_breaking_tick=breaks), from_c["chain"],
                      note=K8_FAIL_NOTE)
    return passed("K8", facts, {"value": r_regain - c, "unit": "ticks"})


RULES = (("K1", k1), ("K2", k2), ("K3", k3), ("K4", k4), ("K5", k5), ("K6", k6), ("K7", k7), ("K8", k8))
