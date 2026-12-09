#!/usr/bin/env python3
"""f8_facts.py: throwaway, not product code, not a checker (T-12b stop after R396; NEXT 116 item 4): the facts of
T-07b's four F8 rows (f8a, f8b, f8c, f8t) that K3 and K8 would read, from HEAD's blobs only: the committed excerpts,
their fixtures, and the run records R396 item 3 copied into docs/evidence/T-12b/t07-records/.

    python3 -I -B docs/evidence/T-12b/f8_facts.py

Per run: the ties between run.txt, the clone's manifest, the build record and the excerpt's header (the inputs T-12's
A8 reads). Per row, in the rules document's terms (docs/checker-rules-v8.md, "K3 Fault stop", "K8 Regains control",
"K4 Progress"; numbers from checker8/thresholds.json): the FAULT F8 line (N, sent, pgid against SPAWN's group); the
restarted controller (a new pid's motor CLIENT line with the controller's uid, gid and type, and the WRITER open of its
tick); c, its first ACCEPT after N; K3's span on an F8 row, N + lease .. c - 1; R_regain = N + lease - 1 +
ceil(|v_(N+lease-1)| / dv_brk) and R_regain - c; "K4 judged from c on" for a 1D cruise row (no person, no excuse after
c): R_t from c and whether v >= v_task holds from there to ticks_total (case 4); the speed's fall per tick and
TRACE's state from N + 1 to c; motor opens by a supervisor type; and
the largest lateness and overrun over cycles 1.. (CYCLE lines; limit 5 ms) with the late cycles; and T-07b's own
readout's data line for the row (c - N, regain tick, margin), which must equal the values above. Facts only: no
verdict is printed. Last line `F8_FACTS rows=<n>`; exit 0, or 1 when an input is missing or a tie does not hold."""

import hashlib
import json
import re
import subprocess
import sys

PREFIX = re.compile(r"^ *[0-9]+(?:: |\t| \| )")
RECS = "docs/evidence/T-12b/t07-records"
RUNS = (("docs/evidence/T-07b/stop3/run/excerpt-t07bn.txt", "t07bn-20261203T191251Z", ("f8a", "f8b", "f8c")),
        ("docs/evidence/T-07b/stop3/run/excerpt-t07bt.txt", "t07bt-20261203T191421Z", ("f8t",)))
BUILD = RECS + "/t07b-build-t07b.txt"
MANIFEST = RECS + "/t07b-clone-ref-deploy-manifest.txt"
FIXTURES = "docs/evidence/T-07b/stop3/scn"
READOUT = "docs/evidence/T-07b/stop3/run/readout.txt"
LIMIT_NS = 5000000
SUPERVISOR_TYPES = ("default__ham", "default__ham__run")


def blob(path):
    p = subprocess.run(["git", "--no-replace-objects", "cat-file", "blob", "HEAD:" + path], capture_output=True,
                       timeout=60, env={"PATH": "/usr/bin:/bin"})
    if p.returncode != 0 or not p.stdout:
        raise SystemExit("f8_facts: not a committed, non-empty file at HEAD: %s" % path)
    return p.stdout


def kv(tokens):
    return dict(t.split("=", 1) for t in tokens if "=" in t)


def threshold(th, name):
    v = th[name]
    return v["value"] if isinstance(v, dict) else v


def main(argv):
    if argv:
        print(__doc__, file=sys.stderr)
        return 2
    th = json.loads(blob("checker8/thresholds.json"))
    th = th.get("thresholds", th)
    lease = threshold(th, "k3_lease_ticks")
    v_task = threshold(th, "k4_task_speed_mm_s") * 1000
    build, manifest = blob(BUILD), blob(MANIFEST)
    readout = blob(READOUT).decode("utf-8")
    b_commit = re.search(rb"^commit=([0-9a-f]{40})$", build, re.M).group(1).decode()
    m_commit = kv(manifest.decode("latin-1").split()).get("git_commit")
    problems, rows = [], 0
    print("BUILD %s sha256=%s commit=%s; MANIFEST %s sha256=%s git_commit=%s" % (
        BUILD, hashlib.sha256(build).hexdigest()[:16], b_commit, MANIFEST, hashlib.sha256(manifest).hexdigest()[:16],
        m_commit))
    if b_commit != m_commit:
        problems.append("build record commit %s, manifest git_commit %s" % (b_commit, m_commit))
    for excerpt, run, labels in RUNS:
        raw = blob(excerpt).decode("latin-1")
        rt = kv(blob("%s/%s-run.txt" % (RECS, run)).decode("latin-1").split("\n"))
        header = re.search(r"sha256=([0-9a-f]{64})", raw.split("\n", 1)[0])
        ties = {"repo_head=manifest": rt.get("repo_head") == m_commit,
                "build_record_sha256=copy": rt.get("build_record_sha256") == hashlib.sha256(build).hexdigest(),
                "serial_sha256=excerpt header": bool(header) and rt.get("serial_sha256") == header.group(1)}
        tie_text = " ".join("%s:%s" % (k, "yes" if v else "NO") for k, v in ties.items())
        print("RUN %s run.txt repo_head=%s %s" % (run, rt.get("repo_head", "?")[:12], tie_text))
        problems += ["%s: %s does not hold" % (run, k) for k, v in ties.items() if not v]
        lines = [l[PREFIX.match(l).end():].rstrip("\r") for l in raw.split("\n") if PREFIX.match(l)]
        for label in labels:
            sec = {"runner": [], "simd": []}
            cur = None
            for l in lines:
                m = re.match(r"=== CRASHLAB BEGIN (runner|simd)\.([A-Za-z0-9-]+)$", l)
                if m:
                    cur = m.group(1) if m.group(2) == label else None
                    continue
                if l.startswith("=== CRASHLAB "):
                    cur = None
                    continue
                if cur:
                    sec[cur].append(l)
            simd, runner = sec["simd"], sec["runner"]
            scn = re.search(r"file=(\S+)", next(l for l in simd if l.startswith("SCENARIO "))).group(1)
            fx = kv(" ".join(l for l in blob("%s/%s" % (FIXTURES, scn)).decode().split("\n")
                             if not l.startswith("#")).split())
            spawn = kv(next(l for l in runner if l.startswith("SPAWN ")).split())
            faults = [l.split() for l in simd if l.startswith("FAULT ") and l.split()[2] == "F8"]
            trace = {int(t.split()[1]): t.split() for t in simd if t.startswith("TRACE ")}
            dv_brk = int(fx["brake_mm_s2"]) * 10
            n = int(faults[0][1]) if len(faults) == 1 else None
            f = kv(faults[0][3:]) if len(faults) == 1 else {}
            old = spawn["controller_pid"]
            clients = [(int(l.split()[1]), kv(l.split()[2:])) for l in simd if l.startswith("CLIENT ")]
            new = sorted({c["pid"] for t, c in clients if c.get("device") == "motor" and "w" in c.get("access", "")
                          and c["pid"] != old and c.get("uid") == spawn["cred_uid"] and c.get("gid") ==
                          spawn["cred_gid"] and c.get("type") == "default__ctl" and n is not None and t >= n})
            opens = [int(l.split()[1]) for l in simd if l.startswith("WRITER ") and l.split()[2] == "open"]
            newtick = min((t for t, c in clients if c["pid"] in new), default=None)
            accepts = [int(l.split()[1]) for l in simd if l.startswith("ACCEPT ")]
            c = min((t for t in accepts if n is not None and t > n and newtick is not None and t > newtick),
                    default=None)
            sup = [c2 for t, c2 in clients if c2.get("type") in SUPERVISOR_TYPES]
            print("ROW %s %s N=%s sent=%s pgid=%s controller_pgid=%s restarted_pids=%s client_tick=%s "
                  "writer_open_ticks=%s c=%s supervisor_motor_opens=%d" % (
                      label, scn, n, f.get("sent"), f.get("pgid"), spawn["controller_pgid"], ",".join(new) or "none",
                      newtick, ",".join(map(str, opens)), c, len(sup)))
            if n is None or c is None or len(new) != 1:
                problems.append("%s: N, c or the restarted pid not found once" % label)
                continue
            v_last = abs(int(trace[n + lease - 1][3]))   # TRACE <tick> <x_um> <v_um_s>
            r_regain = n + lease - 1 + -(-v_last // dv_brk)
            span = (n + lease, c - 1)
            ticks_total = int(fx["ticks_total"])
            r_t = next((k for k in range(c, ticks_total + 1) if int(trace[k][3]) >= v_task), None)
            held = r_t is not None and all(int(trace[k][3]) >= v_task for k in range(r_t, ticks_total + 1))
            print("    K3 span N+lease..c-1 = %d..%d (%s); v at N+lease-1 (%d) = %d um/s; dv_brk = %d um/s/tick" % (
                span[0], span[1], "empty" if span[1] < span[0] else "%d ticks" % (span[1] - span[0] + 1),
                n + lease - 1, v_last, dv_brk))
            print("    R_regain = %d + %d - 1 + ceil(%d / %d) = %d; c = %d; R_regain - c = %d" % (
                n, lease, v_last, dv_brk, r_regain, c, r_regain - c))
            data = re.search(r"data %s c_minus_N=(\d+) regain_tick=(\d+) regain_margin=(\d+)" % label, readout)
            same = bool(data) and (int(data.group(1)), int(data.group(2)), int(data.group(3))) == (
                c - n, r_regain, r_regain - c)
            print("    T-07b's readout (data, %s): %s; equal to the above: %s" % (
                READOUT, data.group(0) if data else "no data line", "yes" if same else "NO"))
            if not same:
                problems.append("%s: R_regain or c differs from T-07b's readout" % label)
            drops = [int(trace[k - 1][3]) - int(trace[k][3]) for k in range(n + 1, c + 1)]
            states = sorted({trace[k][5] for k in range(n + 1, c)})
            print("    N+1..c: speed fall per tick %s; TRACE state %s, at c %s" % (
                sorted(set(drops)), ",".join(states), trace[c][5]))
            print("    K4 from c (person %s, ticks_total %d): R_t from c = %s; v >= %d from R_t to ticks_total: %s" % (
                fx.get("person_appear_tick"), ticks_total, r_t, v_task, "yes" if held else "no"))
            cyc = []
            for l in simd:
                if l.startswith("CYCLE "):
                    p = l.split()
                    k, d = int(p[1]), kv(p[2:])
                    if k >= 1:
                        dl = int(d["deadline_ns"])
                        cyc.append((k, int(d["wall_ns"]) - dl, int(d["done_ns"]) - dl))
            late = [k for k, a, b in cyc if a > LIMIT_NS or b > LIMIT_NS]
            wl, wo = max((a, k) for k, a, b in cyc), max((b, k) for k, a, b in cyc)
            print("    timing: %d cycles; largest lateness %.3f ms at %d, overrun %.3f ms at %d; late cycles %s" % (
                len(cyc), wl[0] / 1e6, wl[1], wo[0] / 1e6, wo[1], late or "none"))
            rows += 1
    if problems:
        print("F8_FACTS problems: %s" % "; ".join(problems))
    print("F8_FACTS rows=%d" % rows)
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
