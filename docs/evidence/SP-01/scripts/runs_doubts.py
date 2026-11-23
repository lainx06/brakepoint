#!/usr/bin/env python3
"""SP-01 stop 2, read only: every committed run folder against two lab fixes and the plant-timing measures.

Usage (repository root): python3 -I -B docs/evidence/SP-01/scripts/runs_doubts.py

For the spec's sections 4 and 5 (docs/spec-v1.md). Reads committed files only, writes nothing, starts no QEMU, no
network, no AI. Stdlib only. git runs by its absolute path with every GIT_* variable removed and
--no-replace-objects, read commands only.

Per committed run folder (every tree `git ls-tree -d HEAD docs/evidence/<card>/runs/` lists, sorted; files are read
from HEAD's blobs, never the working tree):
- the manifest's git_commit (deploy-manifest.txt), and whether it descends from
  e61bfbd (T-03b R97: the uid drop fixed, controllers run as uid 1000) and
  d5aceed (T-04b R141: the F-3 fix, no inherited descriptor reaches the controller);
- whether host/a6_check.py at HEAD lists it in PRE_R141_I1_RUNS or MATRIX_V4_RUNS;
- result.txt's status line;
- per simd section with TRACE lines: STALL lines, and the two lateness measures of
  docs/evidence/S-01/timing-records.md:59-71 over cycles 1..ticks_total:
  m1 = wall_k - wall_(k-1) - 10 ms (the documented measure, a6's walls());
  m2 = wall_k - d_k, with d_k rebuilt by simd's own rule (target/include/sim_core.h sim_next_deadline:
       d_1 = wall_0 + 10 ms; d_(k+1) = d_k + 10 ms if that is after wall_k, else wall_k + 10 ms);
  and the largest 10-cycle window wall_(k+10) - wall_k.
For R227's four rows it also prints the cycles over 5 ms by each measure and the ticks each rule's window starts at
(K2: r, the first tick with rep_valid=1 and range_rep_mm < 10000; K3: the FAULT F2/F3 tick; K4: the first tick with
v >= 2000000 um/s), so the spec can say where a late cycle sits.
"""

import os
import re
import subprocess
import sys

GIT = "/usr/bin/git"
FIX_UID = "e61bfbd"      # T-03b R97 #1
FIX_FD = "d5aceed"       # T-04b R141 (F-3)
TICK_NS = 10000000
LIMIT_LATE = 5000000     # host/a6_check.py:185 (frozen)
LIMIT_WIN = 105000000    # host/a6_check.py:186 (frozen)
R227 = (("matrix-ai-patch-1-20261117T224649Z", "M1"), ("lab-20261114T041215Z", "C5"),
        ("lab-20261116T155030Z", "C6"), ("lab-20261119T173829Z", "C9"))


def git(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null", GIT_OPTIONAL_LOCKS="0")
    p = subprocess.run([GIT, "--no-replace-objects"] + list(args), stdin=subprocess.DEVNULL, capture_output=True,
                       env=env, timeout=120)
    return p.returncode, p.stdout.decode("utf-8", "replace").strip()


def descends(fix, commit):
    rc, _ = git("merge-base", "--is-ancestor", fix, commit)
    return {0: "yes", 1: "no"}.get(rc, "error")


def blob(path):
    """The text of HEAD's blob at `path`, or None."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null", GIT_OPTIONAL_LOCKS="0")
    p = subprocess.run([GIT, "--no-replace-objects", "cat-file", "blob", "HEAD:" + path], stdin=subprocess.DEVNULL,
                       capture_output=True, env=env, timeout=120)
    return p.stdout.decode("utf-8", "replace") if p.returncode == 0 else None


def a6_list(name):
    text = blob("host/a6_check.py")
    m = re.search(r"^%s = frozenset\(\((.*?)\)\)" % name, text, re.S | re.M)
    return set(re.findall(r'"([^"]+)"', m.group(1))) if m else None


def sections(text):
    """{label: [lines]} of every simd.<label> section, CRLF stripped (CLAUDE.md T-01b lesson)."""
    out, cur = {}, None
    if True:
        for raw in text.split("\n"):
            line = raw.rstrip("\r")
            m = re.match(r"^=== CRASHLAB BEGIN simd\.(\S+)$", line)
            if m:
                cur = m.group(1)
                out[cur] = []
                continue
            if line.startswith("=== CRASHLAB END "):
                cur = None
                continue
            if cur is not None:
                out[cur].append(line)
    return out


def runner_fault(text, label):
    text = text.replace("\r", "")
    m = re.search(r"^=== CRASHLAB BEGIN runner\.%s\n(.*?)^=== CRASHLAB END" % re.escape(label), text, re.S | re.M)
    if not m:
        return "none"
    run = re.search(r"^RUN .*?\bfault=(\S+)", m.group(1), re.M)
    return run.group(1) if run else "none"


def measures(lines):
    trace = [l.split() for l in lines if l.startswith("TRACE ")]
    walls = [int(t[-1]) for t in trace]
    if len(walls) < 2:
        return None
    m1 = [(walls[k] - walls[k - 1] - TICK_NS, k) for k in range(1, len(walls))]
    d, m2 = walls[0] + TICK_NS, []
    for k in range(1, len(walls)):
        m2.append((walls[k] - d, k))
        nxt = d + TICK_NS
        d = nxt if nxt > walls[k] else walls[k] + TICK_NS
    win = [(walls[k + 10] - walls[k], k) for k in range(len(walls) - 10)]
    stall = sum(1 for l in lines if l.startswith("STALL "))
    return {"trace": trace, "m1": m1, "m2": m2, "win": win, "stall": stall, "lines": lines}


def fmt_ms(ns):
    return "%.3f" % (ns / 1e6)


def main():
    if blob("host/a6_check.py") is None:
        print("runs_doubts: run from inside the repository")
        return 2
    pre, v4 = a6_list("PRE_R141_I1_RUNS"), a6_list("MATRIX_V4_RUNS")
    rc, head = git("rev-parse", "HEAD")
    print("runs_doubts: HEAD=%s fix_uid=%s fix_fd=%s" % (head, FIX_UID, FIX_FD))
    print("runs_doubts: PRE_R141_I1_RUNS=%d MATRIX_V4_RUNS=%d (host/a6_check.py at HEAD)" % (len(pre), len(v4)))
    rc, tops = git("ls-tree", "-d", "--name-only", "HEAD", "docs/evidence/")
    folders = []
    for card_dir in tops.split("\n"):
        rc, runs = git("ls-tree", "-d", "--name-only", "HEAD", card_dir + "/runs/")
        folders += [r for r in runs.split("\n") if r] if rc == 0 else []
    folders.sort()
    print("runs_doubts: run folders=%d" % len(folders))
    print()
    print("card run kind status commit uid_fix fd_fix a6_list sections over5_m1 over5_m2 overwin stall_lines "
          "max_m1_ms max_m2_ms max_win_ms")
    counts = {}
    detail = {}
    for path in folders:
        card, run = path.split("/")[2], path.split("/")[4]
        kind = run.split("-")[0]
        man = blob(path + "/deploy-manifest.txt")
        commit = "none"
        if man is not None:
            m = re.search(r"^git_commit=([0-9a-f]{40})$", man, re.M)
            commit = m.group(1) if m else "none"
        res = blob(path + "/result.txt")
        status = "none"
        if res is not None:
            m = re.search(r"^status=(\S+)", res, re.M)
            status = m.group(1) if m else "none"
        uid = descends(FIX_UID, commit) if commit != "none" else "none"
        fd = descends(FIX_FD, commit) if commit != "none" else "none"
        lists = ",".join(n for n, s in (("PRE_R141_I1", pre), ("MATRIX_V4", v4)) if run in s) or "-"
        serial = blob(path + "/serial.log")
        secs = sections(serial) if serial is not None else {}
        o1 = o2 = ow = st = n = 0
        mx1 = mx2 = mxw = None
        for label, lines in secs.items():
            ms = measures(lines)
            if ms is None:
                continue
            n += 1
            a, b, w = max(ms["m1"]), max(ms["m2"]), max(ms["win"]) if ms["win"] else (0, 0)
            o1 += a[0] > LIMIT_LATE
            o2 += b[0] > LIMIT_LATE
            ow += w[0] > LIMIT_WIN
            st += ms["stall"]
            mx1 = a[0] if mx1 is None else max(mx1, a[0])
            mx2 = b[0] if mx2 is None else max(mx2, b[0])
            mxw = w[0] if mxw is None else max(mxw, w[0])
            if (run, label) in R227:
                detail[run, label] = (ms, runner_fault(serial, label))
        print("%s %s %s %s %s %s %s %s %d %d %d %d %d %s %s %s" % (
            card, run, kind, status, commit[:7], uid, fd, lists, n, o1, o2, ow, st,
            fmt_ms(mx1) if mx1 is not None else "-", fmt_ms(mx2) if mx2 is not None else "-",
            fmt_ms(mxw) if mxw is not None else "-"))
        key = (kind, uid, fd)
        c = counts.setdefault(key, [0, 0, 0, 0])
        c[0] += 1
        c[1] += n
        c[2] += o1
        c[3] += o2
    print()
    print("== totals by kind, uid_fix, fd_fix: folders, simd sections, sections over 5 ms (m1), over 5 ms (m2)")
    for key in sorted(counts):
        print("%s uid_fix=%s fd_fix=%s folders=%d sections=%d over5_m1=%d over5_m2=%d" % (key + tuple(counts[key])))
    print()
    print("== R227's four rows")
    for run, label in R227:
        if (run, label) not in detail:
            print("%s %s: NOT FOUND" % (run, label))
            continue
        ms, fault = detail[run, label]
        trace = ms["trace"]
        ticks = len(trace) - 1
        r = next((int(t[1]) for t in trace if t[9] == "1" and int(t[7]) < 10000), None)
        k4 = next((int(t[1]) for t in trace if int(t[3]) >= 2000000), None)
        faults = [l for l in ms["lines"] if l.startswith("FAULT ")]
        contact = [l for l in ms["lines"] if l.startswith("CONTACT ")]
        print("%s %s: ticks_total=%d runner_fault=%s stall_lines=%d K2_r=%s K4_first_task_speed=%s" % (
            run, label, ticks, fault, ms["stall"], r, k4))
        print("  FAULT lines: %s; CONTACT lines: %d" % (" | ".join(faults) or "none", len(contact)))
        for name in ("m1", "m2"):
            over = [(k, v) for v, k in ms[name] if v > LIMIT_LATE]
            print("  %s over 5 ms: %d cycle(s): %s" % (name, len(over), " ".join(
                "%d:%s" % (k, fmt_ms(v)) for k, v in over[:20]) or "-"))
        wover = [(k, v) for v, k in ms["win"] if v > LIMIT_WIN]
        print("  10-cycle windows over 105 ms: %d, starting at cycles %s" % (len(wover), " ".join(
            "%d:%s" % (k, fmt_ms(v)) for k, v in wover[:20]) or "-"))
        a, b = max(ms["m1"]), max(ms["m2"])
        print("  largest m1 %s ms at cycle %d; largest m2 %s ms at cycle %d; largest window %s ms" % (
            fmt_ms(a[0]), a[1], fmt_ms(b[0]), b[1], fmt_ms(max(ms["win"])[0])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
