#!/usr/bin/env python3
"""Build the T-01 features table (docs/evidence/T-01/features.md) from one features run's evidence folder.

Reads, from the run folder: serial.log (condensed, R22), result.txt, dumps.txt, deploy-manifest.txt and
deploy-manifest.sha256. Each check runs between "=== CRASHLAB BEGIN <prog>" and "=== CRASHLAB END <prog> rc=N" and
prints one line "FEATURE <id> <PASS|FAIL|NOT_AVAILABLE> reason=<word> key=value ..." (target/include/fc_common.h).

A row is INCONCLUSIVE (never PASS) when its evidence is missing or inconsistent:
  - the run is not status=COMPLETE, or dumps.txt is not overall=OK (the binaries that ran are not the manifest's);
  - the program's BEGIN/END section is missing, or has no FEATURE line, or more than one;
  - the FEATURE id is not the one expected for that program;
  - the END exit code disagrees with the verdict (PASS 0, FAIL 1, NOT_AVAILABLE 3).
Every row names the image that produced it (profile + manifest SHA-256, ruling R8) and its run folder.

Usage: features_table.py RUN_DIR [--pending ID:TEXT ...]
Prints Markdown to stdout. Exit 0 if every expected check has a PASS/FAIL/NOT_AVAILABLE row; 3 if any row is
INCONCLUSIVE; 1 on bad arguments or unreadable input.
"""

import argparse
import os
import re
import sys

DOCS = "https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/"
# (program, feature id, title, doc pages relied on)
CHECKS = [
    ("fc_resmgr", "resmgr", "Resource manager framework (resmgr_attach, iofunc defaults)",
     ["r/resmgr_attach.html"]),
    ("fc_msgpass", "msgpass", "Message passing (MsgSend/MsgReceive/MsgReply) and pulses",
     ["c/channelcreate.html", "m/msgsendpulse.html"]),
    ("fc_prio", "prio_inherit", "Priority inheritance default; _NTO_CHF_FIXED_PRIORITY turns it off",
     ["c/channelcreate.html", "s/schedget.html", "s/sched_param.html"]),
    ("fc_disconnect", "disconnect", "Disconnect notification when a client is killed (SIGKILL)",
     ["c/channelcreate.html", "t/timertimeout.html", "r/resmgr_attach.html"]),
    ("fc_procdeath", "procmgr_death", "procmgr_event_notify for process death",
     ["p/procmgr_event_notify.html", "m/msgregisterevent.html"]),
    ("fc_sigstop", "sigstop", "SIGSTOP / SIGCONT on a target process",
     ["w/waitpid.html"]),
    ("fc_timer", "fifo_timer_10ms", "SCHED_FIFO priority and a periodic 10 ms timer pulse",
     ["t/timer_create.html", "c/clockperiod.html", "t/timertimeout.html", "s/sched_param.html"]),
]
EXIT_FOR = {"PASS": 0, "FAIL": 1, "NOT_AVAILABLE": 3}
BEGIN_RE = re.compile(r"^=== CRASHLAB BEGIN (\S+)\s*$")
END_RE = re.compile(r"^=== CRASHLAB END (\S+) rc=(-?\d+)\s*$")
FEATURE_RE = re.compile(r"^FEATURE (\S+) (PASS|FAIL|NOT_AVAILABLE) reason=(\S+)(.*?)\s*$")


def read_kv(path):
    kv = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if "=" in line and not line.startswith("#"):
                k, v = line.rstrip("\n").split("=", 1)
                kv.setdefault(k, v)
    return kv


def sections(log_text):
    """Return {program: {"lines": [...], "rc": int or None, "ended": bool, "count": n}}."""
    out, current = {}, None
    for raw in log_text.splitlines():
        line = raw.rstrip("\r")
        b = BEGIN_RE.match(line)
        if b:
            current = b.group(1)
            sec = out.setdefault(current, {"lines": [], "rc": None, "ended": False, "count": 0})
            sec["count"] += 1
            continue
        e = END_RE.match(line)
        if e and current == e.group(1):
            out[current]["rc"] = int(e.group(2))
            out[current]["ended"] = True
            current = None
            continue
        if current is not None:
            out[current]["lines"].append(line)
    return out


def rows(run_dir):
    log = open(os.path.join(run_dir, "serial.log"), encoding="latin-1").read()
    result = read_kv(os.path.join(run_dir, "result.txt"))
    dumps = read_kv(os.path.join(run_dir, "dumps.txt")) if os.path.exists(os.path.join(run_dir, "dumps.txt")) else {}
    manifest = read_kv(os.path.join(run_dir, "deploy-manifest.txt"))
    with open(os.path.join(run_dir, "deploy-manifest.sha256"), encoding="utf-8") as f:
        man_sha = f.read().split()[0]
    image = "profile %s, manifest %s" % (manifest.get("profile", "?"), man_sha[:12])
    run_problem = None
    if result.get("status") != "COMPLETE":
        run_problem = "run status %s" % result.get("status", "missing")
    elif dumps.get("overall") != "OK":
        run_problem = "dump check %s" % dumps.get("overall", "missing")
    secs = sections(log)
    out = []
    for prog, fid, title, pages in CHECKS:
        sec = secs.get(prog)
        verdict, detail = "INCONCLUSIVE", ""
        if run_problem:
            detail = run_problem
        elif sec is None or not sec["ended"] or sec["count"] != 1:
            detail = "no complete BEGIN/END section for %s" % prog
        else:
            found = [FEATURE_RE.match(l) for l in sec["lines"]]
            found = [m for m in found if m]
            if len(found) != 1:
                detail = "%d FEATURE lines in %s" % (len(found), prog)
            elif found[0].group(1) != fid:
                detail = "FEATURE id %s, expected %s" % (found[0].group(1), fid)
            elif EXIT_FOR[found[0].group(2)] != sec["rc"]:
                detail = "verdict %s but exit code %s" % (found[0].group(2), sec["rc"])
            else:
                verdict = found[0].group(2)
                detail = ("reason=%s%s" % (found[0].group(3), found[0].group(4))).strip()
        docs = ", ".join("[%s](%s%s)" % (p.split("/")[1].replace(".html", ""), DOCS, p) for p in pages)
        out.append((title, verdict, detail, docs))
    return out, image, run_problem


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run_dir")
    ap.add_argument("--pending", action="append", default=[], metavar="ID:TEXT")
    a = ap.parse_args(argv)
    try:
        table, image, _ = rows(a.run_dir)
    except (OSError, IndexError, KeyError) as e:
        print("features_table: %s" % e, file=sys.stderr)
        return 1
    run = os.path.basename(os.path.normpath(a.run_dir))
    print("| Feature | Verdict | Measured (from the FEATURE line) | Evidence | QNX 8.0 docs |")
    print("|---|---|---|---|---|")
    for title, verdict, detail, docs in table:
        print("| %s | %s | `%s` | `runs/%s` (%s) | %s |" % (title, verdict, detail.replace("|", "/"), run, image, docs))
    for p in a.pending:
        fid, _, text = p.partition(":")
        print("| %s | not run yet | %s | - | - |" % (fid, text))
    return 3 if any(v == "INCONCLUSIVE" for _, v, _, _ in table) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
