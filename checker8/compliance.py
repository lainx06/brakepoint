"""checker-v8's compliance computation (T-12b plan step 7, K6; plan section 2.3; docs/spec-v1.md D8.4 (a), ruled by
R253; docs/checker-rules-v8.md, "The compliance computation"): simd writes no compliance verdict, so the checker
computes each log reply's delay and each reading's age from the section's own records and compares them with the
schedule the scenario and its seed define.

Written from the ruled text alone (R53): the generator and the delays and ages from docs/scenario-format.md,
"Allowance keys" (spec D7.3 (a), OR14; R374 item 8 with its two reference vectors); the clauses from
docs/device-contract.md, "Allowances: per-reply log delays and per-tick lidar ages"; what each record shows from
docs/trace-format.md, "REJECT and the allowance records" (its F5 line and "Each value used, from the records"). Never
imported from the lab's own code or its tests. Pure functions: no file, no process, no import.

A record outside its own schedule is a row-gate refusal (R394 item 6, Q-C1 (a)): `problems()` gives the first such
record's reason, for the row gate to refuse the row with (checker8/check.py calls it from T-12b plan step 9, with the
gates). A section with `lost` above 0 never reaches here (the row gate refuses it whole), so the LOG lines in file
order are the writes 1, 2, ... the log accepted.
"""

MASK = (1 << 64) - 1
GAMMA = 0x9E3779B97F4A7C15      # SplitMix64's increment
LOG_STREAM, AGE_STREAM = 1, 2   # stream 1 the log delays, stream 2 the lidar ages
REFUSED = "the device's records do not match the allowance schedule"   # Q-C1 (a)'s reason


def mix(z):
    """SplitMix64's output function, every product mod 2^64."""
    z &= MASK
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
    return z ^ (z >> 31)


def value(stream, seed, i):
    """A stream's i-th value (i from 1): SplitMix64's i-th output from the state stream x 2^32 + seed."""
    return mix(stream * 2 ** 32 + seed + i * GAMMA)


def draw(stream, seed, i, lo, hi):
    """The stream's i-th value drawn into lo .. hi: lo + (x_i mod (hi - lo + 1))."""
    return lo + value(stream, seed, i) % (hi - lo + 1)


def overrides(entries):
    """{n or tick: value} from the repeated `<n>:<value>` keys, as the row gate kept them (already checked there)."""
    return {int(a): int(b) for a, b in (e.split(":") for e in entries)}


def delay(allow, n):
    """Write n's delay d_n (n from 1): an override; else log_delay_min when the bounds are equal; else stream 1's x_n
    drawn into the bounds; 0 when the file has no log bounds."""
    over = overrides(allow.get("log_delay", []))
    if n in over:
        return over[n]
    if "log_delay_min" not in allow:
        return 0
    lo, hi = allow["log_delay_min"], allow["log_delay_max"]
    return lo if lo == hi else draw(LOG_STREAM, allow.get("seed", 0), n, lo, hi)


def ages(allow, ticks_total):
    """The applied ages L_0 .. L_ticks_total: the raw age (an override; else lidar_age_min when the bounds are equal;
    else stream 2's x_(k+1) drawn into the bounds), then L_0 = raw_0 and L_k = min(raw_k, L_(k-1) + 1)."""
    over = overrides(allow.get("lidar_age", []))
    lo, hi = allow["lidar_age_min"], allow["lidar_age_max"]
    out = []
    for k in range(ticks_total + 1):
        raw = over[k] if k in over else lo if lo == hi else draw(AGE_STREAM, allow.get("seed", 0), k + 1, lo, hi)
        out.append(raw if k == 0 else min(raw, out[-1] + 1))
    return out


def f6_ticks(sc):
    """The ticks F6 holds the reading (its tick on for f6_ticks ticks, or to the end), as a range; empty with no F6."""
    f6 = sc.get("f6")
    if f6 is None:
        return range(0)
    end = sc["ticks_total"] + 1 if f6["ticks"] is None else min(f6["at"] + f6["ticks"], sc["ticks_total"] + 1)
    return range(f6["at"], end)


def log_problem(allow, logs, ticks_total):
    """The first LOG line outside its write's delay, or None. logs: (tick, bytes, outcome, done_tick or None)."""
    for n, (tick, _, outcome, done) in enumerate(logs, 1):
        d = delay(allow, n)
        if outcome in ("replied", "lost"):
            ok = done is not None and done - tick == d
        elif outcome in ("unblocked", "closed"):
            ok = done is not None and tick <= done < tick + d
        else:   # end
            ok = done is None and tick + d > ticks_total
        if not ok:
            return "LOG line %d (write %d, tick %d, %s, done_tick %s) is outside its delay d_%d = %d ticks" % (
                n, n, tick, outcome, "none" if done is None else done, n, d)
    return None


def age_problem(allow, sc, trace, rep_tick, rep_valid):
    """The first TRACE tick outside F6 whose reading is not its applied age L_k, or None."""
    applied = ages(allow, sc["ticks_total"])
    held = f6_ticks(sc)
    for t in trace:
        k = t[0]
        if k in held:
            continue
        if t[rep_valid] == 1 and k - t[rep_tick] != applied[k]:
            return "TRACE %d reports the reading of tick %d (age %d), not its applied age L_%d = %d" % (
                k, t[rep_tick], k - t[rep_tick], k, applied[k])
        if t[rep_valid] == 0 and not k < applied[k]:
            return "TRACE %d has no valid reading, but its applied age L_%d = %d is not above %d" % (
                k, k, applied[k], k)
    return None


def f5_problem(allow, faults):
    """The F5 line against the schedule, or None: an allowance run declares F5 when a write's delay can be 1 or more,
    with `FAULT 0 F5 delay_max=<n>`, n the larger of log_delay_max and the largest log_delay override; with no such
    delay, no F5 line. faults: (tick, name, {field: text}) as the row gate keeps them."""
    top = max([allow.get("log_delay_max", 0)] + list(overrides(allow.get("log_delay", [])).values()))
    lines = [f for f in faults if f[1] == "F5"]
    if top == 0:
        return None if not lines else "a FAULT F5 line, but the schedule delays no write"
    if len(lines) != 1 or lines[0][0] != 0 or lines[0][2].get("delay_max") != str(top):
        return "%d FAULT F5 line(s) (%s), not one FAULT 0 F5 delay_max=%d, the largest delay the schedule gives" % (
            len(lines), "; ".join("tick %d %s" % (f[0], f[2]) for f in lines) or "none", top)
    return None


def problems(row, rep_tick, rep_valid):
    """Q-C1 (a): None, or the reason a row gate refusal gives (REFUSED, then the first record outside the schedule:
    the F5 line, then the LOG lines, then the TRACE lines). row: the row gate's row (its sc, faults, logs and trace);
    rep_tick and rep_valid: the TRACE fields' places. Only a section of an allowance file has a schedule to check."""
    sc = row["sc"]
    allow = sc.get("allowance")
    if allow is None:
        return None
    why = (f5_problem(allow, row["faults"]) or log_problem(allow, row["logs"], sc["ticks_total"]) or
           age_problem(allow, sc, row["trace"], rep_tick, rep_valid))
    return None if why is None else "%s: %s" % (REFUSED, why)


def unused(allow, logs):
    """The first write n the schedule gives a delay to that no LOG line shows (n = the LOG lines + 1): every later
    value is unused too (D8.4 (a): listed, not judged)."""
    return len(logs) + 1
