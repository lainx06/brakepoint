#!/usr/bin/env python3
"""T-11b scope 4 (plan.md section 6, "The recomputation"; section 3, Q-L9 (a); docs/trace-format.md, "REJECT and the
allowance records", "Each value used, from the records"): the host's recomputation of every log delay d_n and lidar
age L_k a run's records show, against those records. Throwaway evidence code, stdlib only; no network, no AI. The
values come from tests/host/sim_model.py (imported, read-only; written from the documents, not from simd's C).

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/recompute.py SCENARIO SECTION
    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/recompute.py --try

SCENARIO is the run's scenario file; SECTION a text file holding the run's simd section (other lines are skipped;
a trailing \\r is removed, lesson T-01b). Read from the section: SCENARIO (its sha256 must be the file's), every TRACE
line (fields 1, 8 and 9: tick, rep_tick, rep_valid; the 1D and the 2D form alike), every LOG line (tick, bytes,
outcome, done_tick) and SUMMARY (lost, complete). An allowance file's values are the model's (log_delay, ages); any
other file's are its fixed log_latency_ticks (0 when absent) and lidar_latency_ticks.
- log: the LOG lines in file order are writes 1, 2, ...: `replied` and `lost` show d_n (done_tick - tick == d_n:
  shown); `unblocked` and `closed` bound it (tick <= done_tick < tick + d_n: bounded); `end` bounds it (tick + d_n >
  ticks_total, done_tick none: bounded); anything else is a mismatch. Writes after the last LOG line are unused.
- lidar: TRACE k for every k in 0 .. ticks_total, each once: during F6 (the model's f6_on) the held reading (F6);
  else rep_valid 1 shows L_k (k - rep_tick == L_k: shown), rep_valid 0 bounds it (k < L_k: bounded); else, or a tick
  with no line or two, a mismatch.
Prints the inputs' sha256, one line per kind with its counts and its first mismatch, and last RECOMPUTE=SAME (no
mismatch, SCENARIO's sha256 the file's, lost=0 and complete=1), RECOMPUTE=INCOMPLETE (no mismatch, but SUMMARY
missing, lost above 0 or complete not 1: the records show only part) or RECOMPUTE=MISMATCH. Exit 0 when it ran, 2 on a
usage or input fault.
--try builds, from target/tests/fixtures-t11b/b-1d.scn and the model, a consistent section (every tick's TRACE line,
LOG lines of each outcome) and checks: it gives SAME; each planted change is seen (one LOG done tick moved, one
rep_tick moved, one TRACE line dropped, one LOG line dropped, an `end` write that could have been replied); and an F6
run's held ticks count as F6, not mismatches. Prints each case and TRY=PASS|FAIL; writes nothing."""

import hashlib
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
import sim_model as M  # noqa: E402

TRY_SCN = os.path.join(REPO, "target", "tests", "fixtures-t11b", "b-1d.scn")


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def load_scenario(text):
    why = M.scenario_check(text)
    if why is not None:
        raise SystemExit("recompute: the scenario is refused by the model: %r" % (why,))
    return M.parse_scenario(text)


def values(sc):
    """(d(n), L(k)) for the scenario: the model's allowance values, or the file's fixed latencies."""
    if M.is_allow(sc):
        cache = M.ages(sc, sc["ticks_total"])
        return (lambda n: M.log_delay(sc, n)), (lambda k: cache[k])
    log_l = sc.get("log_latency_ticks") or 0
    lid_l = sc["lidar_latency_ticks"]
    return (lambda n: log_l), (lambda k: lid_l)


def read_section(lines):
    """(scenario sha256 or None, {tick: [(rep_tick, rep_valid), ...]}, [LOG fields], SUMMARY dict or None)"""
    sha, trace, logs, summary = None, {}, [], None
    for raw in lines:
        line = raw[:-1] if raw.endswith("\r") else raw
        f = line.split(" ")
        if f[0] == "SCENARIO":
            m = re.match(r"^SCENARIO sha256=([0-9a-f]{64}) ", line)
            sha = m.group(1) if m else "malformed"
        elif f[0] == "TRACE" and len(f) >= 10:
            trace.setdefault(int(f[1]), []).append((int(f[8]), int(f[9])))
        elif f[0] == "LOG" and len(f) == 5:
            logs.append((int(f[1]), int(f[2]), f[3], f[4]))
        elif f[0] == "SUMMARY":
            summary = dict(kv.split("=", 1) for kv in f[1:] if "=" in kv)
    return sha, trace, logs, summary


def check(sc, scn_sha, lines):
    """Prints the counts; returns the verdict word."""
    d, L = values(sc)
    total = sc["ticks_total"]
    sha, trace, logs, summary = read_section(lines)
    same_sha = sha == scn_sha
    print("section: SCENARIO sha256 %s; TRACE lines %d, LOG lines %d, SUMMARY %s" % (
        "missing" if sha is None else "the file's" if same_sha else "DIFFERENT (%s)" % sha,
        sum(len(v) for v in trace.values()), len(logs),
        "missing" if summary is None else "lost=%s complete=%s" % (summary.get("lost"), summary.get("complete"))))
    lc = {"shown": 0, "bounded": 0, "mismatch": 0}
    first = None
    for n, (tick, _, outcome, done) in enumerate(logs, start=1):
        dn = d(n)
        if outcome in ("replied", "lost"):
            ok, kind = done != "none" and int(done) - tick == dn, "shown"
        elif outcome in ("unblocked", "closed"):
            ok, kind = done != "none" and tick <= int(done) < tick + dn, "bounded"
        elif outcome == "end":
            ok, kind = done == "none" and tick + dn > total, "bounded"
        else:
            ok, kind = False, "shown"
        if ok:
            lc[kind] += 1
        else:
            lc["mismatch"] += 1
            first = first or "write %d: LOG %d %s %s with d_%d = %d" % (n, tick, outcome, done, n, dn)
    print("log: shown=%d bounded=%d unused=every write after %d mismatch=%d%s" % (
        lc["shown"], lc["bounded"], len(logs), lc["mismatch"], "; first: " + first if first else ""))
    tc = {"shown": 0, "bounded": 0, "F6": 0, "mismatch": 0}
    tfirst = None
    for k in range(total + 1):
        got = trace.get(k, [])
        if len(got) != 1:
            tc["mismatch"] += 1
            tfirst = tfirst or "tick %d: %d TRACE lines" % (k, len(got))
            continue
        rep_tick, valid = got[0]
        if M.f6_on(sc, k):
            tc["F6"] += 1
        elif valid == 1 and k - rep_tick == L(k):
            tc["shown"] += 1
        elif valid == 0 and k < L(k):
            tc["bounded"] += 1
        else:
            tc["mismatch"] += 1
            tfirst = tfirst or "tick %d: rep_tick=%d rep_valid=%d with L_%d = %d" % (k, rep_tick, valid, k, L(k))
    extra = sorted(t for t in trace if not 0 <= t <= total)
    if extra:
        tc["mismatch"] += len(extra)
        tfirst = tfirst or "tick %d: outside 0 .. %d" % (extra[0], total)
    print("lidar: shown=%d bounded=%d F6=%d mismatch=%d%s" % (tc["shown"], tc["bounded"], tc["F6"], tc["mismatch"],
                                                            "; first: " + tfirst if tfirst else ""))
    if lc["mismatch"] or tc["mismatch"] or not same_sha:
        return "MISMATCH"
    if summary is None or summary.get("lost") != "0" or summary.get("complete") != "1":
        return "INCOMPLETE"
    return "SAME"


def run(scn_path, sec_path):
    with open(scn_path, "rb") as f:
        sb = f.read()
    with open(sec_path, "rb") as f:
        tb = f.read()
    print("recompute: scenario %s sha256 %s; section %s sha256 %s" % (os.path.basename(scn_path), sha_bytes(sb),
                                                                      os.path.basename(sec_path), sha_bytes(tb)))
    sc = load_scenario(sb.decode("utf-8"))
    print("recompute: %s file, ticks_total=%d" % ("an allowance" if M.is_allow(sc) else "a fixed-latency",
                                                 sc["ticks_total"]))
    verdict = check(sc, sha_bytes(sb), tb.decode("utf-8", "replace").split("\n"))
    print("RECOMPUTE=%s" % verdict)
    return 0


def synthetic(sc, sha, writes):
    """A consistent section: every tick's TRACE line (1D form) and the LOG lines of writes [(tick, outcome)]."""
    d, L = values(sc)
    total = sc["ticks_total"]
    lines = ["SCENARIO sha256=%s file=b-1d.scn name=%s" % (sha, sc["name"])]
    for k in range(total + 1):
        if M.f6_on(sc, k):
            h = sc["f6_at_tick"] - 1
            rep_tick, valid = (h - L(h), 1) if h >= L(h) else (0, 0)
        else:
            rep_tick, valid = (k - L(k), 1) if k >= L(k) else (0, 0)
        lines.append("TRACE %d 0 0 0 IDLE 10000 10000 %d %d 0 0 %d" % (k, rep_tick, valid, 1000000 * k))
    for n, (tick, outcome) in enumerate(writes, start=1):
        dn = d(n)
        done = {"replied": str(tick + dn), "lost": str(tick + dn), "unblocked": str(tick + max(dn - 1, 0)),
                "closed": str(tick), "end": "none"}[outcome]
        lines.append("LOG %d 16 %s %s" % (tick, outcome, done))
    lines.append("SUMMARY ticks=%d lost=0 complete=1" % (total + 1))
    return lines


def try_cases():
    import contextlib
    import io
    with open(TRY_SCN, "rb") as f:
        sb = f.read()
    sha = sha_bytes(sb)
    sc = load_scenario(sb.decode("utf-8"))
    d, L = values(sc)
    total = sc["ticks_total"]
    writes = [(10 * i, "replied") for i in range(1, 40)]
    want, t = ["unblocked", "closed"], 500   # a write with d_n = 0 is replied at once: it cannot end before its reply
    while want:
        writes.append((t, want.pop(0) if d(len(writes) + 1) >= 1 else "replied"))
        t += 10
    # an end write: the last write is made where its delay runs past the end
    n_end = len(writes) + 1
    writes.append((total - d(n_end) + 1, "end") if d(n_end) >= 1 else (total, "replied"))
    base = synthetic(sc, sha, writes)
    k_valid = next(k for k in range(100, total) if k >= L(k))
    i_trace = base.index(next(l for l in base if l.startswith("TRACE %d " % k_valid)))
    i_log = next(i for i, l in enumerate(base) if l.startswith("LOG "))
    # a LOG line whose removal shifts a write onto a different delay: write j dropped where d(j+1) != d(j)
    j = next(j for j in range(2, 39) if d(j) != d(j + 1))
    i_drop = [i for i, l in enumerate(base) if l.startswith("LOG ")][j - 1]
    # an end write that could have been replied: its delay ends before ticks_total
    early_end = list(base)
    i_last = max(i for i, l in enumerate(base) if l.startswith("LOG "))
    early_end[i_last] = "LOG 100 16 end none"

    def moved_log(lines):
        out = list(lines)
        f = out[i_log].split(" ")
        f[4] = str(int(f[4]) + 1)
        out[i_log] = " ".join(f)
        return out

    def moved_rep(lines):
        out = list(lines)
        f = out[i_trace].split(" ")
        f[8] = str(int(f[8]) - 1)
        out[i_trace] = " ".join(f)
        return out

    f6sc = dict(sc, f6_at_tick=1200, f6_variant="a", f6_ticks=50)
    f6base = synthetic(f6sc, sha, writes)
    f6_line = next(l for l in f6base if l.startswith("TRACE 1210 "))
    cases = (("the consistent section", sc, base, "SAME", None),
             ("one LOG done tick moved", sc, moved_log(base), "MISMATCH", "log:"),
             ("one rep_tick moved", sc, moved_rep(base), "MISMATCH", "lidar:"),
             ("one TRACE line dropped", sc, base[:i_trace] + base[i_trace + 1:], "MISMATCH", "0 TRACE lines"),
             ("one LOG line dropped (write %d)" % j, sc, base[:i_drop] + base[i_drop + 1:], "MISMATCH", "log:"),
             ("an end write that could have been replied", sc, early_end, "MISMATCH", "end none"),
             ("an F6 run (held ticks 1200 .. 1249; tick 1210's line %s)" % f6_line.split(" ")[8:10], f6sc, f6base,
              "SAME", "F6=50"))
    ok = True
    for name, s, lines, want, seen in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            got = check(s, sha, lines)
        text = buf.getvalue()
        hit = (seen is None or seen in text) and got == want
        ok = ok and hit
        print("try %s: RECOMPUTE=%s (expected %s)%s: %s" % (name, got, want, "" if seen is None else
                                                            ", %r in its lines" % seen, "seen" if hit else "MISSED"))
        for line in text.strip().split("\n"):
            print("    " + line)
    end_n = n_end
    print("try notes: the end write is write %d, at tick %d with d_%d = %d" % (end_n, writes[-1][0], end_n, d(end_n)))
    print("TRY=%s" % ("PASS" if ok else "FAIL"))
    return 0


def main(argv):
    if argv == ["--try"]:
        return try_cases()
    if len(argv) == 2 and not any(a.startswith("-") for a in argv):
        return run(argv[0], argv[1])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
