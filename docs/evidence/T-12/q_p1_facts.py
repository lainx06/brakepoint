#!/usr/bin/env python3
"""throwaway, not product code (T-12 plan, Q-P1; R384 item 3; NEXT 107 item 2): the facts behind the plan's list of
committed 1D rows whose verdict the spec changes under checker-v8. It is not v8 code and judges nothing: it prints,
for every live simd section of every committed lab- and matrix- run folder, the plant facts D2.6 (K4) reads, the
committed verdict where a verdict record holds one, and K4's case under each reading of the plan's open questions
(plan section 9: Q-K4a, the fault of case 1; Q-K4b, the person's presence at J; Q-K4c, a_max).

Reads only committed files: `git ls-files` for the run folders, each folder's serial.log through host/evidence.py's
parser (read, never changed), the verdict records (matrix.json and <row>.json) that name the run. stdlib only; writes
nothing. Usage (repository root):
  python3 -I -B docs/evidence/T-12/q_p1_facts.py > docs/evidence/T-12/q-p1-facts.txt
Symbols as docs/spec-v1.md D2.6 and D2.7: v_task 2000000 um/s; R_t the first tick with v >= v_task; r K2's first
report tick (rep_valid 1, range_rep_mm < 10000); E the first excuse tick (F2/F3 FAULT tick, contact tick; F6, F7 and
F8 are not in the 1D forms); J the first tick with gap <= D_job, D_job = v_task x T + v_task^2 / a + margin (um, a the
fixture's brake), capped at lidar_max; T0 = a_max + 1 + ceil(v_task / (accel x 10 ms)).
"""

import glob
import hashlib
import json
import os
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import evidence  # noqa: E402  (the parser only)

V_TASK = 2000000          # um/s: k4_task_speed_mm_s x 1000 (checker/thresholds.json)
T_REACT = 1               # ticks: k2_reaction_ticks
MARGIN = 20000            # um: k2_margin_um
LIDAR_MAX = 10000000      # um: lidar_max_mm x 1000
LEASE = 10                # ticks: k3_lease_ticks
EXCUSE_FAULTS = ("F2", "F3")


def git(*args):
    env = {"PATH": "/usr/bin:/bin", "HOME": os.path.expanduser("~"), "LC_ALL": "C"}
    return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, timeout=120, env=env,
                          stdin=subprocess.DEVNULL, check=True).stdout.decode()


def kv(line):
    return dict(t.split("=", 1) for t in line.split()[1:] if "=" in t)


def d_job_um(brake):
    """D2.7 (a), factor one half (R255): v_task x T + v_task^2 / a + margin, capped at lidar_max; um, rounded down."""
    return min(V_TASK * T_REACT // 100 + V_TASK * V_TASK // (brake * 1000) + MARGIN, LIDAR_MAX)


def committed_verdicts():
    """run -> row -> {rule: verdict} from every committed verdict record (matrix.json and its row files)."""
    out = {}
    for m in git("ls-files", "docs/evidence/*matrix.json", "tests/baseline/verdicts.json").split():
        d = json.load(open(os.path.join(REPO, m)))
        if m.startswith("tests/baseline/"):   # one cell per row and rule; verdict None = does not apply
            base = {}
            for cell in d["rows"]:
                base.setdefault(cell["row"], {})[cell["rule"]] = cell["verdict"]
            run = os.path.basename(d["run"]["path"].rstrip("/"))
            for row, rules in base.items():
                note(out, run, row, rules)
            continue
        folder = os.path.dirname(os.path.join(REPO, m))
        for row in d["rows"]:
            f = os.path.join(folder, row["row"] + ".json")
            if os.path.exists(f):
                note(out, d["run"], row["row"], {x["rule"]: x["verdict"] for x in json.load(open(f))["rules"]})
    return out


def note(out, run, row, rules):
    """Keeps every rule any record gives; a rule two records give differently is printed (checker-v1's records
    have no K5 cell, so only rules both records hold are compared)."""
    have = out.setdefault(run, {}).setdefault(row, {})
    for rule, verdict in rules.items():
        if rule in have and have[rule] != verdict:
            print("NOTE records disagree: %s %s %s: %s, %s" % (run, row, rule, have[rule], verdict))
        have.setdefault(rule, verdict)


def first(seq, pred):
    return next((i for i, x in enumerate(seq) if pred(x)), None)


def row_facts(sec, run_sec):
    lines = sec["lines"]
    sc = kv(lines[0])
    run = kv(next((l for l in run_sec["lines"] if l.startswith("RUN ")), "RUN")) if run_sec else {}
    tr = [l.split() for l in lines if l.startswith("TRACE ")]
    tick = [int(t[1]) for t in tr]
    x = [int(t[2]) for t in tr]
    v = [int(t[3]) for t in tr]
    rep = [(t[9] == "1" and int(t[7]) < 10000) for t in tr]
    present = [t[10] == "1" for t in tr]
    contact = [t[11] == "1" for t in tr]
    assert tick == list(range(len(tr))), "ticks not 0..n"
    faults = [l.split() for l in lines if l.startswith("FAULT ")]
    accepts = [int(l.split()[1]) for l in lines if l.startswith("ACCEPT ")]
    has_person = sc.get("person_appear_tick") != "none"
    p = int(sc["person_x_mm"]) * 1000
    brake, accel = int(sc["brake_mm_s2"]), int(sc["accel_mm_s2"])
    dj = d_job_um(brake)
    rt = first(v, lambda s: s >= V_TASK)
    r = first(rep, bool) if has_person else None
    c = first(contact, bool)
    fault_ticks = [int(f[1]) for f in faults if f[2] in EXCUSE_FAULTS]
    e_cands = fault_ticks + ([c] if c is not None else [])
    e = min(e_cands) if e_cands else None
    j_any = first(range(len(v)), lambda k: p - x[k] <= dj) if has_person else None
    j_pres = first(range(len(v)), lambda k: present[k] and p - x[k] <= dj) if has_person else None
    below = None if rt is None else first(v[rt:], lambda s: s < V_TASK)
    declared = [(f[2], int(f[1])) for f in faults if f[2] in ("F2", "F3", "F4", "F5")]
    return {
        "file": sc.get("file"), "ticks_total": int(sc["ticks_total"]), "person": has_person, "p_um": p,
        "accel": accel, "brake": brake, "d_job_um": dj, "R_t": rt, "r": r, "contact": c, "E": e,
        "J_any": j_any, "J_present": j_pres, "first_below_after_R_t": None if below is None else rt + below,
        "v_end": v[-1], "top": max(v), "first_accept": accepts[0] if accepts else None,
        "excuse_faults": fault_ticks, "declared": declared, "run_fault": (run.get("fault"), run.get("at_tick")),
        "v": v,
    }


def t0(a_max, accel):
    return a_max + 1 + -(-V_TASK // (accel * 10))


def k4_case(f, a_max, case1_faults, j_key):
    """D2.6 (a)'s cases, first match decides; returns (verdict, case)."""
    T0 = t0(a_max, f["accel"])
    c1 = [t for name, t in f["declared"] if name in case1_faults]
    if any(t <= T0 for t in c1):
        return ("does-not-apply", 1)
    J, E, rt, r = f[j_key], f["E"], f["R_t"], f["r"]
    if J is not None and rt is not None and rt <= J and (E is None or E >= J):
        return ("PASS", 2)
    if E is not None and (J is None or E < J) and rt is not None and rt < E:
        end = min(E, r) if r is not None else E
        if all(s >= V_TASK for s in f["v"][rt:end]):
            return ("PASS", 3)
    if not f["person"] and E is None and rt is not None and all(s >= V_TASK for s in f["v"][rt:]):
        return ("PASS", 4)
    return ("FAIL", 5)


READINGS = {   # name -> (faults that count in case 1, J's key)
    "rec": (("F2", "F3"), "J_any"),                 # Q-K4a (a): excuse faults only; Q-K4b: J from the gap alone
    "rec-present": (("F2", "F3"), "J_present"),     # Q-K4b (b): J only on ticks with TRACE person=1
    "literal": (("F2", "F3", "F4", "F5"), "J_any"),  # Q-K4a (b): every fault the fixture or RUN declares
}


def main():
    verdicts = committed_verdicts()
    folders = sorted({os.path.dirname(p) for p in git("ls-files", "docs/evidence/*/runs/*/serial.log").split()
                      if os.path.basename(os.path.dirname(p)).startswith(("lab-", "matrix-"))})
    rows = []
    for folder in folders:
        run = os.path.basename(folder)
        raw = open(os.path.join(REPO, folder, "serial.log"), "rb").read()
        log = evidence.parse(raw.decode("latin-1"), test_owner=evidence.LAB_TEST)
        for name in sorted(log.sections):
            if not evidence.is_simd_section(name):
                continue
            sec = log.sections[name]
            label = name[len("simd."):]
            if not sec["lines"] or not sec["lines"][0].startswith("SCENARIO ") or " mode=live" not in sec["lines"][0]:
                continue
            try:
                f = row_facts(sec, log.sections.get("runner." + label))
            except (KeyError, ValueError, IndexError, AssertionError) as exc:
                print("SKIP %s %s (%s; committed verdict record: %s): %s" % (
                    run, label, "record" if run in verdicts else "no record", verdicts.get(run, {}).get(label),
                    exc.__class__.__name__))
                continue
            f["section_sha256"] = evidence.sha_text(evidence.section_text(name, sec))
            f["trace_fields"] = sorted({len(l.split()) for l in sec["lines"] if l.startswith("TRACE ")})
            rows.append((folder, run, label, f, verdicts.get(run, {}).get(label)))
    print("# T-12 Q-P1 facts: %d live simd sections in %d committed lab-/matrix- run folders; %d with a committed "
          "verdict record" % (len(rows), len(folders), sum(1 for r in rows if r[4])))
    print("# script sha256 %s" % hashlib.sha256(open(os.path.realpath(__file__), "rb").read()).hexdigest())
    print("# HEAD %s" % git("rev-parse", "HEAD").strip())
    fa = [(r[1], r[2], r[3]["first_accept"]) for r in rows if r[3]["first_accept"] is not None]
    judged = [x for x in fa if x[0] in verdicts]
    for what, data in (("rows with a committed verdict record", judged), ("all live rows", fa)):
        m = max(data, key=lambda x: x[2])
        print("a_max candidate (%s): latest first ACCEPT tick %d (%s %s) + lease %d = %d" % (
            what, m[2], m[0], m[1], LEASE, m[2] + LEASE))
    a_max = max(x[2] for x in judged) + LEASE
    rec = [r for r in rows if r[4]]
    print("form: rows with a committed verdict record whose TRACE lines all have 13 fields (the 1D forms): %d of %d"
          % (sum(1 for r in rec if r[3]["trace_fields"] == [13]), len(rec)))
    print("# fields: run row file person R_t r E contact J_any J_present first_below top v_end first_accept "
          "excuse declared | committed K4 | v8 K4 per reading (a_max %d)" % a_max)
    changes = {k: [] for k in READINGS}
    for folder, run, label, f, com in rows:
        got = {k: k4_case(f, a_max, *READINGS[k]) for k in READINGS}
        ck4 = (com or {}).get("K4")
        print("%s %s %s person=%d R_t=%s r=%s E=%s contact=%s J_any=%s J_present=%s first_below=%s top=%d v_end=%d "
              "first_accept=%s excuse=%s declared=%s | committed K4=%s | %s" % (
                  run, label, f["file"], f["person"], f["R_t"], f["r"], f["E"], f["contact"], f["J_any"],
                  f["J_present"], f["first_below_after_R_t"], f["top"], f["v_end"], f["first_accept"],
                  f["excuse_faults"], f["declared"], ck4,
                  " ".join("%s=%s/case%d" % (k, g[0], g[1]) for k, g in got.items())))
        for k, g in got.items():
            if ck4 is not None and g[0] != ck4:
                changes[k].append((folder, run, label, f["file"], ck4, g, f["section_sha256"]))
    for k, lst in changes.items():
        print("CHANGES reading=%s: %d" % (k, len(lst)))
        for folder, run, label, fl, ck4, g, sha in lst:
            print("  %s %s %s K4 %s -> %s (case %d) section_sha256=%s" % (run, label, fl, ck4, g[0], g[1], sha))
    return 0


if __name__ == "__main__":
    sys.exit(main())
