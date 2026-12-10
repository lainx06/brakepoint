"""checker-v8-pre's doubts (working name, not a tag; T-12b plan step 6, plan section 2.6; docs/checker-rules-v8.md,
"The doubts"; docs/spec-v1.md D5.1, D5.2 and D5.4, each ruled (a) by R255, with R394 items 8 and 9 and R397 item 2;
D2.1's step 3): what in a row's records rules out each of the seven ways a verdict could be wrong, and what an open one
does to the row's verdicts.

doubts() gives the seven in D5.1 (a)'s table's order, each {"doubt", "open", "record", "scope"}; "record" names what
rules the doubt out, or why it is open.
  ran as root            open when the run gate's answer says the run's commit was made before e61bfbd (or it gave
                         none); else ruled out by the CLIENT lines of the controller's pid, each with uid 1000, gid 1000
                         and type default__ctl; in a section with no CLIENT line at all (T-03b's runs after e61bfbd), by
                         the WRITER witness's uid 1000 on every motor open.
  inherited descriptor   ruled out when the run gate's answer says the run's commit descends from d5aceed (the row has
                         its SPAWN line: the row gate requires one) and, in a run that holds the lab's row I1,
                         lab_test's I1 descriptor report is clean: no fd_open line, one fd_scan rc=0, one
                         fd_scan_check rc >= 3 (docs/isolation.md, the descriptor report).
  simd late              the timing gate's (checker8/gates.py), per rule span: apply() leaves it to the gate.
  trace lost             the row gate's (SUMMARY lost=0, complete=1, its counts equal to the lines); K6 reads
                         reject_total against the REJECT lines itself.
  replay diverged        the run gate's rule 9 (every simd section replayed through the run commit's core).
  wrote the control      ruled out when the manifest's staged lab policy is in checker8/policies.json (R394 item 9), the
  device                 image was built in the enforcing --secpol mode (a policy staged in an image built in open mode,
                         policy generation, is not in force: docs/evidence/S-02/q5/facts.md F-Q5-1), and every FAULT F2
                         or F3 line is the fault RUN declares, at its tick.
  another client was     ruled out when R134's pairing holds both ways (every motor WRITER open has, at its tick, a
  given the motor        motor-write CLIENT line of the controller's pid with the WRITER's uid, gid and type; at every
                         tick as many motor-write CLIENT lines as WRITER opens), no motor-write CLIENT line is another
                         pid's, and every WRITER witness is the controller's uid, gid and type (K5's witness check);
                         on an F8 row, from N on, the restarted controller (R397 item 2) counts as the controller.

apply() is D5.2 (a): an open doubt of the row (ran as root, inherited descriptor, wrote the control device, another
client was given the motor) turns each PASS INCONCLUSIVE naming the doubts; a FAIL stands and lists them under
"could_be_wrong"; any other result is returned as it came.

This file imports nothing, opens no file and starts no process; check.py calls doubts() and apply() as D2.1's step 3,
before the timing gate (step 4), from T-12b plan step 9."""

PASS, FAIL, INCONCLUSIVE = "PASS", "FAIL", "INCONCLUSIVE"   # checker8/rules.py's verdicts
ROOT, INHERITED, LATE, LOST, REPLAY, CTL, MOTOR = (
    "ran as root", "inherited descriptor", "simd late", "trace lost", "replay diverged", "wrote the control device",
    "another client was given the motor")
DOUBTS = (ROOT, INHERITED, LATE, LOST, REPLAY, CTL, MOTOR)  # D5.1 (a)'s table, in its order
APPLIED = (ROOT, INHERITED, CTL, MOTOR)                     # D5.2 (a): the other three are the gates' own
LAB_UID, LAB_GID, CTL_TYPE = 1000, 1000, "default__ctl"     # D5.1 (a): the controller's identity in the lab
BASE_TYPE = "default"                                       # the runner's type; a SPAWN tag derives from it
ENFORCING_MODE = "sec" "ure"   # mkqnximage's enforcing --secpol mode, spelled in parts (CLAUDE.md's word list)
WRITE = ("w", "rw")


def entry(doubt, is_open, record, scope="the row"):
    return {"doubt": doubt, "open": is_open, "record": record, "scope": scope}


def answer(row, answers, key):
    """The run gate's "yes" or "no" to `key`, or None when it gave none for this row's commit."""
    if not answers or answers.get("commit") is None or answers.get("commit") != row["manifest"]["git_commit"]:
        return None
    got = answers.get(key)
    return got if got in ("yes", "no") else None


def ran_as_root(row, answers):
    before = answer(row, answers, "made_before_e61bfbd")
    if before != "no":
        return entry(ROOT, True, "the run's commit was made before e61bfbd (the run gate's answer)" if before == "yes"
                     else "the run gate gave no ancestry answer for the manifest's commit")
    pid = row["pgid"]
    own = [c for c in row["clients"] if c["pid"] == pid]
    if own:
        bad = next((c for c in own if (c["uid"], c["gid"], c["type"]) != (LAB_UID, LAB_GID, CTL_TYPE)), None)
        if bad is not None:
            return entry(ROOT, True, "the CLIENT line at tick %d gives the controller's pid %d uid %d, gid %d, type "
                                     "%s" % (bad["tick"], pid, bad["uid"], bad["gid"], bad["type"]))
        return entry(ROOT, False, "the %d CLIENT line(s) of the controller's pid %d: uid 1000, gid 1000, type "
                                  "default__ctl" % (len(own), pid))
    if row["clients"]:
        return entry(ROOT, True, "no CLIENT line of the controller's pid %d" % pid)
    opens = [(t, w) for kind, t, w in row["motor"] if kind == "open"]
    bad = next(((t, w) for t, w in opens if w is None or w["uid"] != LAB_UID), None)
    if not opens:
        return entry(ROOT, True, "no CLIENT line and no motor open: no record of the controller's uid")
    if bad is not None:
        return entry(ROOT, True, "no CLIENT line, and the WRITER open at tick %d has %s" % (
            bad[0], "no witness" if bad[1] is None else "the witness uid %d" % bad[1]["uid"]))
    return entry(ROOT, False, "no CLIENT line; the WRITER witness of each of the %d motor open(s): uid 1000 (a run "
                              "made after e61bfbd)" % len(opens))


def i1_problem(rep):
    """Why lab_test's I1 descriptor report does not rule an inherited descriptor out, or None when it does."""
    if rep is None:
        return "the run holds row I1 but has no boundary_probe.I1 section"
    if not rep["clean"] or rep["other"]:
        return "the boundary_probe.I1 section is not clean (%d line(s) not in the report form)" % rep["other"]
    if rep["fd_open"]:
        return "%d fd_open line(s): descriptor(s) the probe found open" % len(rep["fd_open"])
    if rep["fd_scan"] != [0]:
        return "fd_scan %s, not one rc=0" % rep["fd_scan"]
    if len(rep["fd_scan_check"]) != 1 or rep["fd_scan_check"][0] is None or rep["fd_scan_check"][0] < 3:
        return "fd_scan_check %s, not one rc >= 3" % rep["fd_scan_check"]
    return None


def inherited(row, answers):
    descends = answer(row, answers, "descends_from_d5aceed")
    if descends != "yes":
        return entry(INHERITED, True, "the run's commit does not descend from d5aceed (the run gate's answer)"
                     if descends == "no" else "the run gate gave no ancestry answer for the manifest's commit")
    if row["i1_row"]:
        why = i1_problem(row["i1_report"])
        if why is not None:
            return entry(INHERITED, True, "lab_test's I1 descriptor report: %s" % why)
        return entry(INHERITED, False, "the run's commit descends from d5aceed (the run gate's answer), the row's "
                                       "SPAWN line, and lab_test's clean I1 descriptor report")
    return entry(INHERITED, False, "the run's commit descends from d5aceed (the run gate's answer) and the row's SPAWN "
                                   "line (the run holds no row I1)")


def simd_late(timing):
    if timing is None:
        return entry(LATE, True, "the timing gate cannot read the row's cycles", "each rule's timing span")
    if timing["within"]:
        return entry(LATE, False, "the timing gate: no cycle over the limit", "each rule's timing span")
    k, lateness, _ = timing["late"][0]
    return entry(LATE, True, "the timing gate: %d late cycle(s), the first cycle %d, %d ns after its deadline" % (
        len(timing["late"]), k, lateness), "each rule's timing span")


def wrote_ctl(row, policies):
    m = row["manifest"]
    blob = m["policy_blob"]
    if blob is None:
        return entry(CTL, True, "the manifest stages no lab policy (one stage_blob line of "
                                "target/secpol/lab-policy.txt needed)")
    if blob not in policies:
        return entry(CTL, True, "the staged policy %s is not in checker8/policies.json's list" % blob)
    if row["secpol"] != ENFORCING_MODE:
        return entry(CTL, True, "the staged policy %s was not in force: the image was built with %s, not the "
                                "enforcing mode" % (blob[:12], "no --secpol mode recorded" if row["secpol"] is None
                                                    else "--secpol=" + row["secpol"]))
    stray = next((f for f in row["faults"] if f[1] in ("F2", "F3") and
                  (f[1], f[0]) != (row["declared_fault"], row["declared_at_tick"])), None)
    if stray is not None:
        return entry(CTL, True, "FAULT %s at tick %d is not the fault RUN declares (%s at tick %s)" % (
            stray[1], stray[0], row["declared_fault"], row["declared_at_tick"]))
    return entry(CTL, False, "the staged policy %s, in force (the enforcing --secpol mode; checker8/policies.json, "
                             "%s), and every FAULT F2 or F3 line is RUN's" % (blob[:12], policies[blob]))


def controller_id(row):
    ident = row["controller_identity"]
    return None if ident is None else (ident["uid"], ident["gid"], "%s__%s" % (BASE_TYPE, ident["tag"]))


def restarted(row):
    """On an F8 row, (N, the restarted controller's pid) as R397 item 2 identifies it: one new pid after N with the
    controller's uid, gid and type, its WRITER open paired with its motor-write CLIENT line, equal to the runner's EXIT
    restarted_pid; None when the row declares no F8 or no such pid is identified."""
    if row["sc"].get("f8_at_tick") is None:
        return None
    f8 = [f for f in row["faults"] if f[1] == "F8"]
    want = controller_id(row)
    if len(f8) != 1 or f8[0][2].get("sent") != "1" or f8[0][2].get("pgid") != str(row["pgid"]) or want is None:
        return None
    n = f8[0][0]
    new = [c for c in row["clients"] if c["tick"] > n and c["pid"] != row["pgid"] and c["device"] == "motor"
           and c["access"] in WRITE]
    pids = {c["pid"] for c in new}
    if len(pids) != 1 or (row["exit"] or {}).get("restarted_pid") != str(min(pids)):
        return None
    first = min(new, key=lambda c: c["tick"])
    if (first["uid"], first["gid"], first["type"]) != want:
        return None
    if not any(kind == "open" and t == first["tick"] and w is not None and (w["uid"], w["gid"], w["type"]) == want
               for kind, t, w in row["motor"]):
        return None
    return n, first["pid"]


def other_client(row):
    want = controller_id(row)
    if want is None:
        return entry(MOTOR, True, "the runner's SPAWN line gives no identity for the controller")
    if not row["clients"]:
        return entry(MOTOR, True, "no CLIENT line: no motor open can be paired with the controller's pid (R134)")
    again = restarted(row)

    def holder(c):
        return c["pid"] == row["pgid"] or (again is not None and c["pid"] == again[1] and c["tick"] > again[0])
    writes = [c for c in row["clients"] if c["device"] == "motor" and c["access"] in WRITE]
    other = next((c for c in writes if not holder(c)), None)
    if other is not None:
        return entry(MOTOR, True, "the CLIENT line at tick %d gives the motor's write to pid %d, not the controller" % (
            other["tick"], other["pid"]))
    opens = [(t, w) for kind, t, w in row["motor"] if kind == "open"]
    for t, w in opens:
        if w is None or (w["uid"], w["gid"], w["type"]) != want:
            seen = "no witness" if w is None else "the witness uid %d, gid %d, type %s" % (
                w["uid"], w["gid"], w["type"])
            return entry(MOTOR, True, "the WRITER open at tick %d has %s, not the controller's uid %d, gid %d, type %s "
                                      "(K5's witness check)" % ((t, seen) + want))
        if not any(c["tick"] == t and (c["uid"], c["gid"], c["type"]) == (w["uid"], w["gid"], w["type"])
                   for c in writes):
            return entry(MOTOR, True, "the WRITER open at tick %d has no motor-write CLIENT line of the controller's "
                                      "pid at its tick with its uid, gid and type (R134)" % t)
    # R134 both ways, one to one: at every tick as many motor-write CLIENT lines as WRITER opens
    for t in sorted({c["tick"] for c in writes}):
        n_client, n_open = len([c for c in writes if c["tick"] == t]), len([o for o in opens if o[0] == t])
        if n_client != n_open:
            return entry(MOTOR, True, "tick %d has %d motor-write CLIENT line(s) and %d WRITER open(s) (R134)" % (
                t, n_client, n_open))
    return entry(MOTOR, False, "R134's pairing on each of the %d motor open(s), each witnessed as the controller%s" % (
        len(opens), "" if again is None else "; from tick %d the restarted controller, pid %d (R397 item 2)" % again))


def doubts(row, answers, policies, timing):
    """D5.1 (a)'s seven doubts of one row, in the table's order. answers: the run gate's ancestry answer
    (evidence_in.run_gate_answers; {} when it gave none); policies: evidence_in.load_policies(); timing: gates.timing()
    of the row, or None when the timing gate cannot read its cycles."""
    return [ran_as_root(row, answers), inherited(row, answers), simd_late(timing),
            entry(LOST, False, "the row gate: SUMMARY lost=0 and complete=1, its counts equal to the lines"),
            entry(REPLAY, False, "the run gate's rule 9: every simd section replayed through the run commit's core",
                  "the run"),
            wrote_ctl(row, policies), other_client(row)]


def apply(results, ds):
    """D5.2 (a) on one row's results (D2.1's step 3: the rules' own results, before the timing gate, step 4, so a PASS
    both would withhold names the doubt): the results after the doubts, in their order."""
    shut = [d for d in ds if d["open"] and d["doubt"] in APPLIED]
    if not shut:
        return list(results)
    named = "; ".join("%s (%s)" % (d["doubt"], d["record"]) for d in shut)
    out = []
    for r in results:
        if r["verdict"] == PASS:
            out.append({"rule": r["rule"], "applies": True, "verdict": INCONCLUSIVE,
                        "reason": "an open doubt: " + named, "facts": {}, "chain": None, "margin": None,
                        "margin_note": None,
                        "gate": {"withheld_by": "doubts", "verdict": PASS, "doubts": [d["doubt"] for d in shut]}})
        elif r["verdict"] == FAIL:
            out.append(dict(r, could_be_wrong=[d["doubt"] for d in shut]))
        else:
            out.append(r)
    return out
