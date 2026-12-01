#!/usr/bin/env python3
"""throwaway, not product code (S-02 E8, R186). Stop Q5: docs/evidence/S-02/q3/readout_trials.py (ebde21b) with only
the synthetic record's last line (build_q5b=OK for build_q3=OK), the default --readout
(docs/evidence/S-02/scratch/e8q5_readout.py) and the default --out (build/s02/q5/trials) changed, so the 20 cases
try the Q5 copy of the readout. Below: q3's docstring, unchanged.

Stop Q3: the readout's trials on synthetic run folders.

Each case writes a build record and two run folders (e8a, e8b) under build/s02/q3/trials/<case>/ (refused if the
folder exists), each made from one good synthetic run with one change, runs
`python3 -I -B <readout> --trial --rev HEAD --run-a ... --run-b ... --build ...` and wants the E8a, E8b and E8 lines
it names. The synthetic logs have the forms e8_autorun.sh, lab_test, simd and e8_monitor.c print (stop-q3.md section
3); they are a try of the readout, never a record. --readout picks the file tried (a seeded mutant's copy too).
Stdlib only; no QEMU, no network, no AI. Prints one line per case and trials=PASS or trials=FAIL last.
Usage (repository root): python3 -I -B docs/evidence/S-02/q3/readout_trials.py [--readout <file>] [--out <dir>]
"""

import argparse
import hashlib
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
SIMD_PID = 20001
UNAPP = [30001, 30002]
PROBE = 40001
BINS = {"simd": b"\x7fELF simd", "runner": b"\x7fELF runner", "lab_test": b"\x7fELF lab_test e8",
        "reference": b"\x7fELF reference", "unapproved_client": b"\x7fELF unapproved", "e8_monitor": b"\x7fELF mon"}
LIBS = {"libsecpolev.so.1": b"\x7fELF libsecpolev"}
KEV = b"KEV-FILE-C9" * 50


def sha(b):
    return hashlib.sha256(b).hexdigest()


def od(b):
    return [" ".join("%02x" % c for c in b[i:i + 16]) for i in range(0, len(b), 16)]


def good(x):
    """The parts of one good run x (e8a or e8b), as a dict of lists and values the cases change."""
    rows = "C9" if x == "e8a" else "none"
    ev, seq = [], 0
    den = []
    for i, pid in enumerate([UNAPP[0]] * 16 + [UNAPP[1]] * 16):
        den.append("DENIED %d device=motor pid=%d type=default__unapproved result=EPERM writer_held=%d" % (
            2 + i, pid, 0 if i < 16 else 1))
    for pid in [UNAPP[0]] * 16 + [UNAPP[1]] * 16:
        seq += 1
        ev.append("EV seq=%d kind=custom_perm flags=0x1 denied=1 cycles=%d pid=%d name=unapproved_client "
                  "ptype=default__unapproved class=sim_motor perm=write otype=default info_rc=0 dropped=0" % (
                      seq, 1000 + seq, pid))
    seq += 1
    ev.append("EV seq=%d kind=custom_perm flags=0x1 denied=1 cycles=%d pid=%d name=boundary_probe ptype=default__ctl "
              "class=sim_ctl perm=open otype=default info_rc=0 dropped=0" % (seq, 1000 + seq, PROBE))
    seq += 1
    ev.append("EV seq=%d kind=custom_perm flags=0x0 denied=0 cycles=%d pid=50001 name=runner ptype=default "
              "class=sim_ctl perm=open otype=default info_rc=0 dropped=0" % (seq, 1000 + seq))
    seq += 1
    ev.append("EV seq=%d kind=path_attach flags=0x0 denied=0 cycles=%d pid=%d name=simd ptype=default "
              "path=/dev/sim/motor status=1 info_rc=0 dropped=0" % (seq, 1000 + seq, SIMD_PID))
    seq += 1
    ev.append("EV seq=%d kind=ability flags=0x1 denied=1 cycles=%d pid=%d name=boundary_probe ptype=default__ctl "
              "aid=12 ability=spawn_setuid aflags=0x1 start=0 end=0 info_rc=0 dropped=0" % (seq, 1000 + seq, PROBE))
    return {
        "x": x, "rows": rows, "secpolgen": "absent",
        "env_extra": [],
        "dumps": dict(BINS, **LIBS), "extra_dump": None,
        "start": ["E8MON start pid=900 prio=10 sched=2 buffers=64 flush_ms=100 cycles_per_sec=1000000000",
                  "E8MON init rc=0 errno=0(0)", "E8MON ready"],
        "ktrace_rows_line": "KTRACE-ROWS %s" % rows,
        "ktrace_row": ["KTRACE row=C9 state=ok tracelogger_exit=0 kev_bytes=%d kev_sha256=%s tracelogger_sha256=%s" % (
            len(KEV), sha(KEV), "e" * 64)] if x == "e8a" else [],
        "ktrace_log": [],
        "tests": ["TEST C9 PASS reference_F4_unapproved_refused denied=32 denied_ctl=0",
                  "TESTS total=15 pass=15 fail=0 inconclusive=0"],
        "c9": den, "i1": ["DENIED 5 device=ctl pid=%d type=default__ctl result=EPERM writer_held=0" % PROBE],
        "kdump": KEV if x == "e8a" else None,
        "mon_init": ["E8MON start pid=900 prio=10 sched=2 buffers=64 flush_ms=100 cycles_per_sec=1000000000",
                     "E8MON init rc=0 errno=0(0)", "E8MON ready"],
        "ev": ev,
        "ab": ["AB ptype=default ability=prot_exec denied=0 count=120",
               "AB ptype=default__ctl ability=spawn_setuid denied=1 count=1"],
        "stop": "E8MON stop signal=15 flush_rc=0 shutdown_rc=0 shutdown_errno=0(0)",
        "end": "E8MON end how=end events=%d custom=34 custom_denied=33 path=1 ability=121 ability_denied=1 other=0 "
               "dropped_last=0 dropped_after_end=0 ab_overflow=0" % len(ev),
        "mon_rc": 0, "mon_ended": True,
        "run": "e8_monitor rc=0 how=term",
        "done": 1,
        "serial_tamper": False, "image_name": x,
    }


def serial_of(p):
    L = ["", "=== CRASHLAB BEGIN env", "profile: lab (E8 scratch image)", "e8 ktrace-rows: %s" % p["rows"],
         "e8 secpolgenerate: %s" % p["secpolgen"], "e8 boot libraries: /proc/boot/libsecpol.so.1 "
         "/proc/boot/libgcc_s.so.1 "] + p["env_extra"] + ["=== CRASHLAB END env rc=0"]
    dumps = dict(p["dumps"])
    if p["extra_dump"]:
        dumps[p["extra_dump"][0]] = p["extra_dump"][1]
    for n in sorted(dumps):
        L += ["=== CRASHLAB DUMP BEGIN %s %d" % (n, len(dumps[n]))] + od(dumps[n]) + ["=== CRASHLAB DUMP END %s" % n]
    L += ["=== CRASHLAB BEGIN e8_start", "e8_monitor pid=900 waited_s=1"] + p["start"] + [
        "=== CRASHLAB END e8_start rc=0", "=== CRASHLAB BEGIN sshd_disable", "sshd pids: none",
        "=== CRASHLAB END sshd_disable rc=0", "=== CRASHLAB BEGIN lab_test", p["ktrace_rows_line"]]
    L += p["ktrace_log"] + p["ktrace_row"] + p["tests"] + ["=== CRASHLAB END lab_test rc=0"]
    L += ["=== CRASHLAB BEGIN simd.C9", "SCENARIO f4"] + p["c9"] + ["=== CRASHLAB END simd.C9 rc=0"]
    L += ["=== CRASHLAB BEGIN simd.I1"] + p["i1"] + ["=== CRASHLAB END simd.I1 rc=0"]
    if p["kdump"] is not None:
        L += ["=== CRASHLAB KDUMP BEGIN C9 %d" % len(p["kdump"])] + od(p["kdump"]) + ["=== CRASHLAB KDUMP END C9"]
    L += ["=== CRASHLAB BEGIN e8_monitor"] + p["mon_init"] + p["ev"] + p["ab"] + [l for l in (p["stop"], p["end"]) if l]
    if p["mon_ended"]:
        L += ["=== CRASHLAB END e8_monitor rc=%d" % p["mon_rc"]]
    L += ["=== CRASHLAB BEGIN e8_run", p["run"], "=== CRASHLAB END e8_run rc=0"]
    L += ["=== CRASHLAB DONE rc=0"] * p["done"] + ["# "]
    return ("\r\n".join(L) + "\r\n").encode("latin-1")


def write_case(root, pa, pb, build_edit=None):
    os.makedirs(root)
    img = {x: {"ifs": b"IFS-" + x.encode(), "vmdk": b"VMDK-" + x.encode(), "disk": b"DISK-" + x.encode()}
           for x in ("e8a", "e8b")}
    bl = ["build-q3: S-02 stop Q3 owner build (no QEMU) [TRIAL]", "trial=SAME"]
    for x, p in (("e8a", pa), ("e8b", pb)):
        for n, b in sorted(dict(BINS, **LIBS).items()):
            kind = "lib" if n in LIBS else "bin"
            bl.append("file %s_staged_%s_%s image-%s/stage/%s/%s sha256=%s bytes=%d" % (x, kind, n, x, kind, n, sha(b),
                                                                                      len(b)))
        for r, b in img[x].items():
            bl.append("file %s_%s image-%s/output/%s sha256=%s bytes=%d" % (x, r, x, r, sha(b), len(b)))
    bl += ["file e8_monitor_bin e8-bin/e8_monitor sha256=%s bytes=%d" % (sha(BINS["e8_monitor"]),
                                                                        len(BINS["e8_monitor"])),
           "file e8_lab_test_bin e8-bin/lab_test sha256=%s bytes=%d" % (sha(BINS["lab_test"]), len(BINS["lab_test"])),
           "file e8_libsecpolev e8-bin/libsecpolev.so.1 sha256=%s bytes=%d" % (sha(LIBS["libsecpolev.so.1"]),
                                                                             len(LIBS["libsecpolev.so.1"])),
           "build_q5b=OK"]
    btext = "\n".join(bl) + "\n"
    if build_edit:
        btext = build_edit(btext)
    build = os.path.join(root, "build-q3.txt")
    open(build, "w").write(btext)
    bsha = sha(btext.encode())
    dirs = {}
    for x, p in (("e8a", pa), ("e8b", pb)):
        d = os.path.join(root, "%s-20261130T000000Z" % x)
        os.makedirs(d)
        s = serial_of(p)
        open(os.path.join(d, "serial.log"), "wb").write(s)
        rl = ["e8-run: S-02 E8 run record [TRIAL]", "run=%s" % os.path.basename(d), "image=%s" % p["image_name"],
              "build_record_sha256=%s" % bsha]
        for r, b in img[x].items():
            rl.append("file %s_%s runs/%s/image/output/%s sha256=%s bytes=%d" % (x, r, os.path.basename(d), r, sha(b),
                                                                               len(b)))
        rl += ["serial_sha256=%s" % (sha(s) if not p["serial_tamper"] else "0" * 64), "serial_bytes=%d" % len(s)]
        open(os.path.join(d, "run.txt"), "w").write("\n".join(rl) + "\n")
        dirs[x] = d
    return build, dirs["e8a"], dirs["e8b"]


def cases():
    def c(tag, what, ea, eb, e8, fa=None, fb=None, be=None):
        return tag, what, ea, eb, e8, fa, fb, be

    def setp(**kw):
        def f(p):
            p.update(kw)
        return f

    def drop_ev(p):
        p["ev"] = p["ev"][1:]

    def extra_ctl(p):
        p["ev"].append(p["ev"][32].replace("seq=33 ", "seq=99 "))

    def dropped3(p):
        p["ev"][5] = p["ev"][5].replace("dropped=0", "dropped=3")

    def killed(p):
        p.update(stop="", end="", mon_ended=False, run="e8_monitor rc=137 how=killed_after_30s")
        p["ab"] = []

    def pid_simd(p):
        p["ev"] = [e.replace("pid=%d name=unapproved_client" % UNAPP[1], "pid=%d name=simd" % SIMD_PID) for e in p["ev"]]

    def unread(p):
        p["ev"].append("EV seq=x kind=custom_perm garbled")

    def nokdump(p):
        p["kdump"] = None

    def wrongdump(p):
        p["dumps"] = dict(p["dumps"], simd=b"\x7fELF other")

    def ktrace_in_b(p):
        p["ktrace_row"] = ["KTRACE row=C9 state=ok tracelogger_exit=0 kev_bytes=1 kev_sha256=%s" % ("a" * 64)]

    def tlfail(p):
        p["ktrace_row"] = ["KTRACE row=C9 state=start_failed tracelogger_exit=1 kev_bytes=-1 kev_sha256=none"]
        p["ktrace_log"] = ["KTRACE-LOG C9 tracelogger: failed to attach to /dev/name/local/_tracelog"]
        p["kdump"] = None

    def initfail(p):
        p["mon_init"] = p["mon_init"][:1] + ["E8MON init rc=-1 errno=16(EBUSY)"]
        p["start"] = p["mon_init"]
        p["ev"], p["ab"] = [], []
        p.update(stop="", end="E8MON end how=init_failed events=0 custom=0 custom_denied=0 path=0 ability=0 "
                 "ability_denied=0 other=0 dropped_last=0 dropped_after_end=0 ab_overflow=0", mon_rc=1,
                 run="e8_monitor rc=1 how=ended_before_term")

    def howerr(p):
        p["end"] = p["end"].replace("how=end", "how=error")
        p["mon_rc"] = 1
        p["run"] = "e8_monitor rc=1 how=term"

    return [
        c("T1", "both runs good", "PASS", "PASS", "PASS"),
        c("T2", "e8a: C9's tracelogger did not start beside the monitor", "FAIL", "PASS", "FAIL", fa=tlfail),
        c("T3", "e8a: secpolev_init() EBUSY", "FAIL", "PASS", "FAIL", fa=initfail),
        c("T4", "e8a: one C9 DENIED line has no event", "FAIL", "PASS", "FAIL", fa=drop_ev),
        c("T5", "e8a: one denied sim_ctl:open event more than ctl lines", "FAIL", "PASS", "FAIL", fa=extra_ctl),
        c("T6", "e8a: an event read dropped=3", "FAIL", "PASS", "FAIL", fa=dropped3),
        c("T7", "e8a: the monitor was killed after 30 s (no END)", "FAIL", "PASS", "FAIL", fa=killed),
        c("T8", "e8a: the stream ended with ERROR", "FAIL", "PASS", "FAIL", fa=howerr),
        c("T9", "e8a: serial.log is not run.txt's", "INCONCLUSIVE", "PASS", "INCONCLUSIVE",
          fa=setp(serial_tamper=True)),
        c("T10", "e8a: a dumped simd is not the staged one", "INCONCLUSIVE", "PASS", "INCONCLUSIVE", fa=wrongdump),
        c("T11", "e8a: no DONE line", "INCONCLUSIVE", "PASS", "INCONCLUSIVE", fa=setp(done=0)),
        c("T12", "e8b: a KTRACE row line", "PASS", "INCONCLUSIVE", "PASS", fb=ktrace_in_b),
        c("T13", "e8a: an UNREADABLE monitor line", "INCONCLUSIVE", "PASS", "INCONCLUSIVE", fa=unread),
        c("T14", "e8a: state=ok but no C9 dump", "INCONCLUSIVE", "PASS", "INCONCLUSIVE", fa=nokdump),
        c("T15", "e8a: the second client's events carry simd's pid", "FAIL", "PASS", "FAIL", fa=pid_simd),
        c("T16", "e8b alone fails (init): E8 is E8a's", "PASS", "FAIL", "PASS", fb=initfail),
        c("T17", "e8a: a dump of a file the record did not stage", "INCONCLUSIVE", "PASS", "INCONCLUSIVE",
          fa=setp(extra_dump=("stray", b"\x00stray"))),
        c("T18", "e8a: run.txt names image e8b", "INCONCLUSIVE", "PASS", "INCONCLUSIVE", fa=setp(image_name="e8b")),
        c("T19", "e8a: secpolgenerate present", "INCONCLUSIVE", "PASS", "INCONCLUSIVE", fa=setp(secpolgen="present")),
        c("T20", "the record does not say trial=SAME", "INCONCLUSIVE", "INCONCLUSIVE", "INCONCLUSIVE",
          be=lambda t: t.replace("trial=SAME\n", "trial=DIFFERS\n")),
    ]


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--readout", default="docs/evidence/S-02/scratch/e8q5_readout.py")
    ap.add_argument("--out", default="build/s02/q5/trials")
    a = ap.parse_args()
    me = open(os.path.realpath(__file__), "rb").read()
    print("trials: script sha256=%s readout %s sha256=%s" % (sha(me), a.readout, sha(open(a.readout, "rb").read())))
    if os.path.exists(a.out):
        print("trials: STOPPED: %s exists" % a.out)
        return 1
    oks = []
    for tag, what, ea, eb, e8, fa, fb, be in cases():
        pa, pb = good("e8a"), good("e8b")
        if fa:
            fa(pa)
        if fb:
            fb(pb)
        build, da, db = write_case(os.path.join(a.out, tag), pa, pb, be)
        p = subprocess.run([sys.executable, "-I", "-B", a.readout, "--trial", "--rev", "HEAD", "--run-a", da,
                            "--run-b", db, "--build", build], stdin=subprocess.DEVNULL, capture_output=True,
                           timeout=120)
        out = p.stdout.decode("utf-8", "replace")
        open(os.path.join(a.out, tag, "readout.txt"), "w").write(out + p.stderr.decode("utf-8", "replace"))
        got = {}
        for k in ("E8a", "E8b"):
            m = re.findall(r"^%s=(PASS|FAIL|INCONCLUSIVE) \(TRIAL: not a record\)$" % k, out, re.M)
            got[k] = m[0] if len(m) == 1 else "%d lines" % len(m)
        m = re.findall(r"^E8=(PASS|FAIL|INCONCLUSIVE) \(E8a's verdict", out, re.M)
        got["E8"] = m[0] if len(m) == 1 else "%d lines" % len(m)
        ok = p.returncode == 0 and got == {"E8a": ea, "E8b": eb, "E8": e8} and not p.stderr
        oks.append(ok)
        print("trial.%s=%s %s: wants E8a=%s E8b=%s E8=%s; got %s %s %s, exit %d%s" % (
            tag, "PASS" if ok else "FAIL", what, ea, eb, e8, got["E8a"], got["E8b"], got["E8"], p.returncode,
            "" if not p.stderr else "; stderr: " + p.stderr.decode("utf-8", "replace").strip()[-200:]))
    v = "PASS" if all(oks) else "FAIL"
    print("trials=%s (%d cases)" % (v, len(oks)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
