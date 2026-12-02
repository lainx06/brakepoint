"""T-07 NEXT 63 step 1: the read checks of the owner's build and block (S-02's form). Throwaway, not product code;
run with `python3 -I -B` from the repository root. It reads ~/t07-scratch/stop1 and the block's log under
build/run-block/, writes nothing, and prints one line per check, `readcheck=PASS (<n> checks)` or `readcheck=FAIL` last.
The facts it checks are NEXT 63's lines (docs/evidence/T-07/next-63.txt), as the owner pasted them to the lead.
Data, no check: the kernel log's I/O-error lines (R305) and the block's window on the kernel clock (an estimate from
/proc/uptime and the wall clock now; SP-02's lesson: journal and dmesg clocks differ)."""

import hashlib
import os
import re
import subprocess
import sys
import time

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
HOME = os.path.expanduser("~")
S = os.path.join(HOME, "t07-scratch", "stop1")
BUILD_SHA = "48507ce061ba878819d95c6a3a933d8e997a8c85cca4d65b1421ebd95ae0728c"
BLOCK_SHA = "32d4f18e016b30fe0f78bff179bd812d215269de0bb094022987f6e6be1a33ae"
LOG = os.path.join(REPO, "build", "run-block", BLOCK_SHA + "-20261202T000504Z.log")
HEAD = "ed099a004004d0a5e146cf0ce03d69d20c9cba99"
RUNS = {  # NEXT 63's facts per boot
    "t07n-20261202T000504Z": ("5befb21ac35dc83db56e0ac284318b552020f71aa983c8221a6d54440e2090a3", 3412805, None),
    "t07t1-20261202T000711Z": ("320dde40db5665738758f99b291bdad37a23cbd222e576fb1cef593e1be4f1ff", 69199685, 4),
    "t07t2-20261202T001724Z": ("48737e65cdccac52980092d18988ca1a33b5e1b62907c992e751b2128c196d15", 53249289, 3),
}
checks, fails = [], []


def ok(cond, what):
    checks.append(what)
    print("%s %s" % ("ok" if cond else "FAIL", what.replace(HOME, "~")))
    if not cond:
        fails.append(what)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def blob_sha(rev, path):
    return hashlib.sha256(subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (rev, path)], capture_output=True,
                                         check=True, timeout=60).stdout).hexdigest()


def kv(text):
    return dict(l.split("=", 1) for l in text.splitlines() if re.match(r"^[a-z_0-9]+=", l))


def main():
    # the build record
    rec = os.path.join(S, "records", "build-t07.txt")
    ok(os.path.isfile(rec) and sha(rec) == BUILD_SHA, "build record %s sha256 %s (NEXT 63)" % (rec, BUILD_SHA))
    text = open(rec, encoding="utf-8").read()
    lines = text.splitlines()
    ok(lines[-1] == "build_t07=OK", "the build record's last line is build_t07=OK")
    ok("commit=" + HEAD in lines, "the build record names commit %s" % HEAD)
    ok(lines.count("trial=SAME") == 1 and sum(l.startswith("trial=") for l in lines) == 1, "one trial=SAME line")
    ok("script_sha256=" + blob_sha(HEAD, "docs/evidence/T-07/build-t07.sh") in lines,
       "the build record's script_sha256 is build-t07.sh's blob at %s" % HEAD[:7])
    ok(any(l.startswith("trial_block=docs/evidence/S-02/q4b/build-q4b.sh lines 269-445 sha256=f9ac73a2") for l in lines),
       "the trial block line names f9ac73a2... (stop-1.md)")
    ok("t07n_t07t1_images_differ=t07/image t07/rows.txt t07/run-matrix " in lines and
       "t07t1_t07t2_images_differ=t07/image t07/rows.txt " in lines, "the images differ only in stage/t07's files")
    files = {m.group(1): (m.group(2), m.group(3), int(m.group(4))) for m in
             re.finditer(r"(?m)^file (\S+) (\S+) sha256=([0-9a-f]{64}) bytes=(\d+)$", text)}
    # the block's log
    ok(os.path.isfile(LOG), "the block log %s exists" % os.path.relpath(LOG, REPO))
    log = open(LOG, encoding="utf-8", errors="replace").read()
    print("data block_log sha256=%s bytes=%d" % (sha(LOG), os.path.getsize(LOG)))
    ok("== block-t07 summary: t07-run 1:t07n exit=0 2:t07t1 exit=0 3:t07t2 exit=0" in log, "the block's summary line")
    ok(re.search(r"(?m)^run-block: block exit=0$", log) is not None, "run-block: block exit=0")
    ok(re.search(r"(?m)^run-block: run-time check: PASS \(execs checked: 2784;", log) is not None,
       "run-block: run-time check: PASS (execs checked: 2784, NEXT 63)")
    ok("block-t07: HEAD %s" % HEAD[:7] in log, "the block ran at HEAD %s" % HEAD[:7])
    kept = LOG[:-len("-20261202T000504Z.log")] + ".sh"
    ok(os.path.isfile(kept) and sha(kept) == BLOCK_SHA == blob_sha(HEAD, "docs/evidence/T-07/block-t07.sh"),
       "the kept block file is HEAD's block-t07.sh (%s)" % BLOCK_SHA[:8])
    # each boot
    for run, (ssha, sbytes, kevs) in RUNS.items():
        d = os.path.join(S, "runs", run)
        rt = open(os.path.join(d, "run.txt"), encoding="utf-8").read()
        f = kv(rt)
        img = run.split("-")[0]
        ok(f.get("qemu_rc") == "0" and f.get("stop_how") == "guest" and f.get("done_lines") == "1",
           "%s: qemu_rc=0 stop_how=guest done_lines=1" % run)
        ok(f.get("serial_sha256") == ssha and f.get("serial_bytes") == str(sbytes), "%s: run.txt's serial hash and size are NEXT 63's" % run)
        sl = os.path.join(d, "serial.log")
        ok(sha(sl) == ssha and os.path.getsize(sl) == sbytes, "%s: serial.log is that file" % run)
        ok(f.get("repo_head") == HEAD and f.get("build_record_sha256") == BUILD_SHA and
           f.get("t07_run_sh_sha256") == blob_sha(HEAD, "docs/evidence/T-07/t07-run.sh"),
           "%s: repo_head, build record and t07-run.sh hashes" % run)
        for role in ("ifs", "vmdk", "disk"):
            m = re.search(r"(?m)^file %s_%s \S+ sha256=([0-9a-f]{64}) bytes=(\d+)$" % (img, role), rt)
            want = files.get("%s_%s" % (img, role))
            ok(m is not None and want is not None and (m.group(1), int(m.group(2))) == want[1:],
               "%s: the booted image's %s is the build record's" % (run, role))
        ref = open(os.path.join(d, "ref-qemu.txt")).read()
        mine = open(os.path.join(d, "qemu-line.txt")).read()
        norm = lambda s: re.sub(r"(build/run/[^/ ]+|~/t07-scratch/stop1/runs/[^/ ]+)/", "<run>/", s)  # noqa: E731
        ok(norm(ref) == norm(mine) and ref != mine, "%s: the QEMU line differs from T-04d's only in the run folder's paths" % run)
        wd = open(os.path.join(d, "qemu-word-diff.txt"), encoding="utf-8").read()
        changed = re.findall(r"\[-(.*?)-\]\{\+(.*?)\+\}", wd)
        ok(len(changed) == 5, "%s: the word diff changes 5 words (%d)" % (run, len(changed)))
        if kevs is not None:
            ex = open(os.path.join(d, "ktrace", "extract.txt")).read().splitlines()
            dec = open(os.path.join(d, "ktrace", "decode.txt")).read()
            ok(ex[-1] == "extract=OK" and sum(l.startswith("kev ") and l.endswith("match=yes") for l in ex) == kevs,
               "%s: extract=OK, %d .kev each matching its KTRACE line" % (run, kevs))
            ok(dec.count("same=yes") == kevs and "same=no" not in dec, "%s: %d decoded twice, same=yes" % (run, kevs))
            for l in ex:
                if l.startswith("kev "):
                    print("data %s %s" % (run, l))
            for l in dec.splitlines():
                if " same=yes " in l or l.startswith("traceprinter="):
                    print("data %s %s" % (run, l.replace(HOME, "~")))
        print("data %s start_utc=%s end_utc=%s" % (run, f.get("start_utc"), f.get("end_utc")))
    # R305: the kernel log's I/O-error lines, as data
    try:
        dm = subprocess.run(["dmesg"], capture_output=True, text=True, timeout=20).stdout.splitlines()
        io = [l for l in dm if re.search(r"(?i)i/o error|traps|segfault|general protection|fatal signal|hardware error|mce", l)]
        up = float(open("/proc/uptime").read().split()[0])
        now = time.time()
        t0 = time.mktime(time.strptime("2026-12-02T00:05:04", "%Y-%m-%dT%H:%M:%S")) - time.timezone
        t1 = time.mktime(time.strptime("2026-12-02T00:27:00", "%Y-%m-%dT%H:%M:%S")) - time.timezone
        k0, k1 = up - (now - t0), up - (now - t1)
        inwin = [l for l in io if re.match(r"^\[\s*([\d.]+)\]", l) and k0 <= float(re.match(r"^\[\s*([\d.]+)\]", l).group(1)) <= k1]
        print("data kernel_log lines=%d fault_or_io_error_lines=%d in_block_window=%d (window on the kernel clock, an "
              "estimate: %.1f .. %.1f s)" % (len(dm), len(io), len(inwin), k0, k1))
        for l in io[:10]:
            print("data kernel_log | %s" % l[:160])
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        print("data kernel_log not read (%s)" % e)
    print("readcheck=%s (%d checks)" % ("PASS" if not fails else "FAIL", len(checks)))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
