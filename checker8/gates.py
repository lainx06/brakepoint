"""checker-v8-pre's timing gate (T-12b plan step 5; docs/checker-rules-v8.md, "The timing gate"; docs/spec-v1.md D4.1,
D4.2, D4.3, D4.4, D4.7 and D4.8, each ruled (a) by R255; D2.1's step 4): how late the plant ran against the deadline
simd armed, cycle by cycle, and which rules' verdicts a late cycle withholds.

The measure (D4.1 (a)): measure 2 on the guest's CLOCK_MONOTONIC, for each cycle k in 1 .. ticks_total. In a new form,
the lateness wall_ns - deadline_ns and the overrun done_ns - deadline_ns of its CYCLE line. In a committed form, the
lateness only, against a deadline rebuilt from TRACE's wall_ns by the run commit's rule, d_1 = wall_0 + one tick and
d_(k+1) = d_k + one tick if that is after wall_k, else wall_k + one tick (docs/evidence/S-01/timing-records.md:61-63):
an inference, named as one in the result. Cycle 0 is the arm time and is not judged.

The limit (D4.2 (a)): timing_limit_ns of checker8/thresholds.json, the frozen 5 ms; a cycle whose lateness or overrun
is over it is late.

What a late cycle withholds (D4.3 (a), D4.4 (a)): a PASS or a FAIL of K1, K2, K3, K4, K7 or K8 whose timing span holds a
late cycle becomes INCONCLUSIVE; K5 and K6 are never gated; a rule that does not apply, or is INCONCLUSIVE already,
stays as it is. The spans, from each result's own facts (the rules document's table):
  K1, K2, K7  PASS: 1 .. ticks_total. FAIL: 1 .. the first breaking tick (K1 contact_tick, K2 first_break_tick, K7
              first_contact_tick).
  K3          either verdict: 1 .. N (fault_tick).
  K4          PASS: 1 .. the job point (case 2, job_tick), the excuse (case 3, excuse_tick) or ticks_total (case 4).
              FAIL (R394 item 7, Q-T1 (a)): 1 .. the first tick below task speed when task speed was not held
              (first_below_tick), else the judged span's last tick (judged_span_last_tick).
  K8          either verdict: 1 .. the later of R_regain (r_regain_tick) and the last tick of the span K4 judged from c
              is judged over (k4_from_c_span_last_tick), when K4 was judged from c (R399 item 1, Q-7c-1): K8's PASS
              rests on that K4; without K4 from c (no command by R_regain), 1 .. R_regain.
A gated PASS or FAIL whose span its facts do not give is INCONCLUSIVE as well: no verdict passes the gate unjudged.

A withheld rule's reason is D4.8 (a)'s sentence, naming the first late cycle in the rule's span and its larger
recorded figure (the lateness, or the overrun when that is larger), in ms to the nearest microsecond as D4.7's table
prints them (half up); a figure that would print as the limit or less is printed to the nanosecond instead.

This file imports nothing, opens no file and starts no process (T-12's independence test checks all three); check.py
calls timing_gate() as D2.1's step 4 (plan step 9)."""

PASS, FAIL, INCONCLUSIVE = "PASS", "FAIL", "INCONCLUSIVE"   # checker8/rules.py's verdicts
TICK, WALL = 0, 11          # checker8/rules.py's TRACE fields: the tick, and wall_ns (docs/trace-format.md)
GATED = ("K1", "K2", "K3", "K4", "K7", "K8")                # D4.4 (a): never K5 or K6
MEASURE_CYCLE = "measure 2 from the CYCLE lines"
MEASURE_TRACE = "measure 2 from TRACE's wall_ns, the deadline rebuilt (an inference)"
SENTENCE = "the plant ran late: cycle %d was %s ms after its deadline (limit %s ms), in emulation, under the " \
           "assumptions below."


class Unreadable(Exception):
    """The cycles of a row cannot be read as D4.1 needs them."""


def ms(ns, above=None):
    """ns (>= 0) as ms to the nearest microsecond (half up), three decimals, or a whole number of ms without them;
    to the nanosecond, six decimals, when ns is over `above` but would print as `above` or less."""
    us = (ns + 500) // 1000
    if above is not None and ns > above >= us * 1000:
        return "%d.%06d" % (ns // 1000000, ns % 1000000)
    if us % 1000 == 0:
        return "%d" % (us // 1000)
    return "%d.%03d" % (us // 1000, us % 1000)


def cycles(row):
    """(measure, [(k, lateness_ns, overrun_ns or None)] for k in 1 .. ticks_total); Unreadable when the row's records do
    not give one cycle per tick in order."""
    total, tick = row["sc"]["ticks_total"], row["constants"]["tick_ns"]
    if row["form"] != "committed":
        got = row["cycles"]
        if len(got) != total + 1 or any(c[0] != k for k, c in enumerate(got)):
            raise Unreadable("the CYCLE lines are not one for each of ticks 0 .. %d in order" % total)
        return MEASURE_CYCLE, [(k, wall - deadline, done - deadline) for k, deadline, wall, done, _ in got[1:]]
    trace = row["trace"]
    if len(trace) != total + 1 or any(t[TICK] != k for k, t in enumerate(trace)):
        raise Unreadable("the TRACE lines are not one for each of ticks 0 .. %d in order" % total)
    out, deadline = [], trace[0][WALL] + tick
    for k in range(1, total + 1):
        wall = trace[k][WALL]
        out.append((k, wall - deadline, None))
        deadline = deadline + tick if deadline + tick > wall else wall + tick
    return MEASURE_TRACE, out


def timing(row, values):
    """D4.1, D4.2 and D4.8 (a)'s figures for one row: {"measure", "limit_ns", "judged", "late", "largest_lateness",
    "largest_overrun", "within"}; the largest figures are (ns, cycle), the earliest cycle on a tie, and the overrun's
    None in a committed form ("not recorded"). Unreadable as cycles() raises it."""
    limit = values["timing_limit_ns"]
    measure, judged = cycles(row)
    late = [c for c in judged if c[1] > limit or (c[2] is not None and c[2] > limit)]
    lateness = max(((c[1], -c[0]) for c in judged), default=None)
    overrun = max(((c[2], -c[0]) for c in judged if c[2] is not None), default=None)
    return {"measure": measure, "limit_ns": limit, "judged": len(judged), "late": late,
            "largest_lateness": (lateness[0], -lateness[1]) if lateness else None,
            "largest_overrun": (overrun[0], -overrun[1]) if overrun else None, "within": not late}


def span_end(result, total):
    """The last cycle of the rule's timing span (D4.3 (a); R394 item 7), from the result's own facts; None when the
    facts do not give it."""
    rule, verdict, f = result["rule"], result["verdict"], result["facts"]
    if rule in ("K1", "K2", "K7") and verdict == PASS:
        return total
    if verdict == FAIL and rule in ("K1", "K2", "K7"):
        return f.get({"K1": "contact_tick", "K2": "first_break_tick", "K7": "first_contact_tick"}[rule])
    if rule == "K3":
        return f.get("fault_tick")
    if rule == "K4" and verdict == PASS:
        case = f.get("case")
        if case == 2:
            return f.get("job_tick")
        if case == 3:
            return f.get("excuse_tick")
        return total if case == 4 else None
    if rule == "K4":
        if f.get("heading") == "task speed not held":
            return f.get("first_below_tick")
        if f.get("heading") in ("never at task speed", "the job point never reached"):
            return f.get("judged_span_last_tick")
        return None
    if rule == "K8":
        if "k4_from_c" not in f:
            return f.get("r_regain_tick")
        r, k = f.get("r_regain_tick"), f.get("k4_from_c_span_last_tick")
        if not all(isinstance(x, int) and not isinstance(x, bool) for x in (r, k)):
            return None
        return max(r, k)
    return None


def withheld(result, reason, gate):
    """checker8/rules.py's INCONCLUSIVE result for the rule, with the gate's own record beside it."""
    return {"rule": result["rule"], "applies": True, "verdict": INCONCLUSIVE, "reason": reason, "facts": {},
            "chain": None, "margin": None, "margin_note": None, "gate": gate}


def timing_gate(row, results, values):
    """D2.1's step 4 on one row: (the results after the gate, in their order, and timing()'s figures or None when the
    cycles cannot be read). A result the gate leaves is returned as it came."""
    total = row["sc"]["ticks_total"]
    try:
        t = timing(row, values)
    except Unreadable as e:
        return [withheld(r, "the timing gate cannot read this row's cycles: %s" % e, {"withheld_by": "timing"})
                if r["rule"] in GATED and r["verdict"] in (PASS, FAIL) else r for r in results], None
    out = []
    for r in results:
        if r["rule"] not in GATED or r["verdict"] not in (PASS, FAIL):
            out.append(r)
            continue
        end = span_end(r, total)
        if not isinstance(end, int) or isinstance(end, bool) or not 0 <= end <= total:
            out.append(withheld(r, "the timing gate cannot read this rule's timing span from its facts",
                                {"withheld_by": "timing", "verdict": r["verdict"]}))
            continue
        first = next((c for c in t["late"] if c[0] <= end), None)
        if first is None:
            out.append(r)
            continue
        worst = max(first[1], first[2]) if first[2] is not None else first[1]
        out.append(withheld(r, SENTENCE % (first[0], ms(worst, t["limit_ns"]), ms(t["limit_ns"])),
                            {"withheld_by": "timing", "verdict": r["verdict"], "span": [1, end], "cycle": first[0],
                             "lateness_ns": first[1], "overrun_ns": first[2]}))
    return out, t
