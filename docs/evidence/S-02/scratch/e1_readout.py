#!/usr/bin/env python3
"""throwaway, not product code (S-02 E1, R186; docs/evidence/S-02/plan.md section 3, "E1"; pass condition R299).

E1: deferred replies under signal, disconnect and the pending limit. Reads one run folder of block-q1.sh
(~/s02-scratch/runs/e1-<UTC>: serial.log and run.txt, written by docs/evidence/S-02/q1/e1-run.sh) and the build record
(~/s02-scratch/records/build-q1.txt, written by docs/evidence/S-02/q1/build-q1.sh). Read only; no QEMU, no network,
no AI; stdlib only. git runs by its absolute path with an environment built for it, read commands only.

Usage (repository root):
  python3 -I -B docs/evidence/S-02/scratch/e1_readout.py --rev <commit> --run <run folder> [--build <record>]
  --trial: for the builder's tries on synthetic folders only: the rev check is skipped and every case and verdict
           line says TRIAL; a trial is a try of this script, never a record.
Without --trial it gives no verdict unless this file is the blob of docs/evidence/S-02/scratch/e1_readout.py at --rev.

The pass condition (approved as written by R299): PASS: with a scratch resource manager that defers each write with its
own delay (a fixed table whose replies come out of order) and defers a devctl reply, every case gives the expected
client result and server record: (a) a client signalled while REPLY-blocked gets -1/EINTR, its slot is freed, the other
pending replies are unchanged; (b) a client killed while its reply is pending is recorded as unblocked or lost and its
slot freed; (c) the 33rd pending write gets EAGAIN and is not recorded, and a write after a slot frees is accepted; (d)
each out-of-order reply returns its own write's byte count (every write has a distinct size); (e) a deferred devctl
reply carries the data for its own request, under 5 ms after receipt by the server's clock; (f) writes still pending
when the server ends get -1/EIO and their clients return; (g) after (b), a new client's write is never answered with
the killed client's schedule. FAIL: any case differs; the row names the statement it breaks. INCONCLUSIVE: the run does
not complete, or a case's records are missing.

Readings, fixed before any run (the sizes and delays are e1_cli.c's and e1_srv.c's):
- inputs: serial.log's SHA-256 and size are run.txt's; run.txt's build record SHA-256 is the record's; the record says
  build_q1=OK and trial=SAME; the image files run.txt booted are the record's e1 image files; the guest's od dumps of
  e1_srv and e1_cli decode to the record's binaries. Anything else: every case INCONCLUSIVE (the run is not tied to
  the committed code).
- complete: exactly one DONE line, and the e1_srv, e1_cli and e1_run sections each begin once and end; e1_srv's
  SUMMARY with w_dropped=0 and d_dropped=0. A section line in no documented form is UNREADABLE: INCONCLUSIVE.
- "its slot is freed": the client's count of waiting writes (DCMD_E1_PENDING) is 0 once the case's writes are done.
- (a): victim size 96 returns -1 EINTR; W(96) outcome unblocked with MsgError rc 0; "unchanged": W(64) replied at
  its due tick (accept tick + 40) and the client's write of 64 returned 64; pending_after_other=0.
- (b): the child's status signaled:9; W(97) outcome unblocked or lost; pending_after_kill=0.
- (c): pending_before_33rd=32; the 33rd write (160) returns -1 EAGAIN; no W record of 160 bytes; SUMMARY eagain=1;
  the write of 5 bytes after a slot freed returns 5 and W(5) is replied; each of the 32 writes (128..159) returns its
  size and is replied at its due tick.
- (d): each write of 8..15 bytes returns its size and W(n) is replied at its due tick; at least one pair is replied
  in an order other than its accept order (seq), else the case shows no out-of-order reply: INCONCLUSIVE.
- (e): for in=1 and in=2: the client's devctl returns EOK with out = in * 1000 + 7; D(in) replied with that out and
  reply_ns - recv_ns < 5000000.
- (f): writes of 192 and 193 return -1 EIO; W(192) and W(193) outcome end; SUMMARY end=client.
- (g): the write of 65 returns 65; W(65) replied at its own due tick (its accept tick + 40), accepted at or after the
  tick W(97) was resolved.
A size with more than one W record is ambiguous: the case that needs it is INCONCLUSIVE.
"""

import argparse
import hashlib
import os
import re
import subprocess
import sys

GIT = "/usr/bin/git"
HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
SELF_PATH = "docs/evidence/S-02/scratch/e1_readout.py"
STATEMENT = {
    "a": "D6.2: EINTR carried unchanged (docs/spec-v1.md:1353-1354; docs/device-contract.md:270-292)",
    "b": "the unblocked or lost outcome of a killed writer (docs/device-contract.md:270-292; D6.2, docs/spec-v1.md:1353)",
    "c": "D6.2: the 32-write pending limit and EAGAIN carried unchanged (docs/spec-v1.md:1353-1354)",
    "d": "D6.2: replies to different waiting writes in any order (docs/spec-v1.md:1339)",
    "e": "D9.5: motor devctl replies deferred just under 5 ms (docs/spec-v1.md:1966, 1978)",
    "f": "D6.2: EIO at the end carried unchanged (docs/spec-v1.md:1353-1354; docs/device-contract.md:270-292)",
    "g": "a killed client's slot and schedule do not carry over (docs/device-contract.md:270-292; D6.2)",
}
W_RE = re.compile(r"^W seq=(\d+) tick=(\d+) bytes=(\d+) pid=(-?\d+) slot=(\d+) delay=(\d+|never) due=(\d+|never) "
                  r"outcome=(none|replied|lost|unblocked|closed|end) done=(\d+) rc=(-?\d+) errno=(-?\d+)$")
D_RE = re.compile(r"^D seq=(\d+) pid=(-?\d+) in=(\d+) out=(\d+) recv_ns=(\d+) due_ns=(\d+) reply_ns=(\d+) "
                  r"outcome=(none|replied|lost|unblocked|end) rc=(-?\d+) errno=(-?\d+)$")
S_RE = re.compile(r"^SUMMARY ticks=(\d+) writes=(\d+) devctls=(\d+) eagain=(\d+) w_dropped=(\d+) d_dropped=(\d+) "
                  r"pending_at_end=(\d+) end=(client|max_ticks|error)$")
START_RE = re.compile(r"^E1SRV start tick_ns=10000000 pending_max=32 max_ticks=\d+ prio=\d+ flags=\S+$")
CLI_RE = re.compile(r"^E1CLI (\S+)((?: \S+)*)$")


def git(*args):
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
           "GIT_OPTIONAL_LOCKS": "0"}
    p = subprocess.run([GIT, "-C", ROOT, "--no-replace-objects"] + list(args), stdin=subprocess.DEVNULL,
                       capture_output=True, env=env, timeout=120)
    return p.returncode, p.stdout


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def kvs(text):
    """key=value words of a line; a value like 4(EINTR) also gives key_name=EINTR."""
    out = {}
    for w in text.split():
        if "=" in w:
            k, v = w.split("=", 1)
            m = re.match(r"^(-?\d+)\((\w+)\)$", v)
            if m:
                out[k], out[k + "_name"] = m.group(1), m.group(2)
            else:
                out[k] = v
    return out


def parse_serial(text):
    """(sections {name: [lines]}, ended {name: rc}, dumps {name: (size, bytes or None)}, done_count, problems)."""
    secs, ended, dumps, problems = {}, {}, {}, []
    cur, dump, hexbuf, done = None, None, [], 0
    for n, raw in enumerate(text.split("\n"), 1):
        line = raw[:-1] if raw.endswith("\r") else raw
        if dump is not None:
            if line == "=== CRASHLAB DUMP END %s" % dump[0]:
                try:
                    data = bytes.fromhex("".join(hexbuf))
                except ValueError:
                    data = None
                dumps[dump[0]] = (dump[1], data)
                dump, hexbuf = None, []
            else:
                hexbuf.append(line.replace(" ", ""))
            continue
        m = re.match(r"^=== CRASHLAB DUMP BEGIN (\S+) (\d+)$", line)
        if m:
            if cur is not None:
                problems.append("line %d: a dump inside section %s" % (n, cur))
            dump = (m.group(1), int(m.group(2)))
            continue
        if line.startswith("=== CRASHLAB DONE"):
            done += 1
            continue
        m = re.match(r"^=== CRASHLAB BEGIN (\S+)$", line)
        if m:
            if cur is not None:
                problems.append("line %d: BEGIN %s inside open section %s" % (n, m.group(1), cur))
            if m.group(1) in secs:
                problems.append("line %d: a second section %s" % (n, m.group(1)))
            cur = m.group(1)
            secs[cur] = []
            continue
        m = re.match(r"^=== CRASHLAB END (\S+) rc=(-?\d+)$", line)
        if m:
            if m.group(1) != cur:
                problems.append("line %d: END %s outside its section" % (n, m.group(1)))
            else:
                ended[cur] = int(m.group(2))
            cur = None
            continue
        if cur is not None:
            secs[cur].append(line)
    if dump is not None:
        problems.append("the dump of %s never ended" % dump[0])
    if cur is not None:
        problems.append("section %s never ended" % cur)
    return secs, ended, dumps, done, problems


def record_files(text):
    """{role: (path, sha256, bytes)} of the build record's `file <role> <path> sha256=<h> bytes=<n>` lines."""
    out = {}
    for line in text.split("\n"):
        m = re.match(r"^file (\S+) (\S+) sha256=([0-9a-f]{64}) bytes=(\d+)$", line)
        if m:
            out[m.group(1)] = (m.group(2), m.group(3), int(m.group(4)))
    return out


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--build", default=os.path.join(os.path.expanduser("~"), "s02-scratch", "records",
                                                     "build-q1.txt"))
    ap.add_argument("--trial", action="store_true")
    a = ap.parse_args(argv)
    mark = " (TRIAL: not a record)" if a.trial else ""
    me = read(os.path.realpath(__file__))
    rc, out = git("rev-parse", "--verify", a.rev + "^{commit}")
    rev = out.decode().strip() if rc == 0 else None
    at_rev = None
    if rev is not None:
        rc, at_rev = git("cat-file", "blob", "%s:%s" % (rev, SELF_PATH))
        at_rev = at_rev if rc == 0 else None
    state = "absent" if at_rev is None else "same" if at_rev == me else "differs"
    print("e1: rev=%s script_sha256=%s script_at_rev=%s run=%s" % (
        rev, sha(me), state, os.path.basename(os.path.normpath(a.run))))
    if not a.trial and state != "same":
        print("E1=INCONCLUSIVE readout_not_at_rev (this file is not the blob of %s at --rev)" % SELF_PATH)
        return 2
    cases = {}

    def case(name, verdict, why):
        if verdict == "FAIL":
            why = "%s; breaks %s" % (why, STATEMENT[name])
        cases[name] = verdict
        print("E1.%s=%s %s%s" % (name, verdict, why, mark))

    def finish():
        vs = list(cases.values())
        print("E1=%s%s" % ("FAIL" if "FAIL" in vs else "INCONCLUSIVE" if "INCONCLUSIVE" in vs or not vs else "PASS",
                           mark))
        return 0

    def all_inconclusive(why):
        for c in "abcdefg":
            case(c, "INCONCLUSIVE", why)
        return finish()

    # ---- inputs
    serial = read(os.path.join(a.run, "serial.log"))
    runtxt = read(os.path.join(a.run, "run.txt"))
    build = read(a.build)
    if serial is None or runtxt is None or build is None or not serial or not runtxt or not build:
        print("E1.inputs=INCONCLUSIVE serial.log, run.txt or the build record is missing or empty%s" % mark)
        return all_inconclusive("the run's records are missing")
    rk = dict(l.split("=", 1) for l in runtxt.decode("utf-8", "replace").split("\n") if re.match(r"^\w+=", l))
    btext = build.decode("utf-8", "replace")
    bfiles = record_files(btext)
    rfiles = record_files(runtxt.decode("utf-8", "replace"))
    problems = []
    print("e1: serial.log sha256=%s bytes=%d; run.txt says sha256=%s bytes=%s; build record sha256=%s (run.txt: %s)" % (
        sha(serial), len(serial), rk.get("serial_sha256"), rk.get("serial_bytes"), sha(build),
        rk.get("build_record_sha256")))
    if rk.get("serial_sha256") != sha(serial) or rk.get("serial_bytes") != str(len(serial)):
        problems.append("serial.log is not the file run.txt records")
    if rk.get("build_record_sha256") != sha(build):
        problems.append("the build record is not the one run.txt names")
    if not re.search(r"^build_q1=OK$", btext, re.M) or not re.search(r"^trial=SAME$", btext, re.M):
        problems.append("the build record does not say build_q1=OK and trial=SAME")
    for role in ("e1_ifs", "e1_vmdk", "e1_disk"):
        if role not in bfiles or role not in rfiles or bfiles[role][1:] != rfiles[role][1:]:
            problems.append("the booted %s is not the build record's" % role)
    text = serial.decode("latin-1")
    secs, ended, dumps, done, sproblems = parse_serial(text)
    for prog in ("e1_srv", "e1_cli"):
        role = prog + "_bin"
        got = dumps.get(prog)
        ok = (got is not None and got[1] is not None and len(got[1]) == got[0] and role in bfiles and
              sha(got[1]) == bfiles[role][1] and len(got[1]) == bfiles[role][2])
        print("e1: guest dump of %s: %s; build record %s" % (
            prog, "none" if got is None else "bytes=%d sha256=%s" % (len(got[1] or b""), sha(got[1] or b"")),
            bfiles.get(role, "none")))
        if not ok:
            problems.append("the guest's %s is not the build record's binary" % prog)
    if problems:
        print("E1.inputs=INCONCLUSIVE %s%s" % ("; ".join(problems), mark))
        return all_inconclusive("the run is not tied to the committed code (E1.inputs)")
    print("E1.inputs=PASS serial.log, image and binaries are the records'%s" % mark)
    # ---- completeness
    missing = [s for s in ("e1_srv", "e1_cli", "e1_run") if s not in ended]
    if done != 1 or sproblems or missing:
        return all_inconclusive("the run did not complete: DONE lines %d, %s" % (
            done, "; ".join(sproblems + ["no ended section %s" % s for s in missing]) or "sections ok"))
    print("e1: e1_srv rc=%d e1_cli rc=%d; e1_run: %s" % (ended["e1_srv"], ended["e1_cli"],
                                                        " | ".join(secs["e1_run"])))
    W, D, summ, bad = [], [], [], []
    for l in secs["e1_srv"]:
        m = W_RE.match(l) or D_RE.match(l) or S_RE.match(l) or START_RE.match(l)
        if m is None:
            bad.append(l[:100])
        elif m.re is W_RE:
            g = m.groups()
            W.append({"seq": int(g[0]), "tick": int(g[1]), "bytes": int(g[2]), "delay": g[5], "due": g[6],
                      "outcome": g[7], "done": int(g[8]), "rc": int(g[9])})
        elif m.re is D_RE:
            g = m.groups()
            D.append({"in": int(g[2]), "out": int(g[3]), "recv": int(g[4]), "reply": int(g[6]), "outcome": g[7],
                      "rc": int(g[8])})
        elif m.re is S_RE:
            g = m.groups()
            summ.append({"eagain": int(g[3]), "w_dropped": int(g[4]), "d_dropped": int(g[5]), "end": g[7]})
    cli = []
    for l in secs["e1_cli"]:
        m = CLI_RE.match(l)
        if m is None:
            bad.append(l[:100])
        else:
            cli.append((m.group(1), kvs(m.group(2)), l))
    if bad or len(summ) != 1:
        return all_inconclusive("UNREADABLE: %d line(s) in no documented form (%s), %d SUMMARY lines" % (
            len(bad), " | ".join(bad[:3]), len(summ)))
    summ = summ[0]
    if summ["w_dropped"] or summ["d_dropped"]:
        return all_inconclusive("e1_srv dropped records (w_dropped=%d d_dropped=%d)" % (summ["w_dropped"],
                                                                                       summ["d_dropped"]))
    print("e1: e1_srv W=%d D=%d eagain=%d end=%s; e1_cli lines=%d" % (len(W), len(D), summ["eagain"], summ["end"],
                                                                    len(cli)))

    def w_of(n):
        got = [w for w in W if w["bytes"] == n]
        return got[0] if len(got) == 1 else ("ambiguous" if got else None)

    def at_due(w, delay):
        return (isinstance(w, dict) and w["outcome"] == "replied" and w["rc"] == 0 and w["delay"] == str(delay) and
                w["due"] == str(w["tick"] + delay) and w["done"] == w["tick"] + delay)

    def lines(c, **want):
        return [k for cc, k, _ in cli if cc == c and all(k.get(x) == str(v) for x, v in want.items())]

    def one(c, **want):
        got = lines(c, **want)
        return got[0] if len(got) == 1 else None

    def judge(name, needed, conds):
        """needed: the records the case needs (None = missing); conds: [(ok, text)]."""
        if any(x is None or x == "ambiguous" for x in needed):
            case(name, "INCONCLUSIVE", "a record the case needs is missing or ambiguous")
            return
        bad_ = [t for ok, t in conds if not ok]
        case(name, "FAIL" if bad_ else "PASS", "; ".join(bad_) if bad_ else "; ".join(t for _, t in conds))

    order = [9, 2, 6, 1, 8, 3, 7, 4]
    # (a)
    v, o, pa = one("a", size=96), one("a_other", size=64), [k for c, k, _ in cli if c == "a" and
                                                              "pending_after_other" in k]
    w96, w64 = w_of(96), w_of(64)
    judge("a", [v, o, w96, w64, pa[0] if len(pa) == 1 else None], [] if None in (v, o, pa[0] if pa else None) else [
        (v.get("ret") == "-1" and v.get("errno_name") == "EINTR", "victim ret=%s errno=%s" % (v.get("ret"),
                                                                                             v.get("errno_name"))),
        (isinstance(w96, dict) and w96["outcome"] == "unblocked" and w96["rc"] == 0,
         "W(96) %s" % (w96["outcome"] if isinstance(w96, dict) else w96)),
        (at_due(w64, 40) and o.get("ret") == "64", "the other write: W(64) at its due tick, client ret=%s" % o.get(
            "ret")),
        (pa[0].get("pending_after_other") == "0", "pending_after_other=%s" % pa[0].get("pending_after_other"))])
    # (b)
    bs = [k for c, k, _ in cli if c == "b" and "victim_status" in k]
    bs = bs[0] if len(bs) == 1 else None
    w97 = w_of(97)
    judge("b", [bs, w97], [] if bs is None else [
        (bs.get("victim_status") == "signaled:9", "child %s" % bs.get("victim_status")),
        (isinstance(w97, dict) and w97["outcome"] in ("unblocked", "lost"),
         "W(97) %s" % (w97["outcome"] if isinstance(w97, dict) else w97)),
        (bs.get("pending_after_kill") == "0", "pending_after_kill=%s" % bs.get("pending_after_kill"))])
    # (c)
    pb = [k for c, k, _ in cli if c == "c" and "pending_before_33rd" in k]
    pb = pb[0] if len(pb) == 1 else None
    c33, ca = one("c33", size=160), one("c_after", size=5)
    pool = [one("c", size=n) for n in range(128, 160)]
    wpool = [w_of(n) for n in range(128, 160)]
    w5 = w_of(5)
    need = [pb, c33, ca, w5] + pool + wpool
    judge("c", need, [] if any(x is None for x in [pb, c33, ca] + pool) else [
        (pb.get("pending_before_33rd") == "32", "pending_before_33rd=%s" % pb.get("pending_before_33rd")),
        (c33.get("ret") == "-1" and c33.get("errno_name") == "EAGAIN",
         "33rd ret=%s errno=%s" % (c33.get("ret"), c33.get("errno_name"))),
        (w_of(160) is None and summ["eagain"] == 1, "W records of 160 bytes: %s; eagain=%d" % (
            "none" if w_of(160) is None else "some", summ["eagain"])),
        (ca.get("ret") == "5" and isinstance(w5, dict) and w5["outcome"] == "replied", "after a slot freed: ret=%s" %
         ca.get("ret")),
        (all(p.get("ret") == p.get("size") for p in pool) and all(at_due(w, 150) for w in wpool),
         "the 32 writes returned their sizes, replied at their due ticks")])
    # (d)
    dl = [one("d", size=n) for n in range(8, 16)]
    wd = [w_of(n) for n in range(8, 16)]
    if all(isinstance(w, dict) for w in wd):
        by_seq = sorted(wd, key=lambda w: w["seq"])
        inv = sum(1 for i in range(len(by_seq)) for j in range(i + 1, len(by_seq)) if by_seq[i]["done"] >
                  by_seq[j]["done"])
        print("e1: (d) accept order by size: %s; reply ticks: %s; inversions=%d" % (
            [w["bytes"] for w in by_seq], [w["done"] for w in by_seq], inv))
    else:
        inv = None
    if inv == 0 and all(x is not None for x in dl):
        case("d", "INCONCLUSIVE", "no reply came out of accept order, so the case shows no out-of-order reply")
    else:
        judge("d", dl + wd, [] if any(x is None for x in dl) else [
            (all(x.get("ret") == x.get("size") for x in dl), "each returned its own size"),
            (all(at_due(w, order[w["bytes"] % 8]) for w in wd), "each replied at its due tick"),
            (bool(inv), "%s pair(s) replied out of accept order" % inv)])
    # (e)
    el = [one("e", **{"in": n}) for n in (1, 2)]
    de = [[x for x in D if x["in"] == n] for n in (1, 2)]
    de = [x[0] if len(x) == 1 else None for x in de]
    judge("e", el + de, [] if None in el + de else [
        (all(x.get("rc") == "0" and x.get("out") == str(n * 1000 + 7) for x, n in zip(el, (1, 2))),
         "client out=%s" % [x.get("out") for x in el]),
        (all(x["outcome"] == "replied" and x["out"] == x["in"] * 1000 + 7 for x in de), "server out=%s" % [
            x["out"] for x in de]),
        (all(x["reply"] - x["recv"] < 5000000 for x in de), "reply_ns - recv_ns = %s ns" % [
            x["reply"] - x["recv"] for x in de])])
    # (f)
    fl = [one("f", size=n) for n in (192, 193)]
    wf = [w_of(n) for n in (192, 193)]
    judge("f", fl + wf, [] if None in fl else [
        (all(x.get("ret") == "-1" and x.get("errno_name") == "EIO" for x in fl), "clients: %s" % [
            "%s/%s" % (x.get("ret"), x.get("errno_name")) for x in fl]),
        (all(isinstance(w, dict) and w["outcome"] == "end" for w in wf), "W outcomes %s" % [
            w["outcome"] if isinstance(w, dict) else w for w in wf]),
        (summ["end"] == "client", "end=%s" % summ["end"])])
    # (g)
    gl = one("g", size=65)
    w65 = w_of(65)
    judge("g", [gl, w65, w97], [] if gl is None else [
        (gl.get("ret") == "65", "ret=%s" % gl.get("ret")),
        (at_due(w65, 40), "W(65) at its own due tick (accept + 40)"),
        (isinstance(w65, dict) and isinstance(w97, dict) and w65["tick"] >= w97["done"],
         "accepted after the killed write was resolved")])
    return finish()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
