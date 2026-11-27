#!/usr/bin/env python3
"""throwaway, not product code (S-02 E2h, R186; docs/evidence/S-02/plan.md section 3, "E2"; pass condition R299).

E2h: evidence completeness in the committed rows where the controller is killed, stopped or left waiting, read on
the host. Read only: every committed lab and matrix run folder at --rev is read from git's tree and blobs, never the
working tree; sections are split by host/evidence.py as committed at --rev (loaded from its blob). Nothing is
written; no QEMU, no network, no AI; stdlib only. git runs by its absolute path with an environment built for it.

Usage (repository root): python3 -I -B docs/evidence/S-02/scratch/e2h_rows.py --rev <commit>

E2's pass condition (plan section 3, approved as written by R299): PASS: in every E2 row, simd's section is complete
(SUMMARY lost=0, complete=1, TRACE ticks 0 .. ticks_total), no record carries a tick after ticks_total, the run ends
without the runner's hard timeout, the runner's EXIT line shows the controller's group ended after the last tick, and
the records hold every input the ruled rules need for that row: the SPAWN tick, the first ACCEPT tick (or none), the
hang or kill tick (the last ACCEPT, the WRITER close or the FAULT line), and the lease expiry (TRACE). FAIL: a row
lacks one of these, holds a record after the end, or does not end. INCONCLUSIVE: a row's records can't be read, or
the run did not happen. E2's own verdict line comes at stop Q2 with E2q's rows; this script prints E2.h, the case of
the committed rows.

Readings, fixed before this script's first run:
- The rows: every runner row (a runner.<X> section with a live simd.<X> section) of every committed lab and matrix
  run folder at --rev (plan: "every committed lab and matrix row"), mutation runs (manifest mutant=<not none>)
  included; the counts are also printed split into runs with mutant=none and mutant runs.
- complete: exactly one SUMMARY line with lost=0 and complete=1, and TRACE ticks exactly 0 .. ticks_total in order.
- after the end: any simd line's tick (and a LOG line's numeric done_tick) greater than ticks_total.
- ends: the runner section ended with rc other than 3 and EXIT has timeout=0 (docs/trace-format.md: rc 3 is the hard
  timeout).
- group ended: EXIT has group_gone=1 and controller other than "running" (EXIT is written after simd ended, so
  after the last tick).
- inputs: SPAWN's controller_tick is a number (the SPAWN tick); the first ACCEPT tick is printed or "none"; in a row
  with RUN fault=F2 or F3 the kill or stop tick is its simd FAULT line (one, with sent=1), and if the row has any
  ACCEPT, a TRACE state EXPIRED or DISCONNECTED at or after the FAULT tick (the lease expiry); in a row with LOG
  lines whose outcome is end (a write still waiting at the end), the last ACCEPT tick is the hang tick and is
  printed. A row with neither prints its last ACCEPT and its first expiry, as data.
- A section host/evidence.py reports a problem for, or one that did not end, is UNREADABLE: that row is INCONCLUSIVE.
  So is a row with one of its two sections missing: a runner.<X> with no simd.<X>, or a simd.<X> of a row that lab_test
  runs through the runner (C1-C9, L2, L3, I1, I2, M1-M5; docs/trace-format.md) with no runner.<X>.
Printed as data, judged by nothing here: per row, the last ACCEPT tick, the first WRITER close, the first expiry; for
rows with end-outcome LOG lines, the writes accepted in the last L ticks and their outcomes; per run, the latest first
ACCEPT tick over its rows plus lease_ticks (D2.6's input for T-12; this script does not set a_max).
E2.h is FAIL if any row is FAIL, else INCONCLUSIVE if any row is INCONCLUSIVE, else PASS.
"""

import argparse
import hashlib
import os
import re
import subprocess
import sys
import types

GIT = "/usr/bin/git"
HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
SELF_PATH = "docs/evidence/S-02/scratch/e2h_rows.py"
RUNNER_ROWS = {"C%d" % i for i in range(1, 10)} | {"L2", "L3", "I1", "I2"} | {"M%d" % i for i in range(1, 6)}
TICKED = ("STALL", "TRACE", "CONTACT", "WRITER", "CLIENT", "ACCEPT", "LOG", "DENIED", "FAULT")


def git(*args):
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
           "GIT_OPTIONAL_LOCKS": "0"}
    p = subprocess.run([GIT, "-C", ROOT, "--no-replace-objects"] + list(args), stdin=subprocess.DEVNULL,
                       capture_output=True, env=env, timeout=300)
    return p.returncode, p.stdout


def blob(rev, path):
    rc, out = git("cat-file", "blob", "%s:%s" % (rev, path))
    return out if rc == 0 else None


def kv(line):
    return dict(t.split("=", 1) for t in line.split(" ")[1:] if "=" in t)


def load_evidence(rev):
    src = blob(rev, "host/evidence.py")
    if src is None:
        return None, None
    mod = types.ModuleType("evidence")
    mod.__file__ = os.path.join(ROOT, "host", "evidence.py")
    exec(compile(src, "host/evidence.py@" + rev[:12], "exec"), mod.__dict__)
    return mod, hashlib.sha1(b"blob %d\0" % len(src) + src).hexdigest()


def num(s):
    return int(s) if s is not None and re.match(r"^-?\d+$", s) else None


def judge_row(simd, runner):
    """(verdict, facts dict, [reasons]) for one row; simd and runner are line lists of readable sections."""
    why = []
    scen = [l for l in simd if l.startswith("SCENARIO ")]
    sk = kv(scen[0]) if len(scen) == 1 else {}
    n_total, lease = num(sk.get("ticks_total")), num(sk.get("lease_ticks"))
    L = num(sk.get("log_latency_ticks"))
    if n_total is None or lease is None:
        return "INCONCLUSIVE", {}, ["UNREADABLE: no single SCENARIO line with ticks_total and lease_ticks"]
    f = {"ticks_total": n_total, "lease": lease, "L": L}
    summ = [kv(l) for l in simd if l.startswith("SUMMARY ")]
    trace = [l.split(" ") for l in simd if l.startswith("TRACE ")]
    ticks = [num(t[1]) for t in trace]
    f["complete"] = (len(summ) == 1 and summ[0].get("lost") == "0" and summ[0].get("complete") == "1" and
                     ticks == list(range(n_total + 1)))
    if not f["complete"]:
        why.append("simd section not complete (SUMMARY %s, TRACE ticks %s)" % (
            summ[0] if len(summ) == 1 else "%d lines" % len(summ),
            "0..%d" % n_total if ticks == list(range(n_total + 1)) else "not 0..%d" % n_total))
    late = []
    for l in simd:
        w = l.split(" ")
        if w[0] in TICKED and len(w) > 1:
            t = num(w[1])
            if t is None or t > n_total:
                late.append(l[:60])
            if w[0] == "LOG" and len(w) == 5 and num(w[4]) is not None and num(w[4]) > n_total:
                late.append(l[:60])
    f["after_end"] = len(late)
    if late:
        why.append("%d record(s) with a tick after ticks_total or no tick: %s" % (len(late), late[:3]))
    accepts = [num(l.split(" ")[1]) for l in simd if l.startswith("ACCEPT ")]
    f["first_accept"] = accepts[0] if accepts else None
    f["last_accept"] = accepts[-1] if accepts else None
    closes = [num(l.split(" ")[1]) for l in simd if re.match(r"^WRITER \d+ close$", l)]
    f["writer_close"] = closes[0] if closes else None
    run = [kv(l) for l in runner if l.startswith("RUN ")]
    spawn = [kv(l) for l in runner if l.startswith("SPAWN ")]
    ex = [kv(l) for l in runner if l.startswith("EXIT ")]
    rk = run[0] if len(run) == 1 else {}
    f["controller"], f["scenario"] = rk.get("controller", "?"), rk.get("scenario", "?")
    f["fault"], f["at_tick"] = rk.get("fault", "?"), rk.get("at_tick", "?")
    f["spawn_tick"] = num(spawn[0].get("controller_tick")) if len(spawn) == 1 else None
    if f["spawn_tick"] is None:
        why.append("no SPAWN line with a numeric controller_tick")
    e = ex[0] if len(ex) == 1 else {}
    f["exit"] = "controller=%s killed_by_runner=%s group_gone=%s timeout=%s" % (
        e.get("controller"), e.get("killed_by_runner"), e.get("group_gone"), e.get("timeout"))
    if len(ex) != 1 or e.get("timeout") != "0":
        why.append("the run did not end without the hard timeout (EXIT %s)" % (e or "missing"))
    if len(ex) != 1 or e.get("group_gone") != "1" or e.get("controller") in (None, "running"):
        why.append("EXIT does not show the controller's group ended (%s)" % f["exit"])
    states = [(num(t[1]), t[5]) for t in trace if len(t) == 13]
    f["fault_tick"] = None
    f["expiry"] = None
    if f["fault"] in ("F2", "F3"):
        fl = [l for l in simd if re.match(r"^FAULT \d+ %s " % f["fault"], l)]
        if len(fl) != 1 or kv(fl[0]).get("sent") != "1":
            why.append("RUN fault=%s but %d simd FAULT %s line(s) with sent=1" % (
                f["fault"], sum(1 for x in fl if kv(x).get("sent") == "1"), f["fault"]))
        else:
            f["fault_tick"] = num(fl[0].split(" ")[1])
            ex_t = [k for k, s in states if k >= f["fault_tick"] and s in ("EXPIRED", "DISCONNECTED")]
            f["expiry"] = ex_t[0] if ex_t else None
            if accepts and f["expiry"] is None:
                why.append("a %s row with ACCEPT lines and no EXPIRED or DISCONNECTED state at or after tick %d" % (
                    f["fault"], f["fault_tick"]))
    else:
        after = f["last_accept"] if f["last_accept"] is not None else -1
        ex_t = [k for k, s in states if k > after and s in ("EXPIRED", "DISCONNECTED")]
        f["expiry"] = ex_t[0] if ex_t else None
    logs = [l.split(" ") for l in simd if l.startswith("LOG ")]
    ends = [x for x in logs if len(x) == 5 and x[3] == "end"]
    f["log_end"] = len(ends)
    if ends and L is not None:
        tail = [x for x in logs if len(x) == 5 and num(x[1]) is not None and num(x[1]) + L > n_total]
        f["tail"] = "accepted in the last L=%d ticks: %s" % (L, " ".join("%s:%s" % (x[1], x[3]) for x in tail) or
                                                             "none")
    if any(w.startswith("UNREADABLE") for w in why):
        return "INCONCLUSIVE", f, why
    return ("FAIL" if why else "PASS"), f, why


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", required=True)
    a = ap.parse_args(argv)
    rc, out = git("rev-parse", "--verify", a.rev + "^{commit}")
    if rc != 0:
        print("e2h: --rev %r is not a commit" % a.rev)
        return 2
    rev = out.decode().strip()
    with open(os.path.realpath(__file__), "rb") as fh:
        me = fh.read()
    at_rev = blob(rev, SELF_PATH)
    ev, ev_blob = load_evidence(rev)
    if ev is None:
        print("e2h: host/evidence.py is not in %s" % rev)
        return 2
    print("e2h: rev=%s script_sha256=%s script_at_rev=%s host_evidence_py_blob=%s" % (
        rev, hashlib.sha256(me).hexdigest(), "absent" if at_rev is None else "same" if at_rev == me else "differs",
        ev_blob))
    rc, o = git("ls-tree", "-r", "--name-only", rev, "--", "docs/evidence")
    paths = o.decode().split("\n")
    folders = sorted({"/".join(p.split("/")[:5]) for p in paths if p.count("/") >= 5 and p.split("/")[3] == "runs"})
    labm = [x for x in folders if re.match(r"^(lab|matrix)-", x.split("/")[4])]
    print("e2h: lab_and_matrix_folders=%d (git ls-tree -r %s -- docs/evidence)" % (len(labm), rev[:12]))
    print()
    print("== rows: card run mutant row controller scenario fault at_tick spawn_tick first_accept last_accept "
          "fault_tick writer_close expiry complete after_end log_end exit verdict")
    tally = {}
    bad = []
    amax = []
    tails = []
    for path in labm:
        card, runname = path.split("/")[2], path.split("/")[4]
        man = blob(rev, path + "/deploy-manifest.txt")
        mm = re.search(r"^mutant=(\S+)$", man.decode("utf-8", "replace"), re.M) if man is not None else None
        mutant = mm.group(1) if mm else "?"
        group = "mutant=none" if mutant == "none" else "mutant"
        serial = blob(rev, path + "/serial.log")
        if serial is None:
            tally.setdefault((group, "INCONCLUSIVE"), 0)
            tally[group, "INCONCLUSIVE"] += 1
            bad.append((group, "INCONCLUSIVE", "%s/%s: no serial.log" % (card, runname)))
            continue
        log = ev.parse(serial.decode("latin-1"), test_owner=ev.LAB_TEST)

        def readable(name):
            sec = log.sections.get(name)
            return sec is not None and sec["ended"] and not log.section_problems(name)

        firsts = []
        labels = {n.split(".", 1)[1] for n in log.sections if ev.is_runner_section(n)}
        labels |= {n.split(".", 1)[1] for n in log.sections if ev.is_simd_section(n) and "." in n and
                   n.split(".", 1)[1] in RUNNER_ROWS}
        for label in sorted(labels):
            rname, sname = "runner." + label, "simd." + label
            if rname not in log.sections or sname not in log.sections:
                v, f, why = "INCONCLUSIVE", {}, ["UNREADABLE: no %s section" % (
                    rname if rname not in log.sections else sname)]
            elif not (readable(rname) and readable(sname)):
                v, f, why = "INCONCLUSIVE", {}, ["UNREADABLE: %s" % "; ".join(
                    (log.section_problems(rname) + log.section_problems(sname)) or ["a section did not end"])[:160]]
            else:
                sl = log.sections[sname]["lines"]
                if not any(l.startswith("SCENARIO ") and " mode=live " in l + " " for l in sl):
                    continue
                v, f, why = judge_row(sl, log.sections[rname]["lines"])
            tally.setdefault((group, v), 0)
            tally[group, v] += 1
            if v != "PASS":
                bad.append((group, v, "%s/%s %s: %s" % (card, runname, label, "; ".join(why))))
            if f.get("first_accept") is not None:
                firsts.append(f["first_accept"] + f["lease"])
            if f.get("log_end"):
                tails.append("%s/%s %s %s: %s" % (card, runname, label, f.get("controller"), f.get("tail")))
            g = lambda k: "none" if f.get(k) is None else str(f.get(k))
            print("%s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s" % (
                card, runname, mutant, label, g("controller"), g("scenario"), g("fault"), g("at_tick"),
                g("spawn_tick"), g("first_accept"), g("last_accept"), g("fault_tick"), g("writer_close"), g("expiry"),
                g("complete"), g("after_end"), g("log_end"), g("exit").replace(" ", ","), v))
        amax.append("%s/%s mutant=%s latest_first_accept_plus_lease=%s over %d row(s) with an ACCEPT" % (
            card, runname, mutant, max(firsts) if firsts else "none", len(firsts)))
    print()
    print("== data for T-12 (D2.6's input; not a_max): per run, the latest first ACCEPT tick plus lease_ticks")
    for x in amax:
        print("  " + x)
    print()
    print("== data: rows with a log write still waiting at the end (outcome end)")
    for x in tails:
        print("  " + x)
    print()
    print("== rows not PASS (runs with mutant=none first)")
    for grp in ("mutant=none", "mutant"):
        for g_, v, x in bad:
            if g_ == grp:
                print("  %s %s [%s run]" % (v, x, grp))
    print()
    for grp in ("mutant=none", "mutant"):
        print("e2h: %s runs: rows PASS=%d FAIL=%d INCONCLUSIVE=%d" % (grp, tally.get((grp, "PASS"), 0),
                                                                    tally.get((grp, "FAIL"), 0),
                                                                    tally.get((grp, "INCONCLUSIVE"), 0)))
    vs = [v for (_g, v), n in tally.items() if n]
    print("E2.h=%s (every committed lab and matrix runner row, mutation runs included; E2's own line comes at stop Q2)"
          % ("FAIL" if "FAIL" in vs else "INCONCLUSIVE" if "INCONCLUSIVE" in vs else "PASS"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
