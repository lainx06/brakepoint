"""T-07b NEXT 71 step 1 (written for NEXT 70 step 1 by the previous session, not run there): the read checks of the
owner's build and block A, run 1 (S-02's and T-07's form, docs/evidence/T-07/readout/readcheck.py). Throwaway, not
product code; run with `python3 -I -B` from the repository root. It reads ~/t07b-scratch/e3a (the build record and the
run folder) and the block's files under build/run-block/, writes nothing, and prints one line per check, then
`readcheck=PASS (<n> checks)` or `readcheck=FAIL` last. The facts it checks are NEXT 70's lines, as the owner pasted
them to the lead (NEXT 70 as the previous session copied it: docs/evidence/T-07b/e3a/run1/next-70-copy.txt; NEXT 71,
docs/evidence/T-07b/next-71.txt, repeats the run's time, commit, folder and serial hash).
Also checked (plan section 2.8, its readout's A2 repeat): each od dump the autorun printed against the build record's
staged file line, and the dumps of ham, hamctrl and libham.so.2 against lines 51, 53 and 47 of the committed HAM
record. Data, no check: the kernel log's fault and I/O-error lines (R305), counted over the whole log (the block's
window on the kernel clock is not mapped: SP-02's lesson, journal and dmesg clocks differ), and NEXT 70's
"blockcheck PASS (6 run forms, 0 deferred)", which no file the block wrote holds."""

import hashlib
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", "..", ".."))
HOME = os.path.expanduser("~")
S = os.path.join(HOME, "t07b-scratch", "e3a")
RUN = "e3l-20261202T183854Z"
HEAD = "aba501dd2df6de458a7870724f1d4e6562fdedcb"
BUILD_SHA = "fd0cc9bfbfbe079f9eeec359b2cab314593318b357a2c7c7bc0ebe91c44eaa06"
BLOCK_SHA = "161a896153fc9ac1e419da9aebdb88ef8096e3019a5857b0cb9027e28f92bb36"
LOG = os.path.join(REPO, "build", "run-block", BLOCK_SHA + "-20261202T183854Z.log")
GUARD = os.path.join(REPO, "build", "run-block", BLOCK_SHA + "-20261202T183854Z-guard.txt")
SERIAL_SHA = "8b5cd48628a502cffc4be887ac8156a6233bff0d869b82e556cba3254b973f78"
SERIAL_BYTES = 2749173
HAMREC = "docs/evidence/T-07b/ham-install-20261201.txt"
# the dump name -> the build record's role of the staged file it must equal
DUMPS = {"bin/e3_launch": "e3l_staged_bin_e3_launch", "bin/e3_rows": "e3l_staged_bin_e3_rows",
         "bin/ham": "e3l_staged_bin_ham", "bin/hamctrl": "e3l_staged_bin_hamctrl", "bin/hog": "e3l_staged_bin_hog",
         "bin/lab_test": "e3l_staged_bin_lab_test", "bin/reference": "e3l_staged_bin_reference",
         "bin/runner": "e3l_staged_bin_runner", "bin/simd": "e3l_staged_bin_simd",
         "lib/libham.so.2": "e3l_staged_lib_libham.so.2", "e3/e3-ham.conf": "e3l_staged_conf",
         "e3/image": "e3l_staged_image_name", "e3/rows.txt": "e3l_staged_rows"}
A2 = {"bin/ham": 51, "bin/hamctrl": 53, "lib/libham.so.2": 47}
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


def blob(rev, path):
    return subprocess.run(["/usr/bin/git", "-C", REPO, "show", "%s:%s" % (rev, path)], capture_output=True,
                          check=True, timeout=60, stdin=subprocess.DEVNULL, env={"PATH": "/usr/bin:/bin"}).stdout


def kv(text):
    return dict(l.split("=", 1) for l in text.splitlines() if re.match(r"^[a-z_0-9]+=", l))


def dumps(lines):
    """{name: (declared size, bytes or None, the first line that is not od output)} of every DUMP section."""
    out, i = {}, 0
    while i < len(lines):
        m = re.match(r"^=== CRASHLAB DUMP BEGIN (\S+) (\d+)$", lines[i])
        if not m:
            i += 1
            continue
        name, size, data, bad = m.group(1), int(m.group(2)), bytearray(), None
        i += 1
        while i < len(lines) and lines[i] != "=== CRASHLAB DUMP END %s" % name:
            l = lines[i].strip()
            if l and re.fullmatch(r"[0-9a-f]{2}( [0-9a-f]{2})*", l):
                data += bytes.fromhex(l)
            elif l and bad is None:
                bad = "line %d: %s" % (i + 1, l[:80])
            i += 1
        out[name] = (size, bytes(data) if i < len(lines) else None, bad)
        i += 1
    return out


def main():
    # the build record
    rec = os.path.join(S, "records", "build-e3a.txt")
    ok(os.path.isfile(rec) and sha(rec) == BUILD_SHA, "build record %s sha256 %s (NEXT 70)" % (rec, BUILD_SHA))
    text = open(rec, encoding="utf-8").read()
    lines = text.splitlines()
    ok(lines[-1] == "build_e3a=OK", "the build record's last line is build_e3a=OK")
    ok("commit=" + HEAD in lines, "the build record names commit %s" % HEAD)
    ok("clone_ref_head=%s clone_ref_clean=yes" % HEAD in lines,
       "clone-ref at %s, clean (NEXT 70: aba501dd2df6)" % HEAD[:12])
    ok("script_sha256=" + hashlib.sha256(blob(HEAD, "docs/evidence/T-07b/build-e3a.sh")).hexdigest() in lines,
       "the build record's script_sha256 is build-e3a.sh's blob at %s (511ddc65..., NEXT 69's fix)" % HEAD[:7])
    ok(lines.count("trial=SAME") == 1 and sum(l.startswith("trial=") for l in lines) == 1, "one trial=SAME line")
    for k, v in (("trial_ifs_listing", "same"), ("trial_ifs_image_lines", "ok"), ("trial_ifs_files", "same"),
                 ("trial_build_date", "ok"), ("trial_build_files", "same"), ("trial_shadow", "ok")):
        ok(sum(l.startswith("ref: %s=%s " % (k, v)) for l in lines) == 1,
           "the trial's %s=%s (NEXT 70: listing same, image lines ok, files same, build.date ok, build files same, "
           "shadow ok)" % (k, v))
    ok(lines.count("a2_sdp=PASS") == 1, "one line a2_sdp=PASS (NEXT 69's fix)")
    ham_rec = blob(HEAD, HAMREC)
    ok("a2_record=%s sha256=%s" % (HAMREC, hashlib.sha256(ham_rec).hexdigest()) in lines,
       "the build record's a2_record is the committed HAM record (86573b18...)")
    ok(lines.count("e3l_secpol=open") == 1 and lines.count("e3l_controller=reference") == 1,
       "e3l_secpol=open and e3l_controller=reference, once each")
    files = {m.group(1): (m.group(2), m.group(3), int(m.group(4))) for m in
             re.finditer(r"(?m)^file (\S+) (\S+) sha256=([0-9a-f]{64}) bytes=(\d+)$", text)}
    # the block's files
    ok(os.path.isfile(LOG), "the block log %s exists" % os.path.relpath(LOG, REPO))
    log = open(LOG, encoding="utf-8", errors="replace").read()
    print("data block_log sha256=%s bytes=%d" % (sha(LOG), os.path.getsize(LOG)))
    print("data block_guard sha256=%s bytes=%d" % (sha(GUARD), os.path.getsize(GUARD)))
    ok("block-e3a: HEAD %s" % HEAD[:7] in log.splitlines(), "the block ran at HEAD %s" % HEAD[:7])
    ok("== block-e3a summary: e3a-run 1:e3l exit=0" in log.splitlines(), "the block's summary line (NEXT 70)")
    ok(re.search(r"(?m)^run-block: block exit=0$", log) is not None, "run-block: block exit=0")
    ok(re.search(r"(?m)^run-block: run-time check: PASS \(execs checked: 174; pinned QEMU programs traced "
                 r"\(locks/host-tools\.lock\): 2; .*killed 0 processes left by the block;", log) is not None,
       "run-block: run-time check: PASS (execs checked 174, pinned QEMU programs traced 2, killed 0; NEXT 70)")
    kept = os.path.join(REPO, "build", "run-block", BLOCK_SHA + ".sh")
    ok(os.path.isfile(kept) and sha(kept) == BLOCK_SHA ==
       hashlib.sha256(blob(HEAD, "docs/evidence/T-07b/block-e3a.sh")).hexdigest(),
       "the kept block file is HEAD's block-e3a.sh (%s, R335's listing)" % BLOCK_SHA[:8])
    print("data NEXT 70's 'blockcheck PASS (6 run forms, 0 deferred)': run-block prints it before the block; no file "
          "the block wrote holds it (block log lines with 'blockcheck': %d): not checked" % log.count("blockcheck"))
    # the run folder
    d = os.path.join(S, "runs", RUN)
    rt = open(os.path.join(d, "run.txt"), encoding="utf-8").read()
    f = kv(rt)
    ok(f.get("qemu_rc") == "0" and f.get("stop_how") == "guest" and f.get("done_lines") == "1",
       "%s: qemu_rc=0 stop_how=guest done_lines=1" % RUN)
    ok(f.get("serial_sha256") == SERIAL_SHA and f.get("serial_bytes") == str(SERIAL_BYTES),
       "%s: run.txt's serial hash and size are NEXT 70's" % RUN)
    sl = os.path.join(d, "serial.log")
    ok(sha(sl) == SERIAL_SHA and os.path.getsize(sl) == SERIAL_BYTES, "%s: serial.log is that file" % RUN)
    ok(f.get("image") == "e3l" and f.get("repo_head") == HEAD and f.get("build_record_sha256") == BUILD_SHA and
       f.get("e3a_run_sh_sha256") == hashlib.sha256(blob(HEAD, "docs/evidence/T-07b/e3a-run.sh")).hexdigest(),
       "%s: image e3l, repo_head, the build record's and e3a-run.sh's hashes" % RUN)
    for role in ("ifs", "vmdk", "disk"):
        m = re.search(r"(?m)^file e3l_%s \S+ sha256=([0-9a-f]{64}) bytes=(\d+)$" % role, rt)
        want = files.get("e3l_%s" % role)
        ok(m is not None and want is not None and (m.group(1), int(m.group(2))) == want[1:],
           "%s: the booted image's %s is the build record's" % (RUN, role))
    ref = open(os.path.join(d, "ref-qemu.txt")).read()
    mine = open(os.path.join(d, "qemu-line.txt")).read()
    norm = lambda s: re.sub(r"(build/run/[^/ ]+|~/t07b-scratch/e3a/runs/[^/ ]+)/", "<run>/", s)  # noqa: E731
    ok(norm(ref) == norm(mine) and ref != mine,
       "%s: the QEMU line differs from T-04d's only in the run folder's paths" % RUN)
    wd = open(os.path.join(d, "qemu-word-diff.txt"), encoding="utf-8").read()
    changed = re.findall(r"\[-(.*?)-\]\{\+(.*?)\+\}", wd)
    ok(len(changed) == 5, "%s: the word diff changes 5 words (%d; NEXT 70: the five paths only)" % (RUN, len(changed)))
    print("data %s start_utc=%s end_utc=%s" % (RUN, f.get("start_utc"), f.get("end_utc")))
    # the od dumps against the build record (plan 2.8)
    sl_lines = open(sl, "rb").read().decode("latin-1").split("\n")
    sl_lines = [l[:-1] if l.endswith("\r") else l for l in sl_lines]
    dm = dumps(sl_lines)
    ok(sorted(dm) == sorted(DUMPS), "%s: the dumps are exactly the 13 staged files (%d)" % (RUN, len(dm)))
    hamlines = ham_rec.decode("utf-8").split("\n")
    for name, role in sorted(DUMPS.items()):
        size, data, bad = dm.get(name, (None, None, "no dump"))
        want = files.get(role)
        got = (hashlib.sha256(data).hexdigest(), len(data)) if data is not None else None
        ok(bad is None and data is not None and want is not None and got == want[1:] and size == len(data),
           "%s: dump %s = the build record's %s (sha256 %s, %s bytes)%s" % (
               RUN, name, role, got[0][:16] + "..." if got else None, got[1] if got else None,
               "" if bad is None else "; " + bad))
        if name in A2:
            n = A2[name]
            m = re.fullmatch(r"([0-9a-f]{64})  (~?/\S+)", hamlines[n - 1])
            ok(m is not None and got is not None and got[0] == m.group(1),
               "%s: A2, dump %s = line %d of the committed HAM record" % (RUN, name, n))
    for name, blobpath in (("e3/rows.txt", "docs/evidence/T-07b/e3/rows-e3l.txt"),
                           ("e3/e3-ham.conf", "docs/evidence/T-07b/e3/e3-ham.conf")):
        data = dm.get(name, (None, None, None))[1]
        ok(data is not None and data == blob(HEAD, blobpath),
           "%s: dump %s is %s at %s" % (RUN, name, blobpath, HEAD[:7]))
    # R305: the kernel log's fault and I/O-error lines, as data
    try:
        km = subprocess.run(["dmesg"], capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL).stdout
        kl = km.splitlines()
        io = [l for l in kl if re.search(r"(?i)i/o error|traps|segfault|general protection|fatal signal|"
                                         r"hardware error|mce", l)]
        print("data kernel_log lines=%d fault_or_io_error_lines=%d (the whole log since the WSL boot; the block's "
              "window is not mapped onto the kernel clock)" % (len(kl), len(io)))
        for l in io[:10]:
            print("data kernel_log | %s" % l[:160])
    except (OSError, subprocess.SubprocessError) as e:
        print("data kernel_log not read (%s)" % e)
    print("readcheck=%s (%d checks)" % ("PASS" if not fails else "FAIL", len(checks)))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
