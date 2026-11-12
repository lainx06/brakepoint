#!/usr/bin/env python3
"""Build the T-01 features table (docs/evidence/T-01/features.md) from the runs' evidence folders.

Each row comes from the run whose image profile matches the check (features, secpol or trace; ruling R8: the
security-policy row comes only from a secpol-profile image). Reads, from each run folder: serial.log (condensed, R22), result.txt, dumps.txt, deploy-manifest.txt and
deploy-manifest.sha256. Each check runs between "=== CRASHLAB BEGIN <prog>" and "=== CRASHLAB END <prog> rc=N" and
prints one line "FEATURE <id> <PASS|FAIL|NOT_AVAILABLE> reason=<word> key=value ..." (target/include/fc_common.h).

A row is INCONCLUSIVE (never PASS) when its evidence is missing or inconsistent:
  - the run is not status=COMPLETE, or dumps.txt is not overall=OK (the binaries that ran are not the manifest's);
  - the run's evidence files disagree with each other or with the folder name, or come from a dirty tree (T-01b
    scope 2, finding E-03, and R21: host/evidence.py run_problems);
  - the log's markers don't parse cleanly for that program (T-01b scope 3, finding E-05; the rules are in
    host/evidence.py): nested or mismatched BEGIN/END, a duplicated or unended section, a FEATURE line outside its
    own program's section, a malformed marker, or not exactly one DONE line;
  - the run's DONE line has an rc other than 0 (T-02, Codex finding B-T02-07, ruling R39);
  - the program's BEGIN/END section is missing, or has no FEATURE line, or more than one (a FEATURE line is any line
    that is "FEATURE" or starts with "FEATURE ");
  - a FEATURE line is not exactly "FEATURE <id> <PASS|FAIL|NOT_AVAILABLE> reason=<word>" followed only by " key=value"
    fields (Codex round 2, R2-03, ruling R42; the row names the line);
  - the FEATURE id is not the one expected for that program;
  - the END exit code disagrees with the verdict (PASS 0, FAIL 1, NOT_AVAILABLE 3).
Every row names the image that produced it (profile + manifest SHA-256, ruling R8) and its run folder.

Usage: features_table.py RUN_DIR [RUN_DIR ...] [--pending ID:TEXT ...] [--locks DIR]
(DIR holds the lab's lock files; default locks/.)
A check whose profile has no run among the given folders gets a "not run" row (counted as INCONCLUSIVE). Two given
runs with the same profile are refused (exit 1), so a row can't silently come from the wrong run. A run whose profile
gives no row (anything but features, secpol and trace; for example a sim or hello run) is refused too (exit 1), so it
can't be passed in by mistake and silently ignored (T-02, ruling R32 Q13).
Prints Markdown to stdout. Exit 0 if every expected check has a PASS/FAIL/NOT_AVAILABLE row; 3 if any row is
INCONCLUSIVE; 1 on bad arguments or unreadable input.
"""

import argparse
import os
import sys

# python3 -I leaves this script's folder off sys.path; add it (never the cwd) for the shared parser.
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import evidence  # noqa: E402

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
ROW_PROFILES = sorted({c[4] for c in CHECKS})
FEATURE_OWNER = {fid: prog for prog, fid, _, _, _ in CHECKS}
FEATURE_RE = evidence.FEATURE_RE


def read_kv(path):
    kv = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if "=" in line and not line.startswith("#"):
                k, v = line.rstrip("\n").split("=", 1)
                kv.setdefault(k, v)
    return kv


def run_info(run_dir, locks_dir=evidence.DEFAULT_LOCKS):
    """Return (profile, image label, problem or None, parsed log) for one run folder."""
    log = open(os.path.join(run_dir, "serial.log"), encoding="latin-1").read()
    result = read_kv(os.path.join(run_dir, "result.txt"))
    dumps = read_kv(os.path.join(run_dir, "dumps.txt")) if os.path.exists(os.path.join(run_dir, "dumps.txt")) else {}
    manifest = read_kv(os.path.join(run_dir, "deploy-manifest.txt"))
    with open(os.path.join(run_dir, "deploy-manifest.sha256"), encoding="utf-8") as f:
        man_sha = f.read().split()[0]
    image = "profile %s, manifest %s" % (manifest.get("profile", "?"), man_sha[:12])
    problems = []
    if result.get("status") != "COMPLETE":
        problems.append("run status %s" % result.get("status", "missing"))
    elif dumps.get("overall") != "OK":
        problems.append("dump check %s" % dumps.get("overall", "missing"))
    problems += evidence.run_problems(run_dir, locks_dir)
    parsed = evidence.parse(log, FEATURE_OWNER)
    if len(parsed.done) == 1 and parsed.done[0] != 0:   # B-T02-07: a failed guest DONE gives no PASS row
        problems.append("DONE rc=%d (expected 0)" % parsed.done[0])
    run_problem = "; ".join(problems) or None
    return manifest.get("profile", "?"), image, run_problem, parsed


def rows(run_dirs, locks_dir=evidence.DEFAULT_LOCKS):
    """Return [(title, verdict, detail, docs, run name, image label)], one per CHECKS entry."""
    if isinstance(run_dirs, str):
        run_dirs = [run_dirs]
    by_profile = {}
    for d in run_dirs:
        profile, image, problem, log = run_info(d, locks_dir)
        if profile not in ROW_PROFILES:
            raise ValueError("%s: profile %s gives no feature row (only %s runs do)"
                             % (d, profile, ", ".join(ROW_PROFILES)))
        if profile in by_profile:
            raise ValueError("two runs with profile %s: %s and %s" % (profile, by_profile[profile][0], d))
        by_profile[profile] = (d, image, problem, log)
    out = []
    for prog, fid, title, pages, profile in CHECKS:
        docs = ", ".join("[%s](%s%s)" % (p.rsplit("/", 1)[1].replace(".html", ""), DOCS, p) for p in pages)
        if profile not in by_profile:
            out.append((title, "INCONCLUSIVE", "not run: no %s-profile run given" % profile, docs, "-", "-"))
            continue
        run_dir, image, run_problem, log = by_profile[profile]
        sec = log.sections.get(prog)
        verdict, detail = "INCONCLUSIVE", ""
        problems = ([run_problem] if run_problem else []) + log.section_problems(prog)
        if problems:
            detail = "; ".join(problems)
        elif sec is None or not sec["ended"]:
            detail = "no complete BEGIN/END section for %s" % prog
        else:
            lines = [l for l in sec["lines"] if l == "FEATURE" or l.startswith("FEATURE ")]
            bad = [l for l in lines if not FEATURE_RE.match(l)]
            found = [FEATURE_RE.match(l) for l in lines]
            if bad:
                detail = "malformed FEATURE line: %r" % bad[0][:120]
            elif len(found) != 1:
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
    ap.add_argument("--locks", default=evidence.DEFAULT_LOCKS)
    a = ap.parse_args(argv)
    try:
        table = rows(a.run_dirs, a.locks)
    except (OSError, IndexError, KeyError, ValueError) as e:
        print("features_table: %s" % e, file=sys.stderr)
        return 1
    print("| Feature | Verdict | Measured (from the FEATURE line) | Evidence | QNX 8.0 docs |")
    print("|---|---|---|---|---|")
    for title, verdict, detail, docs, run, image in table:
        cell = "-" if run == "-" else "`runs/%s` (%s)" % (run, image)
        print("| %s | %s | `%s` | %s | %s |" % (title, verdict, detail.replace("|", "/"), cell, docs))
    for p in a.pending:
        fid, _, text = p.partition(":")
        print("| %s | not run yet | %s | - | - |" % (fid, text))
    return 3 if any(row[1] == "INCONCLUSIVE" for row in table) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
