#!/usr/bin/env python3
"""throwaway, not product code (S-02 E4, R186; docs/evidence/S-02/plan.md section 3, "E4"; pass condition R299).

E4: what K5/K6 records exist today. Host only and read only: every committed run folder at --rev is read from git's
tree and blobs, never the working tree; the serial log's sections are split by host/evidence.py as committed at
--rev (loaded from its blob). Nothing is written; no QEMU, no network, no AI; stdlib only. git runs by its absolute
path with an environment built for it (no inherited variable), --no-replace-objects, read commands only.

Usage (repository root): python3 -I -B docs/evidence/S-02/scratch/e4_records.py --rev <commit>

The pass condition (plan section 3, approved as written by R299): PASS: for each statement (docs/spec-v1.md:779-792,
1154-1162, 1802-1806), a listing of every committed lab and matrix run shows the record in exactly the runs the
statement names, with the fields it names; section 5's counts (48, 35, 16; docs/spec-v1.md:1140-1141) recounted with
git merge-base --is-ancestor. FAIL: a statement does not hold (a record missing where the spec says it exists, a named
field absent, a count different, or a REJECT line found). INCONCLUSIVE: a section can't be parsed (UNREADABLE).

Readings, fixed before this script's first run. "Lab and matrix runs": the folders docs/evidence/<card>/runs/lab-*
and matrix-* at --rev. Which runs a statement names is decided by ancestry of the run's commit (its manifest's
git_commit), never by the card folder: `git merge-base --is-ancestor <commit that made the record> <git_commit>`.
  CLIENT_FROM 514e950 (T-03c M2: the CLIENT line, DENIED's device= field, EXIT's controller_pgid_seen)
  WITNESS_FROM 67f382b (T-03b R96 #1: the WRITER witness uid, gid, type)
  SPAWN_FROM b891b9a (T-03b R94 #2: SPAWN's cred_uid, cred_gid, settypeid)
  FD_FROM d5aceed (T-04b R141: I1's descriptor report; the inherited descriptor fixed)
  UID_FROM e61bfbd (T-03b R97: the uid drop fixed)
  POLICY_FROM b282dae (T-03b: "the lab enforces the F4/isolation policy", D5.1's "T-03b's enforcing image")
A section is UNREADABLE when host/evidence.py reports a problem for it or it did not end (its END marker); an item
that would judge it is then INCONCLUSIVE for that section. A line of a judged kind that does not match its
documented form (docs/trace-format.md "Lines" and "Runner section") is a field absent: FAIL. A replay section (SCENARIO
mode=replay) has no clients and a plain WRITER (docs/trace-format.md, CLIENT and WRITER rows), so it is judged only for
having no CLIENT line and no witness. Items (each prints E4.<item>=PASS|FAIL|INCONCLUSIVE):
  client   in runs from CLIENT_FROM: every live simd section holds at least one CLIENT line, each in the form
           CLIENT <tick> device=<motor|lidar|log> access=<r|w|rw|none> pid uid gid type, and every live WRITER open is
           followed by a CLIENT line of the same tick, device=motor, access w or rw, the WRITER's uid, gid and type
           (docs/spec-v1.md:782-784, "for every granted open of the motor"); in runs before it no section holds one.
  denied   every DENIED line has pid, type and result: the device= form in runs from CLIENT_FROM, the T-03b form (no
           device) before it, and one form per section.
  witness  in runs from WITNESS_FROM every live WRITER open carries uid, gid and type; before it none does.
  spawn    in runs from SPAWN_FROM every SPAWN line has cred_uid, cred_gid and settypeid; before it none has.
  exit     in runs from CLIENT_FROM every EXIT line has controller_pgid_seen; before it none has.
  fault    every runner section with a simd section of its label: RUN fault=F2|F3|F4 at_tick=N matches exactly one
           simd FAULT line of that fault at tick N (F4: also at_tick=N), and RUN fault=none matches no F2, F3 or F4
           FAULT line.
  log      every LOG line is LOG <tick> <bytes 1..256> <replied|lost|unblocked|closed|end> <done_tick|none> with
           docs/trace-format.md's relation (replied, lost: done_tick = tick + L; unblocked, closed: tick <= done_tick <
           tick + L; end: none and tick + L > ticks_total; L = SCENARIO's log_latency_ticks), and only in sections in
           the T-03a form (SCENARIO has log_latency_ticks).
  trace    every TRACE line has its 12 fields, rep_tick an integer, and where rep_valid=1, 0 <= rep_tick <= tick
           (the age tick - rep_tick of docs/spec-v1.md:1804 is not negative).
  i1       every run with a boundary_probe.I1 section: from FD_FROM the section starts with zero or more fd_open lines,
           then fd_scan and fd_scan_check; before it, no fd_scan line.
  manifest every run's deploy-manifest.txt has git_commit=<40 hex>; in runs from POLICY_FROM it also has the policy's
           SHA-256 line (stage/policy.txt) and its stage_blob line for target/secpol/lab-policy.txt ending "ok". Runs
           before POLICY_FROM are listed as data, not judged (D5.1: "open before it").
  reject   no line whose first word is REJECT in any committed run folder's serial.log (all kinds, CRLF stripped).
  counts   lab and matrix folders = 48; not descending from FD_FROM = 35; of those, not from UID_FROM = 16.
E4 is FAIL if any item is FAIL, else INCONCLUSIVE if any item is INCONCLUSIVE, else PASS.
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
SELF_PATH = "docs/evidence/S-02/scratch/e4_records.py"
FIX = {"CLIENT_FROM": "514e950", "WITNESS_FROM": "67f382b", "SPAWN_FROM": "b891b9a", "FD_FROM": "d5aceed",
       "UID_FROM": "e61bfbd", "POLICY_FROM": "b282dae"}
SPEC_COUNTS = {"lab_matrix": 48, "not_fd": 35, "not_fd_not_uid": 16}
SHOW = 12   # mismatches printed per item (the count is always printed)

CLIENT_RE = re.compile(r"^CLIENT (\d+) device=(motor|lidar|log) access=(r|w|rw|none) pid=(\d+) uid=(-?\d+) "
                       r"gid=(-?\d+) type=(\S+)$")
DENIED_C_RE = re.compile(r"^DENIED (\d+) device=(motor|ctl) pid=(\d+) type=(\S+) result=(\S+) writer_held=(0|1)$")
DENIED_B_RE = re.compile(r"^DENIED (\d+) pid=(\d+) type=(\S+) result=(\S+) writer_held=(0|1)$")
WRITER_W_RE = re.compile(r"^WRITER (\d+) open uid=(-?\d+) gid=(-?\d+) type=(\S+)$")
WRITER_P_RE = re.compile(r"^WRITER (\d+) (open|close)$")
LOG_RE = re.compile(r"^LOG (\d+) (\d+) (replied|lost|unblocked|closed|end) (\d+|none)$")
TRACE_RE = re.compile(r"^TRACE (\d+) (-?\d+) (-?\d+) (-?\d+) (IDLE|OK|EXPIRED|DISCONNECTED) (-?\d+) (-?\d+) (-?\d+) "
                      r"(0|1) (0|1) (0|1) (\d+)$")
FAULT_RE = re.compile(r"^FAULT (\d+) (F[1-5])( .*)?$")
FD_RE = re.compile(r"^(fd_open|fd_scan|fd_scan_check) rc=(-?\d+) errno=(-?\d+)$")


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
    """host/evidence.py as committed at rev, as a module (its text is run as committed; nothing is read from the
    working tree)."""
    src = blob(rev, "host/evidence.py")
    if src is None:
        return None, None
    mod = types.ModuleType("evidence")
    mod.__file__ = os.path.join(ROOT, "host", "evidence.py")
    exec(compile(src, "host/evidence.py@" + rev[:12], "exec"), mod.__dict__)
    return mod, hashlib.sha1(b"blob %d\0" % len(src) + src).hexdigest()


MUTANT = set()   # "card/run" of every run whose manifest says mutant=<not none> (a deliberately altered lab build)


class Item:
    def __init__(self, name):
        self.name, self.bad, self.unread, self.judged = name, [], [], 0

    def fail(self, where, why):
        self.bad.append((where.split(" ")[0] in MUTANT, "%s: %s" % (where, why)))

    def verdict(self):
        return "FAIL" if self.bad else "INCONCLUSIVE" if self.unread else "PASS"


def descends(fix, commit):
    rc, _ = git("merge-base", "--is-ancestor", fix, commit)
    return {0: True, 1: False}.get(rc)


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", required=True)
    a = ap.parse_args(argv)
    rc, out = git("rev-parse", "--verify", a.rev + "^{commit}")
    if rc != 0:
        print("e4: --rev %r is not a commit" % a.rev)
        return 2
    rev = out.decode().strip()
    with open(os.path.realpath(__file__), "rb") as f:
        me = f.read()
    at_rev = blob(rev, SELF_PATH)
    ev, ev_blob = load_evidence(rev)
    if ev is None:
        print("e4: host/evidence.py is not in %s" % rev)
        return 2
    print("e4: rev=%s script_sha256=%s script_at_rev=%s host_evidence_py_blob=%s" % (
        rev, hashlib.sha256(me).hexdigest(), "absent" if at_rev is None else "same" if at_rev == me else "differs",
        ev_blob))
    full = {}
    for k, c in FIX.items():
        rc, o = git("rev-parse", "--verify", c + "^{commit}")
        full[k] = o.decode().strip() if rc == 0 else None
        if full[k] is None:
            print("e4: %s %s is not a commit" % (k, c))
            return 2
    print("e4: " + " ".join("%s=%s" % (k, v) for k, v in full.items()))
    rc, o = git("ls-tree", "-r", "--name-only", rev, "--", "docs/evidence")
    paths = o.decode().split("\n")
    folders = sorted({"/".join(p.split("/")[:5]) for p in paths if p.count("/") >= 5 and p.split("/")[3] == "runs"})
    labm = [f for f in folders if re.match(r"^(lab|matrix)-", f.split("/")[4])]
    print("e4: run folders=%d lab_and_matrix=%d (git ls-tree -r %s -- docs/evidence)" % (len(folders), len(labm),
                                                                                       rev[:12]))
    items = {n: Item(n) for n in ("client", "denied", "witness", "spawn", "exit", "fault", "log", "trace", "i1",
                                  "manifest", "reject", "counts")}
    print()
    print("== per run (anc: 1 if the run's commit descends from CLIENT_FROM WITNESS_FROM SPAWN_FROM FD_FROM UID_FROM "
          "POLICY_FROM, in that order)")
    print("card run mutant status commit anc simd_sections live replay unreadable client_lines denied_lines witness_opens "
          "plain_opens log_lines policy_hash")
    anc_counts = {"fd": 0, "not_fd": 0, "not_fd_not_uid": 0, "none": 0}
    for path in labm:
        card, run = path.split("/")[2], path.split("/")[4]
        where0 = "%s/%s" % (card, run)
        man = blob(rev, path + "/deploy-manifest.txt")
        mtext = man.decode("utf-8", "replace") if man is not None else ""
        m = re.search(r"^git_commit=([0-9a-f]{40})$", mtext, re.M)
        commit = m.group(1) if m else None
        mm = re.search(r"^mutant=(\S+)$", mtext, re.M)
        mutant = mm.group(1) if mm else "?"
        if mutant != "none":
            MUTANT.add(where0)
        res = blob(rev, path + "/result.txt")
        st = re.search(r"^status=(\S+)", res.decode("utf-8", "replace"), re.M) if res is not None else None
        status = st.group(1) if st else "?"
        anc = {k: (descends(v, commit) if commit else None) for k, v in full.items()}
        items["manifest"].judged += 1
        if commit is None or None in anc.values():
            items["manifest"].fail(where0, "no git_commit=<40 hex> in deploy-manifest.txt, or its ancestry unknown")
            anc_counts["none"] += 1
            continue
        if anc["FD_FROM"]:
            anc_counts["fd"] += 1
        else:
            anc_counts["not_fd"] += 1
            anc_counts["not_fd_not_uid"] += 0 if anc["UID_FROM"] else 1
        pol_sha = re.search(r"^[0-9a-f]{64}  stage/policy\.txt$", mtext, re.M) is not None
        pol_blob = re.search(r"^stage_blob [0-9a-f]{40} target/secpol/lab-policy\.txt stage/policy\.txt ok$", mtext,
                             re.M) is not None
        if anc["POLICY_FROM"] and not (pol_sha and pol_blob):
            items["manifest"].fail(where0, "a run from POLICY_FROM without the policy's hash lines (sha256 %s, "
                                   "stage_blob %s)" % (pol_sha, pol_blob))
        serial = blob(rev, path + "/serial.log")
        if serial is None:
            for n in ("client", "denied", "witness", "spawn", "exit", "fault", "log", "trace", "i1"):
                items[n].unread.append("%s: no serial.log" % where0)
            continue
        log = ev.parse(serial.decode("latin-1"), test_owner=ev.LAB_TEST)

        def readable(name):
            sec = log.sections.get(name)
            return sec is not None and sec["ended"] and not log.section_problems(name)

        simds = sorted(n for n in log.sections if ev.is_simd_section(n))
        runners = sorted(n for n in log.sections if ev.is_runner_section(n))
        counts = {"live": 0, "replay": 0, "unread": 0, "client": 0, "denied": 0, "wit": 0, "plain": 0, "log": 0}
        for name in simds:
            where = "%s %s" % (where0, name)
            lines = log.sections[name]["lines"]
            if not readable(name):
                counts["unread"] += 1
                why = "; ".join(log.section_problems(name)) or "the section did not end"
                for n in ("client", "denied", "witness", "fault", "log", "trace"):
                    items[n].unread.append("%s UNREADABLE (%s)" % (where, why[:160]))
                continue
            scen = [l for l in lines if l.startswith("SCENARIO ")]
            sk = kv(scen[0]) if len(scen) == 1 else {}
            mode = sk.get("mode")
            if mode not in ("live", "replay") or not sk.get("ticks_total", "").isdigit() or \
                    not sk.get("log_latency_ticks", "0").isdigit():
                counts["unread"] += 1
                for n in ("client", "denied", "witness", "fault", "log", "trace"):
                    items[n].unread.append("%s UNREADABLE (no single SCENARIO line with mode, ticks_total and a "
                                           "numeric log_latency_ticks if any)" % where)
                continue
            counts[mode] += 1
            ticks_total = int(sk["ticks_total"])
            t03a = "log_latency_ticks" in sk
            L = int(sk["log_latency_ticks"]) if t03a else None
            by_kind = {}
            for i, l in enumerate(lines):
                by_kind.setdefault(l.split(" ", 1)[0], []).append(i)
            cl = [lines[i] for i in by_kind.get("CLIENT", [])]
            counts["client"] += len(cl)
            # client
            items["client"].judged += 1
            for l in cl:
                if not CLIENT_RE.match(l):
                    items["client"].fail(where, "a CLIENT line not in the documented form: %r" % l[:120])
            if anc["CLIENT_FROM"] and mode == "live":
                if not cl:
                    items["client"].fail(where, "a live section of a run from CLIENT_FROM with no CLIENT line")
                for i in by_kind.get("WRITER", []):
                    w = WRITER_W_RE.match(lines[i]) or (WRITER_P_RE.match(lines[i]) if " open" in lines[i] else None)
                    if w is None:
                        continue
                    nxt = lines[i + 1] if i + 1 < len(lines) else ""
                    c = CLIENT_RE.match(nxt)
                    ok = (c is not None and w.re is WRITER_W_RE and c.group(1) == w.group(1) and c.group(2) == "motor"
                          and c.group(3) in ("w", "rw") and (c.group(5), c.group(6), c.group(7)) == w.groups()[1:4])
                    if not ok:
                        items["client"].fail(where, "WRITER open %r not followed by its motor CLIENT line (next: %r)"
                                             % (lines[i][:80], nxt[:100]))
            elif cl:
                items["client"].fail(where, "%d CLIENT line(s) in a %s section" % (
                    len(cl), "replay" if mode == "replay" else "run before CLIENT_FROM"))
            # denied
            items["denied"].judged += 1
            forms = set()
            for i in by_kind.get("DENIED", []):
                l = lines[i]
                counts["denied"] += 1
                f = "c" if DENIED_C_RE.match(l) else "b" if DENIED_B_RE.match(l) else None
                if f is None:
                    items["denied"].fail(where, "a DENIED line not in either documented form: %r" % l[:120])
                    continue
                forms.add(f)
                if (f == "c") != bool(anc["CLIENT_FROM"]):
                    items["denied"].fail(where, "DENIED %s form in a run %s CLIENT_FROM: %r" % (
                        "device=" if f == "c" else "T-03b", "from" if anc["CLIENT_FROM"] else "before", l[:100]))
            if len(forms) > 1:
                items["denied"].fail(where, "both DENIED forms in one section")
            # witness
            items["witness"].judged += 1
            for i in by_kind.get("WRITER", []):
                l = lines[i]
                wit, plain = WRITER_W_RE.match(l), WRITER_P_RE.match(l)
                if wit is None and plain is None:
                    items["witness"].fail(where, "a WRITER line in no documented form: %r" % l[:100])
                    continue
                if plain is not None and plain.group(2) == "close":
                    continue
                counts["wit" if wit else "plain"] += 1
                want = bool(anc["WITNESS_FROM"]) and mode == "live"
                if bool(wit) != want:
                    items["witness"].fail(where, "WRITER open %s the witness in a %s section of a run %s WITNESS_FROM: "
                                          "%r" % ("with" if wit else "without", mode,
                                                  "from" if anc["WITNESS_FROM"] else "before", l[:100]))
            # log
            items["log"].judged += 1
            for i in by_kind.get("LOG", []):
                l = lines[i]
                counts["log"] += 1
                m = LOG_RE.match(l)
                if not t03a:
                    items["log"].fail(where, "a LOG line in a section not in the T-03a form: %r" % l[:80])
                    continue
                if m is None:
                    items["log"].fail(where, "a LOG line not in the documented form: %r" % l[:80])
                    continue
                tk, nb, oc, dn = int(m.group(1)), int(m.group(2)), m.group(3), m.group(4)
                if not 1 <= nb <= 256:
                    items["log"].fail(where, "LOG bytes outside 1..256: %r" % l)
                if oc in ("replied", "lost"):
                    ok = dn != "none" and int(dn) == tk + L
                elif oc in ("unblocked", "closed"):
                    ok = dn != "none" and tk <= int(dn) < tk + L
                else:
                    ok = dn == "none" and tk + L > ticks_total
                if not ok:
                    items["log"].fail(where, "LOG line breaks the documented done_tick relation (L=%d, ticks_total=%d):"
                                      " %r" % (L, ticks_total, l))
            # trace
            items["trace"].judged += 1
            for i in by_kind.get("TRACE", []):
                m = TRACE_RE.match(lines[i])
                if m is None:
                    items["trace"].fail(where, "a TRACE line not in the documented 12-field form: %r" % lines[i][:120])
                    continue
                if m.group(9) == "1" and not 0 <= int(m.group(8)) <= int(m.group(1)):
                    items["trace"].fail(where, "TRACE with rep_valid=1 and rep_tick outside 0..tick: %r" % lines[i])
            # fault
            rname = "runner." + name.split(".", 1)[1] if "." in name else None
            if rname in log.sections and mode == "live":
                items["fault"].judged += 1
                if not readable(rname):
                    items["fault"].unread.append("%s %s UNREADABLE" % (where0, rname))
                else:
                    runl = [l for l in log.sections[rname]["lines"] if l.startswith("RUN ")]
                    rk = kv(runl[0]) if len(runl) == 1 else {}
                    fl = [FAULT_RE.match(lines[i]) for i in by_kind.get("FAULT", [])]
                    fl = [(int(x.group(1)), x.group(2), (x.group(3) or "").strip()) for x in fl if x]
                    want = rk.get("fault")
                    hits = [f for f in fl if f[1] in ("F2", "F3", "F4")]
                    if want == "none":
                        if hits:
                            items["fault"].fail(where, "RUN fault=none but FAULT line(s) %s" % hits)
                    elif want in ("F2", "F3", "F4") and rk.get("at_tick", "").isdigit():
                        n = int(rk["at_tick"])
                        mine = [f for f in hits if f[1] == want]
                        ok = (len(hits) == 1 and len(mine) == 1 and mine[0][0] == n and
                              (want != "F4" or mine[0][2] == "at_tick=%d" % n))
                        if not ok:
                            items["fault"].fail(where, "RUN fault=%s at_tick=%d, FAULT lines %s" % (want, n, hits))
                    else:
                        items["fault"].fail(where, "no single RUN line with fault= and at_tick= (%r)" % runl[:1])
        # spawn, exit
        for name in runners:
            where = "%s %s" % (where0, name)
            if not readable(name):
                items["spawn"].unread.append("%s UNREADABLE" % where)
                items["exit"].unread.append("%s UNREADABLE" % where)
                continue
            for l in log.sections[name]["lines"]:
                if l.startswith("SPAWN "):
                    items["spawn"].judged += 1
                    k = kv(l)
                    has = [x in k for x in ("cred_uid", "cred_gid", "settypeid")]
                    if (all(has) if anc["SPAWN_FROM"] else not any(has)) is False:
                        items["spawn"].fail(where, "SPAWN in a run %s SPAWN_FROM with cred fields %s" % (
                            "from" if anc["SPAWN_FROM"] else "before", has))
                elif l.startswith("EXIT "):
                    items["exit"].judged += 1
                    if ("controller_pgid_seen" in kv(l)) != bool(anc["CLIENT_FROM"]):
                        items["exit"].fail(where, "EXIT in a run %s CLIENT_FROM %s controller_pgid_seen" % (
                            "from" if anc["CLIENT_FROM"] else "before",
                            "without" if anc["CLIENT_FROM"] else "with"))
        # i1
        if "boundary_probe.I1" in log.sections:
            items["i1"].judged += 1
            if not readable("boundary_probe.I1"):
                items["i1"].unread.append("%s boundary_probe.I1 UNREADABLE" % where0)
            else:
                bl = log.sections["boundary_probe.I1"]["lines"]
                kinds = [FD_RE.match(l).group(1) if FD_RE.match(l) else None for l in bl]
                n_open = 0
                while n_open < len(kinds) and kinds[n_open] == "fd_open":
                    n_open += 1
                starts = kinds[n_open:n_open + 2] == ["fd_scan", "fd_scan_check"]
                any_scan = "fd_scan" in kinds
                if anc["FD_FROM"] and not starts:
                    items["i1"].fail(where0, "a run from FD_FROM whose I1 report does not start with fd_open* fd_scan "
                                     "fd_scan_check")
                if not anc["FD_FROM"] and any_scan:
                    items["i1"].fail(where0, "an fd_scan line in a run before FD_FROM")
        print("%s %s %s %s %s %s %d %d %d %d %d %d %d %d %d %s" % (
            card, run, mutant, status, commit[:7], "".join("1" if anc[k] else "0" for k in FIX), len(simds), counts["live"],
            counts["replay"], counts["unread"], counts["client"], counts["denied"], counts["wit"], counts["plain"],
            counts["log"], "yes" if pol_sha and pol_blob else "no"))
    # reject: every committed run folder
    n_rej, n_logs, no_log = 0, 0, []
    for path in folders:
        s = blob(rev, path + "/serial.log")
        if s is None:
            no_log.append(path.split("/", 2)[2])
            continue
        n_logs += 1
        for raw in s.split(b"\n"):
            if raw.rstrip(b"\r").split(b" ", 1)[0] == b"REJECT":
                n_rej += 1
                items["reject"].fail(path.split("/", 2)[2], "a REJECT line: %r" % raw[:100])
    items["reject"].judged = n_logs
    # counts
    got = {"lab_matrix": len(labm), "not_fd": anc_counts["not_fd"], "not_fd_not_uid": anc_counts["not_fd_not_uid"]}
    items["counts"].judged = 1
    for k, v in SPEC_COUNTS.items():
        if got[k] != v:
            items["counts"].fail("counts", "%s: spec %d, recounted %d" % (k, v, got[k]))
    if anc_counts["none"]:
        items["counts"].unread.append("%d run(s) with no readable git_commit" % anc_counts["none"])
    print()
    print("e4: serial logs scanned for REJECT=%d (of %d run folders); REJECT lines=%d; folders with no serial.log: %s"
          % (n_logs, len(folders), n_rej, " ".join(no_log) or "none"))
    print("e4: recounted lab_and_matrix=%d not_from_FD_FROM=%d of_those_not_from_UID_FROM=%d from_FD_FROM=%d "
          "(spec: 48, 35, 16, and 13 after d5aceed)" % (got["lab_matrix"], got["not_fd"], got["not_fd_not_uid"],
                                                         anc_counts["fd"]))
    print()
    print("== unreadable sections (each item below counts the ones it would have judged)")
    seen = []
    for it in items.values():
        for x in it.unread:
            if x not in seen:
                seen.append(x)
    for x in seen:
        print("  %s%s" % (x, " [mutant run]" if x.split(" ")[0] in MUTANT else ""))
    print("  total: %d" % len(seen))
    print()
    print("== items (mismatches are split into runs with mutant=none and mutant runs, listed in that order; the verdict "
          "counts both, as the pass condition says every committed lab and matrix run)")
    for it in items.values():
        um = [x for m, x in it.bad if not m]
        mu = [x for m, x in it.bad if m]
        print("E4.%s=%s judged=%d mismatches=%d (mutant=none runs %d, mutant runs %d) unreadable=%d" % (
            it.name, it.verdict(), it.judged, len(it.bad), len(um), len(mu), len(it.unread)))
        for tag, group in (("mutant=none", um), ("mutant", mu)):
            for x in group[:SHOW]:
                print("  mismatch (%s run): %s" % (tag, x))
            if len(group) > SHOW:
                print("  (%d more mismatches in %s runs not printed)" % (len(group) - SHOW, tag))
    vs = [it.verdict() for it in items.values()]
    print("E4=%s" % ("FAIL" if "FAIL" in vs else "INCONCLUSIVE" if "INCONCLUSIVE" in vs else "PASS"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
