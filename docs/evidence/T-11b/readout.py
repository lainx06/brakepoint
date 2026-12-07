#!/usr/bin/env python3
"""throwaway, not product code (T-11b step 6; plan.md section 6, "The block" (the readout's lines) and section 10
step 6; card A6). The readout of T-11b's block, from the committed copies only (docs/evidence/T-11b/runs/, made by
copy_runs.py and tied to the originals by copy_runs.py --check and readcheck.py) and the committed scenarios under
target/tests/. It gives no verdict on any run (T-12 judges new-form runs): it prints facts and compares them with the
host's recomputation and with the probes' own lines. stdlib only; no network; no AI; reads only, but for the rows'
sections, written to build/t11b/s6/sections/ (a fixed folder, emptied first) for recompute.py to read. Usage
(repository root):
  python3 -I -B docs/evidence/T-11b/readout.py > docs/evidence/T-11b/readout/readout.txt
  (--root DIR reads the same relative paths under DIR: the tries' planted copies; recompute.py and the model are
  always this repository's.)

block    run.txt's qemu_rc, stop_how, serial_sha256 and done_lines; the excerpt's DONE lines; the owner's make target
         (qnx-target.txt's last line and elf_check_failures) and run-block.sh's "block exit" line.
per row  (a-ref1, a-ref2, a-lb, p-5, flood, c-4; plan section 6's table) the row's rc and the runner's EXIT line;
         SCENARIO's sha256 against the committed file's (a difference makes A6 INCONCLUSIVE); SUMMARY; recompute.py's
         lines on the row's simd section (every used d_n and L_k against the model's recomputation;
         RECOMPUTE=SAME|MISMATCH|INCOMPLETE); the REJECT lines by device and reason, kept against reject_total, lost
         and complete; each REJECT line against
         docs/trace-format.md's form (fields, device and reason pairs, tick 0 .. ticks_total, seq 0 where the document
         says so, pid the runner's SPAWN controller_pid).
FLOOD    reject_probe's lines (its od dump) against the flood row's REJECT lines and SUMMARY: reject_total equal to
         the refusals the probe saw (r01-r04 each refused, plus r05's EMSGSIZE count), kept = min(reject_total, 4096),
         the first four records log EMPTY 0, log SIZE 300, lidar SHORT 23, scan SHORT 159 and the rest motor SIZE 11,
         and r06's rejected equal to r05's EMSGSIZE count. FLOOD=SAME|DIFFERS|INCONCLUSIVE.
P5       contract_probe's lines against the p-5 row's REJECT counts by device and reason, each refused case mapped to
         the record docs/trace-format.md gives it (CASES below), and each refusal event the probe printed (c10e*,
         c12e*: type 3, target/include/sim_motor.h's reason codes) against a motor REJECT line of the same tick, seq
         and reason. P5=SAME|DIFFERS|INCONCLUSIVE (information beside A6).
MEM      the flood row's pidin samples of simd (information).
Last line: A6=PASS when every input is present, make target ended exit=0 with no ELF failure, the block ended (block
exit=0, one DONE rc=0 line, done_lines=1), every row's RECOMPUTE=SAME, every REJECT line in the documented form, and
FLOOD=SAME; A6=FAIL (<reasons>) when a row's RECOMPUTE=MISMATCH or FLOOD=DIFFERS (each reason that would make it
INCONCLUSIVE follows, "also: "); A6=INCONCLUSIVE "<reasons>" otherwise. A6 here is
the card's acceptance item for the readout, not a verdict on any run.
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
E = "docs/evidence/T-11b"
RUN = "t11b-20261207T205333Z"
BLK = "24d2dcb3b5467547b7210dd6336b31439c66a2889223195b191a59f88b87cd75-20261207T205333Z"
SECT = os.path.join(REPO, "build", "t11b", "s6", "sections")
ROWS = [("a-ref1", "reference", "fixtures-t11b/b-1d.scn"), ("a-ref2", "reference", "fixtures-t11b/b-2d.scn"),
        ("a-lb", "logblock", "fixtures-t11b/b-1d.scn"), ("p-5", "contract_probe", "fixtures-t11b/b-2d.scn"),
        ("flood", "reject_probe", "fixtures-t11b/b-flood.scn"), ("c-4", "reference", "fixtures/s1.scn")]
REASONS = {"motor": {"SIZE", "MAGIC", "VERSION", "VELOCITY", "SEQ", "EXPIRED", "YAW"}, "log": {"SIZE", "EMPTY"},
           "lidar": {"SHORT"}, "scan": {"SHORT"}}
REJECT = re.compile(r"^REJECT (\d+) pid=(\d+) device=(\w+) reason=(\w+) seq=(\d+) bytes=(\d+)$")
# contract_probe's refused cases (target/tests/contract_probe.c; docs/evidence/T-11/probe-expect.txt) and the REJECT
# record docs/trace-format.md gives each refusal: (case, the probe's result field, its value, device, reason, count
# field or 1). Its other cases make no REJECT: devctl replies, opens, EPERM, ENOTTY, EBADF and accepted writes.
CASES = [("c04", "rc", "EMSGSIZE", "motor", "SIZE", None), ("c05", "rc", "EPROTO", "motor", "VERSION", None),
         ("c06", "rc", "EPROTO", "motor", "VERSION", None), ("c07", "rc", "EINVAL", "motor", "VELOCITY", None),
         ("c08", "rc", "EINVAL", "motor", "YAW", None), ("c09", "rc", "EINVAL", "motor", "YAW", None),
         ("c11", "reason", "4", "motor", "VELOCITY", "einval"), ("c16", "rc", "EMSGSIZE", "scan", "SHORT", None)]
MOTOR_REASON = {"1": "SIZE", "2": "MAGIC", "3": "VERSION", "4": "VELOCITY", "5": "SEQ", "6": "EXPIRED", "7": "YAW"}
FLOOD_FIRST = [("log", "EMPTY", 0), ("log", "SIZE", 300), ("lidar", "SHORT", 23), ("scan", "SHORT", 159)]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def fields(line):
    return dict(w.split("=", 1) for w in line.split()[1:] if "=" in w)


def section(L, begin, end_prefix):
    try:
        i = L.index(begin)
    except ValueError:
        return None
    for j in range(i + 1, len(L)):
        if L[j].startswith(end_prefix):
            return L[i:j + 1]
    return None


def main(argv):
    root = REPO
    if argv[:1] == ["--root"] and len(argv) == 2:
        root = os.path.abspath(argv[1])
    elif argv:
        print("usage: readout.py [--root DIR]")
        return 2
    missing, mismatch, inconclusive = [], [], []
    R = lambda *p: os.path.join(root, *p)
    ins = {"excerpt": R(E, "runs", RUN, "serial-excerpt.txt"), "run": R(E, "runs", RUN, "run.txt"),
           "target": R(E, "runs", "build", "qnx-target.txt"), "log": R(E, "runs", "run-block", BLK + ".log")}
    print("== inputs")
    for k, p in ins.items():
        if os.path.isfile(p):
            print("%s %s sha256 %s" % (k, os.path.relpath(p, root), sha(open(p, "rb").read())))
        else:
            print("%s %s: missing" % (k, os.path.relpath(p, root)))
            missing.append(k)
    if missing:
        print('A6=INCONCLUSIVE "missing input(s): %s"' % " ".join(missing))
        return 0
    ex = open(ins["excerpt"], encoding="latin-1").read().rstrip("\n").split("\n")
    print("excerpt header: %s" % ex[0])
    L = [l.split("\t", 1)[1] for l in ex[1:] if "\t" in l and l.split("\t", 1)[0].isdigit()]
    run = fields("x " + " ".join(l for l in open(ins["run"], encoding="latin-1").read().split("\n")
                                 if re.match(r"^(qemu_rc|stop_how|serial_sha256|serial_bytes|done_lines)=", l)))
    tgt = open(ins["target"], encoding="latin-1").read().rstrip("\n").split("\n")
    lg = open(ins["log"], encoding="latin-1").read().split("\n")

    print("== block")
    done = [l for l in L if l.startswith("=== CRASHLAB DONE")]
    blk = [l for l in lg if l.startswith("run-block: block exit=")]
    print("run.txt: qemu_rc=%s stop_how=%s serial_sha256=%s serial_bytes=%s done_lines=%s" % tuple(
        run.get(k) for k in ("qemu_rc", "stop_how", "serial_sha256", "serial_bytes", "done_lines")))
    print("DONE lines: %r; run-block: %r" % (done, blk))
    print("make target: last line %r, %r" % (tgt[-1:], [l for l in tgt if l.startswith("elf_check_")]))
    if not (tgt[-1:] == ["exit=0"] and "elf_check_failures=0" in tgt):
        inconclusive.append("make target did not end exit=0 with no ELF failure")
    if not (done == ["=== CRASHLAB DONE rc=0"] and blk == ["run-block: block exit=0"] and run.get("done_lines") == "1"
            and run.get("qemu_rc") == "0"):
        inconclusive.append("the block did not end as a whole run")

    if os.path.lexists(SECT):
        shutil.rmtree(SECT)
    os.makedirs(SECT)
    rows = {}
    for lab, ctl, scn in ROWS:
        print("== row %s (%s, %s)" % (lab, ctl, scn))
        end = [l for l in L if l.startswith("=== CRASHLAB END t11b_row %s rc=" % lab)]
        rsec = section(L, "=== CRASHLAB BEGIN runner.%s" % lab, "=== CRASHLAB END runner.%s rc=" % lab) or []
        ssec = section(L, "=== CRASHLAB BEGIN simd.%s" % lab, "=== CRASHLAB END simd.%s rc=" % lab)
        print("row end: %r" % end)
        spawn = [l for l in rsec if l.startswith("SPAWN ")]
        for l in rsec:
            if l.startswith(("EXIT ", "RUN ")):
                print("runner: %s" % l)
        if ssec is None or len(end) != 1 or len(spawn) != 1:
            print("row %s: its simd section, row end or SPAWN line is missing or repeated" % lab)
            inconclusive.append("row %s incomplete" % lab)
            continue
        cpid = fields(spawn[0]).get("controller_pid")
        scen = [l for l in ssec if l.startswith("SCENARIO ")]
        summ = [l for l in ssec if l.startswith("SUMMARY ")]
        fsha = sha(open(R("target", "tests", scn), "rb").read())
        s_sha = fields(scen[0]).get("sha256") if len(scen) == 1 else None
        print("SCENARIO sha256 %s; the committed %s's %s: %s" % (s_sha, scn, fsha, "same" if s_sha == fsha else
                                                                 "DIFFERS"))
        if s_sha != fsha:
            inconclusive.append("row %s: SCENARIO is not the committed file" % lab)
        print("%s" % (summ[0] if len(summ) == 1 else "SUMMARY lines: %d" % len(summ)))
        path = os.path.join(SECT, lab + ".section")
        with open(path, "w", encoding="latin-1") as f:
            f.write("\n".join(ssec) + "\n")
        r = subprocess.run([sys.executable, "-I", "-B", os.path.join(REPO, E, "recompute.py"),
                            R("target", "tests", scn), path], capture_output=True, timeout=600,
                           env={"PATH": "/usr/bin:/bin"})
        out = r.stdout.decode("utf-8", "replace").replace(root + os.sep, "").replace(REPO + os.sep, "")
        rc_line = [l for l in out.split("\n") if l.startswith("RECOMPUTE=")]
        for l in out.rstrip("\n").split("\n"):
            print(l)
        word = rc_line[0][len("RECOMPUTE="):] if len(rc_line) == 1 and r.returncode == 0 else "NONE"
        if word == "MISMATCH":
            mismatch.append("row %s RECOMPUTE=MISMATCH" % lab)
        elif word != "SAME":
            inconclusive.append("row %s RECOMPUTE=%s" % (lab, word))
        sm = fields(summ[0]) if len(summ) == 1 else {}
        sc = fields(scen[0]) if len(scen) == 1 else {}
        total = int(sc["ticks_total"]) if sc.get("ticks_total", "").isdigit() else -1
        rej, bad = [], []
        for l in ssec:
            if l.startswith("REJECT"):
                m = REJECT.match(l)
                if not m:
                    bad.append(l)
                    continue
                t, pid, dev, why, seq, n = m.groups()
                ok = (dev in REASONS and why in REASONS[dev] and 0 <= int(t) <= total and pid == cpid and
                      (seq == "0" if dev != "motor" or why in ("SIZE", "EXPIRED") else True))
                (rej if ok else bad).append((int(t), dev, why, int(n)))
        counts = {}
        for _, dev, why, _ in rej:
            counts[(dev, why)] = counts.get((dev, why), 0) + 1
        print("REJECT kept %d (%s); SUMMARY reject_total=%s lost=%s complete=%s; lines not in the documented form or "
              "not the controller's (pid %s): %d" % (len(rej) + len(bad), ", ".join(
                  "%s %s %d" % (d, w, c) for (d, w), c in sorted(counts.items())) or "none", sm.get("reject_total"),
                  sm.get("lost"), sm.get("complete"), cpid, len(bad)))
        if bad:
            inconclusive.append("row %s: REJECT lines out of form" % lab)
        kept_ok = sm.get("reject_total", "").isdigit() and len(rej) + len(bad) == min(int(sm["reject_total"]), 4096)
        print("kept = min(reject_total, 4096): %s" % ("yes" if kept_ok else "NO"))
        if not kept_ok:
            inconclusive.append("row %s: kept is not min(reject_total, 4096)" % lab)
        rows[lab] = {"rej": rej, "counts": counts, "summ": sm, "lines": [REJECT.match(l).groups() for l in ssec
                                                                         if REJECT.match(l)]}

    probes = {}
    for m in re.finditer(r"(?ms)^=== CRASHLAB DUMP BEGIN out/controller\.(\S+)\.txt (\d+)\n(.*?)^=== CRASHLAB DUMP END "
                         r"out/controller\.\1\.txt\n", "\n".join(L) + "\n"):
        data = bytes.fromhex("".join(m.group(3).split()))
        if len(data) == int(m.group(2)):
            probes[m.group(1)] = data.decode("ascii", "replace").rstrip("\n").split("\n")

    print("== FLOOD (reject_probe's lines against the flood row's records)")
    fl, pl = rows.get("flood"), probes.get("flood")
    if fl is None or pl is None:
        flood = "INCONCLUSIVE"
        print("the flood row's section or the probe's dump is missing")
    else:
        for l in pl:
            print("probe: " + l)
        pr = {l.split()[1]: fields(l) for l in pl if l.startswith("PROBE ")}
        refused = {"r01": "EINVAL", "r02": "EMSGSIZE", "r03": "EMSGSIZE", "r04": "EMSGSIZE"}
        seen = sum(1 for c, e in refused.items() if pr.get(c, {}).get("rc") == e)
        r05 = pr.get("r05", {})
        want = seen + int(r05.get("emsgsize", "-99999"))
        got = int(fl["summ"].get("reject_total", "-1"))
        first = [(d, w, n) for _, d, w, n in fl["rej"][:4]]
        rest = set((d, w, n) for _, d, w, n in fl["rej"][4:])
        p = []
        if got != want:
            p.append("reject_total %d, the probe's refusals %d" % (got, want))
        if first != FLOOD_FIRST:
            p.append("the first four records %r" % first)
        if rest != {("motor", "SIZE", 11)}:
            p.append("the other records %r" % sorted(rest))
        if pr.get("r06", {}).get("rejected") != r05.get("emsgsize"):
            p.append("r06 rejected=%s, r05 emsgsize=%s" % (pr.get("r06", {}).get("rejected"), r05.get("emsgsize")))
        print("the probe's refusals: r01-r04 refused %d of 4, r05 EMSGSIZE %s: %d; SUMMARY reject_total %d; kept %d"
              % (seen, r05.get("emsgsize"), want, got, len(fl["rej"])))
        flood = "SAME" if not p else "DIFFERS"
        for x in p:
            print("differs: " + x)
    print("FLOOD=%s" % flood)
    if flood == "DIFFERS":
        mismatch.append("FLOOD=DIFFERS")
    elif flood != "SAME":
        inconclusive.append("FLOOD=%s" % flood)

    print("== P5 (contract_probe's lines against the p-5 row's records; information beside A6)")
    p5, pp = rows.get("p-5"), probes.get("p-5")
    if p5 is None or pp is None:
        p5w = "INCONCLUSIVE"
    else:
        for l in pp:
            print("probe: " + l)
        pr = {l.split()[1]: fields(l) for l in pp if l.startswith("PROBE ") and len(l.split()) > 1}
        want = {}
        for case, key, val, dev, why, cnt in CASES:
            f = pr.get(case, {})
            if f.get(key) == val:
                n = int(f.get(cnt, "0")) if cnt else 1
                want[(dev, why)] = want.get((dev, why), 0) + n
                print("%s %s=%s -> %s %s x%d" % (case, key, val, dev, why, n))
            else:
                print("%s %s=%s (not %s): no record expected" % (case, key, f.get(key), val))
        print("expected %s; recorded %s" % (sorted(want.items()), sorted(p5["counts"].items())))
        # each refusal event the probe printed (type 3, sim_motor.h's reason codes) against the motor REJECT line of
        # its tick, seq and reason (docs/trace-format.md: a motor REJECT's seq is its event's)
        ev = [fields(l) for l in pp if re.match(r"^PROBE c1[02]e\d+ event3 type=3 ", l)]
        motor = {(t, q, w) for t, _, d, w, q, _ in p5["lines"] if d == "motor"}
        miss = [e for e in ev if (e.get("tick"), e.get("seq"), MOTOR_REASON.get(e.get("reason"))) not in motor]
        print("refusal events printed by the probe: %d; with no motor REJECT of the same tick, seq and reason: %d" %
              (len(ev), len(miss)))
        p5w = "SAME" if want == p5["counts"] and ev and not miss else "DIFFERS"
    print("P5=%s" % p5w)

    print("== MEM (the flood row's pidin samples of simd; information)")
    msec = section(L, "=== CRASHLAB BEGIN t11b_mem flood", "=== CRASHLAB END t11b_mem flood") or []
    for i, l in enumerate(msec):
        if re.match(r"^--- sample \d+ (pidin -p \d+ mem|simd_pid=none)$", l):
            print(l)
            if "mem" in l:
                for x in msec[i + 1:i + 3]:
                    print("    " + x.rstrip())

    if mismatch:
        print("A6=FAIL (%s)" % "; ".join(mismatch + ["also: " + x for x in inconclusive]))
    elif inconclusive:
        print('A6=INCONCLUSIVE "%s"' % "; ".join(inconclusive))
    else:
        print("A6=PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
