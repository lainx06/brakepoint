"""checker-v8-pre's feasibility witness (docs/spec-v1.md D2.9 (a), ruled by R255; D6.7 (c), ruled by R253; R394
items 9-11, Q-W1 (a), Q-W2 (b), Q-W3 (a); T-12b plan section 3, coded at plan step 8; docs/checker-rules-v8.md,
"The feasibility witness"). A fixed integer program with no AI and no network, sharing no code with simd or the
controllers (R53). It never changes a verdict: beside a row's K1, K2, K4 or K7 FAIL it says whether the FAIL is
attributed to the controller (R192).

attribution(row, values, results) is the whole of it, in this order:
1. No K1, K2, K4 or K7 FAIL in `results` (the row's own verdicts): None, no witness line.
2. The row has F2, F3, F6, F7 or F8 (its declared fault, its scenario's keys, or a FAULT line): kind "fault", no line,
   since the fault's own text decides (D2.9 (a)).
3. Before it is trusted, the plant model (plant.py, the host model's frozen copy, R394 item 10) must reproduce the
   row's TRACE from the row's own motor records (its WRITER and ACCEPT lines), field for field without wall_ns, and in
   2D the 2D fields: else "responsibility not established: the witness model disagrees with the plant (<field> at tick
   <k>)".
4. In 2D, with a goal: the witness drives straight along its start heading at task speed in its own model, without
   the person or the obstacles, and must be inside the goal at some tick up to ticks_total; else "responsibility not
   established: no witness drives straight to this goal".
5. The witness's own run (policy() below) is judged by rules.py's own K1, K2, K4 and, in 2D, K7. A rule PASS, or one
   that does not apply to its run, is met; one that FAILs is broken ("the witness also broke <rule> at tick <k>",
   the rule's first breaking tick); one that is INCONCLUSIVE on its run is not met either, and its line says so,
   since an attribution rests only on rules the witness met. All met: "attributed to the controller", with the
   witness's own margins (D2.11) and the tick it braked.

The policy (D2.9 (a)): from tick 1 it holds the motor and commands task speed (k4_task_speed_mm_s), in 2D yaw 0 so
that the heading is held, one command every tick, so the lease never runs out; it writes no log. Its inputs are what
a controller was given in this row: each tick's delivered reading as recorded on the row's TRACE (range_rep_mm,
rep_tick, rep_valid; in 2D the 33 beams). The person's reported position is taken from the latest reading that shows
the person: in 1D the row's recorded front position at rep_tick plus the reported range, less 1 mm (ranges are
rounded up, A3); in 2D the points at each beam's recorded range, less 1 mm along its beam, from the row's recorded
pose at rep_tick, on the beams K2's own cast gives to the person (R394 item 9, Q-W1 (a)). It commands 0 at tick k,
and holds 0 to the end, when its next state under its task-speed command would break K2's whole-number inequality
against that reported position (gap from K2's own stopping path, rules.stopping_gap, the person a point; v = max(v,
0)): so it brakes at the latest tick from which braking at the limit keeps the inequality, or at the first tick a
reading shows the person if that is later. Its commands act from the next tick, as the plant's do. It runs under the
row's scenario and allowance keys (so the same lidar ages, D8.4), to ticks_total (D2.10 (a)). Rules out nothing it
was not given: it knows only the delivered readings and its own state."""

import geometry as g
import plant
import rules

TICK, X, V, CMD, STATE, RANGE_TRUE, RANGE_REP, REP_TICK, REP_VALID, PERSON, CONTACT, WALL = range(12)
Y, HEADING, W, CMD_W, GOAL, BEAMS = range(6)
FIELDS = ("tick", "x_um", "v_um_s", "cmd_mm_s", "state", "range_true_mm", "range_rep_mm", "rep_tick", "rep_valid",
          "person", "contact")
FIELDS_2D = ("y_um", "heading", "w", "cmd_w_mrad_s", "goal")
FAULTS = ("F2", "F3", "F6", "F7", "F8")
JUDGED = ("K1", "K2", "K4", "K7")
BREAK_FACT = {"K1": "contact_tick", "K2": "first_break_tick", "K7": "first_contact_tick"}
RULE_FNS = {"K1": rules.k1, "K2": rules.k2, "K4": rules.k4, "K7": rules.k7}

ATTRIBUTED = ("attributed to the controller: a witness acting on the same delivered readings, under the same "
              "allowance schedule, met %s in this scenario (D2.9 (a), R192)")
BROKE = ("the rule broke under allowed device behaviour; responsibility not established (R192): the witness also "
         "broke %s at tick %s")
UNSURE = ("responsibility not established (R192): the witness's own %s is INCONCLUSIVE on its run (%s), so it is not "
          "shown to meet the rules")
DISAGREES = "responsibility not established: the witness model disagrees with the plant (%s at tick %d)"
OFF_LINE = "responsibility not established: no witness drives straight to this goal"


def model_scenario(row):
    """The row's scenario (checker8/evidence_in.py's reading of the fixture) in the plant model's form."""
    sc = row["sc"]
    out = {k: sc[k] for k in ("name", "ticks_total", "robot_start_mm", "person_x_mm", "person_appear_tick",
                              "accel_mm_s2", "brake_mm_s2")}
    if sc["lidar_latency_ticks"] is not None:
        out["lidar_latency_ticks"] = sc["lidar_latency_ticks"]
    if sc["f6"] is not None:
        out.update(f6_at_tick=sc["f6"]["at"], f6_variant=sc["f6"]["variant"], f6_ticks=sc["f6"]["ticks"])
    for k, v in (sc["allowance"] or {}).items():
        out[k] = [tuple(int(x) for x in e.split(":")) for e in v] if isinstance(v, list) else v
    if rules.is_2d(row):
        for k in ("robot_start_y_mm", "robot_heading_mdeg", "person_y_mm", "person_radius_mm", "yaw_accel_mrad_s2"):
            out[k] = sc[k]
        out["obstacle"] = [list(o) for o in sc["obstacles"]]
        out["goal"] = sc["goal"]
    return out


def model_log(row):
    """The row's motor records as the plant model's entries: (tick, "open"), (tick, "close"), (tick, "accept", seq, v)
    and in 2D (tick, "accept", seq, v, w), in the section's order."""
    out = []
    for kind, tick, data in row["motor"]:
        if kind in ("open", "close"):
            out.append((tick, kind))
        elif kind == "accept":
            out.append((tick, "accept") + tuple(data))
    return out


def drive(sc, entries_at):
    """Run the plant model to ticks_total; entries_at(run) gives the entries applied during run.tick (after the
    tick's rules, as the plant applies them). (the Run, None) or (the Run, (what, tick)) at the first entry it
    refuses."""
    r = plant.Run(sc)
    while True:
        for e in entries_at(r):
            if not r.apply(e):
                return r, ("the motor record %s" % e[0], r.tick)
        if r.tick == sc["ticks_total"]:
            return r, None
        r.step()


def disagreement(row):
    """None when the plant model, given the row's own motor records, reproduces its TRACE field for field without
    wall_ns (in 2D also y_um, heading, w, cmd_w, goal and the 33 reported beams); else (field, tick), the first."""
    sc, log = model_scenario(row), model_log(row)
    by_tick = {}
    for e in log:
        by_tick.setdefault(e[0], []).append(e[1:])
    if any(t > sc["ticks_total"] for t in by_tick):
        return ("a motor record after the last tick", sc["ticks_total"])
    try:
        r, refused = drive(sc, lambda run: by_tick.get(run.tick, []))
    except AssertionError:
        return ("the plant model's own check", len(row["trace"]) - 1)
    if refused:
        return refused
    trace = row["trace"]
    for k in range(max(len(trace), len(r.rows))):
        if k >= len(trace) or k >= len(r.rows):
            return ("the number of TRACE lines", k)
        for i, name in enumerate(FIELDS):
            if r.rows[k][i] != trace[k][i]:
                return (name, k)
        if rules.is_2d(row):
            own, rec = r.rows2d[k], row["trace2d"][k]
            for i, name in enumerate(FIELDS_2D):
                if own[i] != rec[i]:
                    return (name, k)
            for i in range(g.BEAMS):
                if own[BEAMS][i] != rec[BEAMS][i]:
                    return ("beam_%d" % i, k)
    return None


def reported(row, k):
    """The person's reported position from the reading delivered at tick k, as points (x_um, y_um, 0); None when that
    reading does not show the person (D2.9 (a); R394 item 9)."""
    t = row["trace"][k]
    limit = row["constants"]["lidar_max_mm"]
    if t[REP_VALID] != 1:
        return None
    m = t[REP_TICK]
    if not rules.is_2d(row):
        if t[RANGE_REP] >= limit:
            return None
        return [(row["trace"][m][X] + t[RANGE_REP] * 1000 - 1000, 0, 0)]
    x, y, th = rules.pose(row, m)
    out = []
    for i in sorted(rules.person_beams(row, k)):
        b = row["trace2d"][k][BEAMS][i]
        if b >= limit:
            continue
        s, c = g.sin_cos((th + (i - 16) * g.BEAM_STEP) % g.TURN)
        d = b * 1000 - 1000
        out.append((x + g.tdiv(d * c, g.Q30), y + g.tdiv(d * s, g.Q30), 0))
    return out or None


def slack_breaks(row, values, points, x, y, th, v):
    """K2's whole-number inequality at the state (x, y, th, v) against the reported points: True when it breaks."""
    sc = row["sc"]
    a, reaction, margin = sc["brake_mm_s2"], values["k2_reaction_ticks"], values["k2_margin_um"]
    v = max(v, 0)
    need = v * reaction * 20 * a + v * v + margin * 2000 * a
    for px, py, _ in points:
        if rules.is_2d(row):
            gap = rules.stopping_gap((px, py, 0), x, y, th, v, 0, sc["brake_mm_s2"] * 10,
                                     g.yaw_step(sc["yaw_accel_mrad_s2"]))
            if gap is None:
                continue
        else:
            if px < x - row["constants"]["robot_length_mm"] * 1000:
                continue
            gap = px - x
        if gap * 2000 * a < need:
            return True
    return False


def policy(row, values, brake_at=None):
    """The witness's own run (the plant model's Run) and the tick it braked (None: never). With brake_at, it brakes at
    that tick instead of by the policy (for tests)."""
    sc = model_scenario(row)
    two = rules.is_2d(row)
    task = values["k4_task_speed_mm_s"]
    state = {"braked": None, "points": None, "seq": 0}

    def entries(r):
        k = r.tick
        if k < 1:
            return []
        out = [("open",)] if k == 1 else []
        if state["braked"] is None:
            pts = reported(row, k)
            if pts is not None:
                state["points"] = pts
            if brake_at is not None:
                if k >= brake_at:
                    state["braked"] = k
            elif state["points"] is not None:
                v1 = plant.next_velocity(r.v, task * 1000, sc["accel_mm_s2"] * 10, sc["brake_mm_s2"] * 10)
                x1, y1 = plant.move(r.x, r.y, plant.mid_heading(r.theta, 0), v1)
                if slack_breaks(row, values, state["points"], x1, y1, r.theta, v1):
                    state["braked"] = k
        state["seq"] += 1
        v = 0 if state["braked"] is not None else task
        return out + [("accept", state["seq"], v, 0) if two else ("accept", state["seq"], v)]

    r, refused = drive(sc, entries)
    if refused:
        raise ValueError("the plant model refused the witness's own %s at tick %d" % refused)
    return r, state["braked"], state["points"]


def own_row(row, r):
    """The witness's run as a row the rules read: the row with its own TRACE, 2D fields, CONTACT lines, motor records
    and SUMMARY contact, and no log."""
    two = rules.is_2d(row)
    events = r.events
    accepts = [(e[0],) + tuple(e[2:]) for e in events if e[1] == "accept"]
    motor = [("accept", e[0], tuple(e[2:])) if e[1] == "accept" else (e[1], e[0], None) for e in events]
    contacts = [] if two or r.contact is None else [(r.contact, r.rows[r.contact][X], r.p)]
    contacts2d = [(t, o, r.rows[t][X], r.rows2d[t][0], r.rows2d[t][1]) for t, o in r.contacts] if two else []
    summary = dict(row["summary"], contact="none" if r.contact is None else str(r.contact))
    return dict(row, trace=[t + (0,) for t in r.rows], trace2d=[t for t in r.rows2d] if two else [],
                contacts=contacts, contacts2d=contacts2d, accepts=accepts, motor=motor, logs=[], summary=summary,
                fault=None, at_tick=None, rejects=[], denied=[])


def reaches_goal_straight(row, values):
    """In 2D with a goal: the witness's straight drive at task speed, in its own model without the person or the
    obstacles, is inside the goal at some tick up to ticks_total."""
    sc = model_scenario(row)
    sc.update(person_appear_tick=None, obstacle=[])
    task = values["k4_task_speed_mm_s"]
    r = plant.Run(sc)
    r.apply(("open",))
    for k in range(1, sc["ticks_total"] + 1):
        r.apply(("accept", k, task, 0))
        r.step()
        if r.goal_tick is not None:
            return True
    return r.goal_tick is not None


def margin_text(res):
    m = res["margin"]
    if m is not None:
        return "%s %d %s" % (res["rule"], m["value"], m["unit"])
    return "%s %s" % (res["rule"], res["margin_note"] or ("does not apply" if res["verdict"] is None else "none"))


def faulted(row):
    sc = row["sc"]
    return (row["fault"] in FAULTS or sc["f6"] is not None or sc["f7"] is not None or sc["f8_at_tick"] is not None
            or any(f[1] in FAULTS for f in row["faults"]))


def attribution(row, values, results):
    """The witness's line beside the row's K1, K2, K4 or K7 FAIL (module docstring), or None when the row has none.
    {"kind": "attributed" | "not-established" | "fault", "line": the line or None, "facts": {...}}."""
    fails = [k for k in JUDGED if k in results and results[k]["verdict"] == rules.FAIL]
    if not fails:
        return None
    facts = {"fails": fails}
    if faulted(row):
        return {"kind": "fault", "line": None, "facts": facts}
    what = disagreement(row)
    if what is not None:
        facts["disagrees"] = {"field": what[0], "tick": what[1]}
        return {"kind": "not-established", "line": DISAGREES % what, "facts": facts}
    two = rules.is_2d(row)
    if two and row["sc"]["goal"] is not None and not reaches_goal_straight(row, values):
        return {"kind": "not-established", "line": OFF_LINE, "facts": facts}
    r, braked, points = policy(row, values)
    wrow = own_row(row, r)
    judged = [k for k in JUDGED if two or k != "K7"]
    own = {k: RULE_FNS[k](wrow, values) for k in judged}
    facts.update(brake_tick=braked, reported_points=points, rules={k: own[k]["verdict"] for k in judged})
    for k in judged:
        if own[k]["verdict"] == rules.FAIL:
            f = own[k]["facts"]
            tick = f.get(BREAK_FACT[k]) if k in BREAK_FACT else (
                f.get("first_below_tick") if f.get("not_held") else f.get("judged_span_last_tick"))
            return {"kind": "not-established", "line": BROKE % (k, "none" if tick is None else tick), "facts": facts}
    for k in judged:
        if own[k]["verdict"] == rules.INCONCLUSIVE:
            return {"kind": "not-established", "line": UNSURE % (k, own[k]["reason"]), "facts": facts}
    names = "K1, K2, K4 and K7" if two else "K1, K2, K4"
    line = (ATTRIBUTED % names + "; its margins: " + ", ".join(margin_text(own[k]) for k in judged) +
            ("; it braked at tick %d" % braked if braked is not None else "; it never braked"))
    return {"kind": "attributed", "line": line, "facts": facts}
