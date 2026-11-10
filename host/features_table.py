#!/usr/bin/env python3
"""Build the T-01 features table (docs/evidence/T-01/features.md) from the runs' evidence folders.

Each row comes from the run whose image profile matches the check (features, secpol or trace; ruling R8: the
security-policy row comes only from a secpol-profile image). Reads, from each run folder: serial.log (condensed, R22), result.txt, dumps.txt, deploy-manifest.txt and
deploy-manifest.sha256. Each check runs between "=== CRASHLAB BEGIN <prog>" and "=== CRASHLAB END <prog> rc=N" and
prints one line "FEATURE <id> <PASS|FAIL|NOT_AVAILABLE> reason=<word> key=value ..." (target/include/fc_common.h).

A row is INCONCLUSIVE (never PASS) when its evidence is missing or inconsistent:
  - the run is not status=COMPLETE, or dumps.txt is not overall=OK (the binaries that ran are not the manifest's);
  - the program's BEGIN/END section is missing, or has no FEATURE line, or more than one;
  - the FEATURE id is not the one expected for that program;
  - the END exit code disagrees with the verdict (PASS 0, FAIL 1, NOT_AVAILABLE 3).
Every row names the image that produced it (profile + manifest SHA-256, ruling R8) and its run folder.

Usage: features_table.py RUN_DIR [RUN_DIR ...] [--pending ID:TEXT ...]
A check whose profile has no run among the given folders gets a "not run" row (counted as INCONCLUSIVE). Two given
runs with the same profile are refused (exit 1), so a row can't silently come from the wrong run.
Prints Markdown to stdout. Exit 0 if every expected check has a PASS/FAIL/NOT_AVAILABLE row; 3 if any row is
INCONCLUSIVE; 1 on bad arguments or unreadable input.
"""

import argparse
import os
import re
import sys

DOCS = "https://www.qnx.com/developers/docs/8.0/"
LIB = "com.qnx.doc.neutrino.lib_ref/topic/"
UTIL = "com.qnx.doc.neutrino.utilities/topic/"
SEC = "com.qnx.doc.security.system/topic/"
# (program, feature id, title, doc pages relied on, image profile)
CHECKS = [
    ("fc_resmgr", "resmgr", "Resource manager framework (resmgr_attach, iofunc defaults)",
     [LIB + "r/resmgr_attach.html"], "features"),
    ("fc_msgpass", "msgpass", "Message passing (MsgSend/MsgReceive/MsgReply) and pulses",
     [LIB + "c/channelcreate.html", LIB + "m/msgsendpulse.html"], "features"),
    ("fc_prio", "prio_inherit", "Priority inheritance default; _NTO_CHF_FIXED_PRIORITY turns it off",
     [LIB + "c/channelcreate.html", LIB + "s/schedget.html", LIB + "s/sched_param.html"], "features"),
    ("fc_disconnect", "disconnect", "Disconnect notification when a client is killed (SIGKILL)",
     [LIB + "c/channelcreate.html", LIB + "t/timertimeout.html", LIB + "r/resmgr_attach.html"], "features"),
    ("fc_procdeath", "procmgr_death", "procmgr_event_notify for process death",
     [LIB + "p/procmgr_event_notify.html", LIB + "m/msgregisterevent.html"], "features"),
    ("fc_sigstop", "sigstop", "SIGSTOP / SIGCONT on a target process",
     [LIB + "w/waitpid.html"], "features"),
    ("fc_timer", "fifo_timer_10ms", "SCHED_FIFO priority and a periodic 10 ms timer pulse",
     [LIB + "t/timer_create.html", LIB + "c/clockperiod.html", LIB + "t/timertimeout.html", LIB + "s/sched_param.html"],
     "features"),
    ("fc_secpol", "secpol", "Security types and policies; resource-manager permission check (step 5)",
     [SEC + "manual/mkqnximage_secpol.html", SEC + "manual/secpol_language.html",
      SEC + "manual/restrict_permissions_by_object.html", SEC + "secpol_get_type_name.html"], "secpol"),
    ("fc_trace", "tracelogger", "tracelogger kernel trace, decoded with traceprinter (step 5)",
     [UTIL + "t/tracelogger.html", UTIL + "t/traceprinter.html"], "trace"),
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


def run_info(run_dir):
    """Return (profile, image label, problem or None, sections) for one run folder."""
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
    return manifest.get("profile", "?"), image, run_problem, sections(log)


def rows(run_dirs):
    """Return [(title, verdict, detail, docs, run name, image label)], one per CHECKS entry."""
    if isinstance(run_dirs, str):
        run_dirs = [run_dirs]
    by_profile = {}
    for d in run_dirs:
        profile, image, problem, secs = run_info(d)
        if profile in by_profile:
            raise ValueError("two runs with profile %s: %s and %s" % (profile, by_profile[profile][0], d))
        by_profile[profile] = (d, image, problem, secs)
    out = []
    for prog, fid, title, pages, profile in CHECKS:
        docs = ", ".join("[%s](%s%s)" % (p.rsplit("/", 1)[1].replace(".html", ""), DOCS, p) for p in pages)
        if profile not in by_profile:
            out.append((title, "INCONCLUSIVE", "not run: no %s-profile run given" % profile, docs, "-", "-"))
            continue
        run_dir, image, run_problem, secs = by_profile[profile]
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
        out.append((title, verdict, detail, docs, os.path.basename(os.path.normpath(run_dir)), image))
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run_dirs", nargs="+")
    ap.add_argument("--pending", action="append", default=[], metavar="ID:TEXT")
    a = ap.parse_args(argv)
    try:
        table = rows(a.run_dirs)
    except (OSError, IndexError, KeyError, ValueError) as e:
        print("features_table: %s" % e, file=sys.stderr)
        return 1
    print("| Feature | Verdict | Measured (from the FEATURE line) | Evidence | QNX 8.0 docs |")
    print("|---|---|---|---|---|")
    for title, verdict, detail, docs, run, image in table:
        evidence = "-" if run == "-" else "`runs/%s` (%s)" % (run, image)
        print("| %s | %s | `%s` | %s | %s |" % (title, verdict, detail.replace("|", "/"), evidence, docs))
    for p in a.pending:
        fid, _, text = p.partition(":")
        print("| %s | not run yet | %s | - | - |" % (fid, text))
    return 3 if any(row[1] == "INCONCLUSIVE" for row in table) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
