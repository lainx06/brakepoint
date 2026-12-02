"""T-07b NEXT 76 step 1: the read checks of the owner's build and block B (E3's run): block A run 2's
docs/evidence/T-07b/e3a/run2/readcheck.py with block B's facts (S-02's and T-07's form). Throwaway, not product code;
run with `python3 -I -B` from the repository root. It reads ~/t07b-scratch/e3b (the build record and the run folder)
and the block's files under build/run-block/, writes nothing, and prints one line per check, then
`readcheck=PASS (<n> checks)` or `readcheck=FAIL` last. The facts it checks are NEXT 76's lines
(docs/evidence/T-07b/next-76.txt), as the owner pasted them to the lead.
Also checked (plan section 2.8, its readout's A2 repeat): each od dump the autorun printed against the build record's
staged file line, and the dumps of ham, hamctrl and libham.so.2 against lines 51, 53 and 47 of the committed HAM
record. Added for block B (stricter; the assumptions NEXT 76 names for e3.md): the build record's policy part line
(R340's P1 and R342's two statements), its staged policy equal to the lab's policy then e3-type-b.txt at HEAD, its
mkqnximage line with --secpol=secure and rc 0; run.txt's QEMU 8.2.2, accel=tcg, and a QEMU line with -smp 2 -m 1G
-accel tcg and no -icount; the guest's env section saying `secpolgenerate: absent`. Data, no check: the kernel log's
fault and I/O-error lines (R305), counted over the whole log (the block's window on the kernel clock is not mapped:
SP-02's lesson, journal and dmesg clocks differ), and NEXT 76's "blockcheck PASS (6 run forms, 0 deferred)", which no
file the block wrote holds."""

import hashlib
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", "..", ".."))
HOME = os.path.expanduser("~")
S = os.path.join(HOME, "t07b-scratch", "e3b")
RUN = "e3-20261202T225251Z"
HEAD = "90e3e1f3e178cc3f7f78536208cf4387cb2de3eb"
BUILD_SHA = "01bdedd8bf6d071d8626f40c85b6e25bc6e318555dd160a37e38a1fa860b9477"
BLOCK_SHA = "73d7fbb6dda1990e66393c67d0b524e54d76be18ca369cc93772c0d799442982"
LOG = os.path.join(REPO, "build", "run-block", BLOCK_SHA + "-20261202T225251Z.log")
GUARD = os.path.join(REPO, "build", "run-block", BLOCK_SHA + "-20261202T225251Z-guard.txt")
SERIAL_SHA = "d744cc152cc3d14db88f231e6a27159e219ebd0ebd70d720f434f3c8ea660bb3"
SERIAL_BYTES = 3003678
HAMREC = "docs/evidence/T-07b/ham-install-20261201.txt"
PART = ("e3_part=R340's P1 and R342's two statements: docs/evidence/T-07b/e3/e3-type-b.txt lines 8-45 = "
        "docs/evidence/T-07b/read-stop.md lines 159-196, lines 46-47 = R342's; statements: 39 lines")
# the dump name -> the build record's role of the staged file it must equal
DUMPS = {"bin/e3_launch": "e3_staged_bin_e3_launch", "bin/e3_rows": "e3_staged_bin_e3_rows",
         "bin/ham": "e3_staged_bin_ham", "bin/hamctrl": "e3_staged_bin_hamctrl", "bin/hog": "e3_staged_bin_hog",
         "bin/lab_test": "e3_staged_bin_lab_test", "bin/reference": "e3_staged_bin_reference",
         "bin/runner": "e3_staged_bin_runner", "bin/simd": "e3_staged_bin_simd",
         "lib/libham.so.2": "e3_staged_lib_libham.so.2", "e3/e3-ham.conf": "e3_staged_conf",
         "e3/image": "e3_staged_image_name", "e3/rows.txt": "e3_staged_rows"}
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
    rec = os.path.join(S, "records", "build-e3b.txt")
    ok(os.path.isfile(rec) and sha(rec) == BUILD_SHA, "build record %s sha256 %s (NEXT 76)" % (rec, BUILD_SHA))
    text = open(rec, encoding="utf-8").read()
    lines = text.splitlines()
    ok(lines[-1] == "build_e3b=OK", "the build record's last line is build_e3b=OK")
    ok("commit=" + HEAD in lines, "the build record names commit %s" % HEAD)
    ok("clone_ref_head=%s clone_ref_clean=yes" % HEAD in lines,
       "clone-ref at %s, clean (NEXT 76: 90e3e1f3e178)" % HEAD[:12])
    ok("script_sha256=" + hashlib.sha256(blob(HEAD, "docs/evidence/T-07b/build-e3b.sh")).hexdigest() in lines,
       "the build record's script_sha256 is build-e3b.sh's blob at %s (e7c10aff..., NEXT 75's)" % HEAD[:7])
    ok(lines.count("trial=SAME") == 1 and sum(l.startswith("trial=") for l in lines) == 1, "one trial=SAME line")
    for k, v in (("trial_ifs_listing", "same"), ("trial_ifs_image_lines", "ok"), ("trial_ifs_files", "same"),
                 ("trial_build_date", "ok"), ("trial_build_files", "same"), ("trial_shadow", "ok")):
        ok(sum(l.startswith("ref: %s=%s " % (k, v)) for l in lines) == 1,
           "the trial's %s=%s (NEXT 76: listing same, image lines ok, files same, build.date ok, build files same, "
           "shadow ok)" % (k, v))
    ok(lines.count("a2_sdp=PASS") == 1, "one line a2_sdp=PASS")
    ham_rec = blob(HEAD, HAMREC)
    ok("a2_record=%s sha256=%s" % (HAMREC, hashlib.sha256(ham_rec).hexdigest()) in lines,
       "the build record's a2_record is the committed HAM record (86573b18...)")
    ok(lines.count("e3_secpol=secure") == 1 and sum(l.startswith("e3_secpol=") for l in lines) == 1
       and lines.count("e3_controller=reference") == 1, "e3_secpol=secure and e3_controller=reference, once each")
    ok(lines.count(PART) == 1 and sum(l.startswith("e3_part=") for l in lines) == 1,
       "one e3_part= line, R340's P1 and R342's two statements, 39 statement lines (R342, NEXT 75)")
    files = {m.group(1): (m.group(2), m.group(3), int(m.group(4))) for m in
             re.finditer(r"(?m)^file (\S+) (\S+) sha256=([0-9a-f]{64}) bytes=(\d+)$", text)}
    pol = blob(HEAD, "target/secpol/lab-policy.txt") + blob(HEAD, "docs/evidence/T-07b/e3/e3-type-b.txt")
    ok(files.get("e3_staged_policy", (None, None, None))[1:] == (hashlib.sha256(pol).hexdigest(), len(pol)),
       "the staged policy is the lab's policy then e3-type-b.txt at %s (sha256 %s..., %d bytes)" % (
           HEAD[:7], hashlib.sha256(pol).hexdigest()[:16], len(pol)))
    mk = [l for l in lines if l.startswith("cmd mkqnximage-e3: ")]
    ok(len(mk) == 1 and mk[0].split().count("--secpol=secure") == 1 and "--secpol=open" not in mk[0]
       and lines.count("rc mkqnximage-e3=0") == 1,
       "one mkqnximage-e3 line, with --secpol=secure and no --secpol=open, rc 0 (NEXT 76: '5. image e3' passed, the "
       "enforcing policy with R342's statements compiled)")
    # the block's files
    ok(os.path.isfile(LOG), "the block log %s exists" % os.path.relpath(LOG, REPO))
    log = open(LOG, encoding="utf-8", errors="replace").read()
    print("data block_log sha256=%s bytes=%d" % (sha(LOG), os.path.getsize(LOG)))
    print("data block_guard sha256=%s bytes=%d" % (sha(GUARD), os.path.getsize(GUARD)))
    ok("block-e3b: HEAD %s" % HEAD[:7] in log.splitlines(), "the block ran at HEAD %s" % HEAD[:7])
    ok("== block-e3b summary: e3b-run 1:e3 exit=0" in log.splitlines(), "the block's summary line (NEXT 76)")
    ok(re.search(r"(?m)^run-block: block exit=0$", log) is not None, "run-block: block exit=0")
    ok(re.search(r"(?m)^run-block: run-time check: PASS \(execs checked: 195; pinned QEMU programs traced "
                 r"\(locks/host-tools\.lock\): 2; .*killed 0 processes left by the block;", log) is not None,
       "run-block: run-time check: PASS (execs checked 195, pinned QEMU programs traced 2, killed 0; NEXT 76)")
    kept = os.path.join(REPO, "build", "run-block", BLOCK_SHA + ".sh")
    ok(os.path.isfile(kept) and sha(kept) == BLOCK_SHA ==
       hashlib.sha256(blob(HEAD, "docs/evidence/T-07b/block-e3b.sh")).hexdigest(),
       "the kept block file is HEAD's block-e3b.sh (%s, R343's listing)" % BLOCK_SHA[:8])
    print("data NEXT 76's 'blockcheck PASS (6 run forms, 0 deferred)': run-block prints it before the block; no file "
          "the block wrote holds it (block log lines with 'blockcheck': %d): not checked" % log.count("blockcheck"))
    # the run folder
    d = os.path.join(S, "runs", RUN)
    rt = open(os.path.join(d, "run.txt"), encoding="utf-8").read()
    f = kv(rt)
    ok(f.get("qemu_rc") == "0" and f.get("stop_how") == "guest" and f.get("done_lines") == "1",
       "%s: qemu_rc=0 stop_how=guest done_lines=1" % RUN)
    ok(f.get("serial_sha256") == SERIAL_SHA and f.get("serial_bytes") == str(SERIAL_BYTES),
       "%s: run.txt's serial hash and size are NEXT 76's" % RUN)
    sl = os.path.join(d, "serial.log")
    ok(sha(sl) == SERIAL_SHA and os.path.getsize(sl) == SERIAL_BYTES, "%s: serial.log is that file" % RUN)
    ok(f.get("image") == "e3" and f.get("repo_head") == HEAD and f.get("build_record_sha256") == BUILD_SHA and
       f.get("e3b_run_sh_sha256") == hashlib.sha256(blob(HEAD, "docs/evidence/T-07b/e3b-run.sh")).hexdigest(),
       "%s: image e3, repo_head, the build record's and e3b-run.sh's hashes" % RUN)
    ql = f.get("qemu_line", "")
    ok(re.search(r"version=QEMU emulator version 8\.2\.2 ", f.get("qemu", "")) is not None and f.get("accel") == "tcg"
       and " -smp 2 -m 1G -accel tcg " in ql and "icount" not in ql,
       "%s: QEMU 8.2.2, accel=tcg, the QEMU line with -smp 2 -m 1G -accel tcg and no -icount (e3.md's assumptions)"
       % RUN)
    print("data %s qemu=%s" % (RUN, f.get("qemu", "").replace(HOME, "~")))
    print("data %s host_os=%s" % (RUN, f.get("host_os")))
    for role in ("ifs", "vmdk", "disk"):
        m = re.search(r"(?m)^file e3_%s \S+ sha256=([0-9a-f]{64}) bytes=(\d+)$" % role, rt)
        want = files.get("e3_%s" % role)
        ok(m is not None and want is not None and (m.group(1), int(m.group(2))) == want[1:],
           "%s: the booted image's %s is the build record's" % (RUN, role))
    ref = open(os.path.join(d, "ref-qemu.txt")).read()
    mine = open(os.path.join(d, "qemu-line.txt")).read()
    norm = lambda s: re.sub(r"(build/run/[^/ ]+|~/t07b-scratch/e3b/runs/[^/ ]+)/", "<run>/", s)  # noqa: E731
    ok(norm(ref) == norm(mine) and ref != mine,
       "%s: the QEMU line differs from T-04d's only in the run folder's paths" % RUN)
    wd = open(os.path.join(d, "qemu-word-diff.txt"), encoding="utf-8").read()
    changed = re.findall(r"\[-(.*?)-\]\{\+(.*?)\+\}", wd)
    ok(len(changed) == 5, "%s: the word diff changes 5 words (%d; NEXT 76: the five paths only)" % (RUN, len(changed)))
    print("data %s start_utc=%s end_utc=%s" % (RUN, f.get("start_utc"), f.get("end_utc")))
    # the od dumps against the build record (plan 2.8)
    sl_lines = open(sl, "rb").read().decode("latin-1").split("\n")
    sl_lines = [l[:-1] if l.endswith("\r") else l for l in sl_lines]
    env = [l for l in sl_lines if l.startswith("secpolgenerate: ")]
    ok(env == ["secpolgenerate: absent"], "%s: the guest's env section says secpolgenerate: absent, once" % RUN)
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
    for name, blobpath in (("e3/rows.txt", "docs/evidence/T-07b/e3/rows-e3.txt"),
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
