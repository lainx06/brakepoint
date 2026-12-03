"""T-07b NEXT 82 step 1: the read checks of the owner's build and the F8 block (stop 3b's run): E3's
docs/evidence/T-07b/e3/run/readcheck.py with this block's facts, and T-07's docs/evidence/T-07/readout/readcheck.py's
per-boot and kernel-trace checks. Throwaway, not product code; run with `python3 -I -B` from the repository root. It
reads ~/t07b-scratch/stop3 (the build record and the two run folders) and the block's files under build/run-block/,
writes nothing, and prints one line per check, then `readcheck=PASS (<n> checks)` or `readcheck=FAIL` last. The facts
it checks are NEXT 82's lines (docs/evidence/T-07b/next-82.txt), as the owner pasted them to the lead.
Also checked (E3's form): each od dump the autorun printed against the build record's staged file line (and the
scenarios, row lists and HAM configuration against their blobs at HEAD), the dumps of ham, hamctrl and libham.so.2
against lines 51, 53 and 47 of the committed HAM record, the staged policy equal to target/secpol/lab-policy.txt at
HEAD (the Makefile's matrix profile stages it), each image's mkqnximage line with --secpol=secure and rc 0, run.txt's
QEMU 8.2.2, accel=tcg and a QEMU line with -smp 2 -m 1G -accel tcg and no -icount, and the guest's env section saying
`secpolgenerate: absent`. Data, no check: the kernel log's fault and I/O-error lines (R305), counted over the whole log
(the block's window is not mapped onto the kernel clock: SP-02's lesson), and NEXT 82's "blockcheck PASS (8 run forms,
1 deferred: "$TP")", which no file the block wrote holds (it is checked only if the log holds it)."""

import hashlib
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", "..", ".."))
HOME = os.path.expanduser("~")
S = os.path.join(HOME, "t07b-scratch", "stop3")
HEAD = "9a5e762c654d0160526bc71a251407c918f85ba7"
BUILD_SHA = "98839181bad2e4409c4da3be40d31f3445083e7bbd00453775bc6e47533d2492"
BLOCK_SHA = "47b6b0a417f63917593fd16428fc59d05e1246d4cdfc3ad9c6a79b6ce71be067"
STAMP = "20261203T191251Z"
LOG = os.path.join(REPO, "build", "run-block", BLOCK_SHA + "-" + STAMP + ".log")
GUARD = os.path.join(REPO, "build", "run-block", BLOCK_SHA + "-" + STAMP + "-guard.txt")
HAMREC = "docs/evidence/T-07b/ham-install-20261201.txt"
RUNS = {  # NEXT 82's facts per boot: serial sha256, bytes, number of traced rows
    "t07bn-20261203T191251Z": ("81c6c0baf7e38933b66e7f8c657a8b9b2d25d4881926e04af23820b6b4a7f5a4", 3889293, None),
    "t07bt-20261203T191421Z": ("0682894cc08797ea072d14e41adac27b7c7ff8ae2a0b80c07f50105e7709212b", 16810610, 1),
}
BINS = ("f8_rows", "ham_launch", "ham_setup", "hog", "lab_test", "reference", "runner", "simd")
SCNS = ("f8-120", "f8-150", "f8-180", "f8v4-150")
A2 = {"ham/ham": 51, "ham/hamctrl": 53, "ham/libham.so.2": 47}
TRIAL = (("trial_ifs_listing", "same"), ("trial_ifs_image_lines", "ok"), ("trial_ifs_files", "same"),
         ("trial_build_date", "ok"), ("trial_build_files", "same"), ("trial_shadow", "ok"))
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


def hx(data):
    return hashlib.sha256(data).hexdigest()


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
        if name in out:
            bad = bad or "a second dump of %s" % name
        out[name] = (size, bytes(data) if i < len(lines) else None, bad)
        i += 1
    return out


def build_checks(text, lines, files):
    ok(lines[-1] == "build_t07b=OK", "the build record's last line is build_t07b=OK")
    ok("commit=" + HEAD in lines, "the build record names commit %s" % HEAD)
    ok("clone_ref_head=%s clone_ref_clean=yes" % HEAD in lines,
       "clone-ref at %s, clean (NEXT 82: 9a5e762c654d)" % HEAD[:12])
    ok("script_sha256=" + hx(blob(HEAD, "docs/evidence/T-07b/build-t07b.sh")) in lines,
       "the build record's script_sha256 is build-t07b.sh's blob at %s (8bc92335..., stop 3b's)" % HEAD[:7])
    ok(sum(l.startswith("trial_block=docs/evidence/S-02/q4b/build-q4b.sh lines 269-445 sha256=f9ac73a2") for l in lines)
       == 1, "the trial block line names f9ac73a2... (byte for byte)")
    ok(lines.count("trial=SAME") == 1 and sum(l.startswith("trial=") for l in lines) == 1, "one trial=SAME line")
    for k, v in TRIAL:
        ok(sum(l.startswith("ref: %s=%s " % (k, v)) for l in lines) == 1,
           "the trial's %s=%s (NEXT 82: listing same, image lines ok, files same, build.date ok, build files same, "
           "shadow ok)" % (k, v))
    ham_rec = blob(HEAD, HAMREC)
    hamlines = ham_rec.decode("utf-8").split("\n")
    ok("a2_record=%s sha256=%s" % (HAMREC, hx(ham_rec)) in lines,
       "the build record's a2_record is the committed HAM record (86573b18...)")
    ok(lines.count("a2_manifest=PASS") == 1 and sum(l.startswith("a2_manifest=") for l in lines) == 1,
       "one a2_manifest= line, a2_manifest=PASS (NEXT 82: '2b. A2: the manifest's HAM hashes against the owner's "
       "record')")
    for name, key, n in (("ham", "ham_sha256", 51), ("hamctrl", "hamctrl_sha256", 53),
                         ("libham.so.2", "libham_sha256", 47)):
        m = re.fullmatch(r"([0-9a-f]{64})  (~?/\S+)", hamlines[n - 1])
        want = m.group(1) if m else None
        ok(("a2_manifest %s sha256=%s record_line=%d manifest_key=%s stage=equal" % (name, want, n, key)) in lines,
           "a2_manifest %s: line %d of the committed HAM record, stage=equal" % (name, n))
    conf = hx(blob(HEAD, "target/image/ham.conf"))
    ok(lines.count("conf_manifest_sha256=%s" % conf) == 1 and
       sum(l.startswith("conf_committed_sha256=%s (target/image/ham.conf, the blob at the commit) conf_staged_sha256=%s "
                        % (conf, conf)) and l.endswith(" conf_equal=yes") for l in lines) == 1,
       "the HAM configuration: the manifest's, the committed and the staged hashes equal target/image/ham.conf at %s "
       "(%s...), conf_equal=yes (NEXT 82: 'the HAM configuration against the commit's')" % (HEAD[:7], conf[:16]))
    ok("t07bn_t07bt_images_differ=f8/image f8/rows.txt f8/run-matrix " in lines,
       "the images differ only in stage/f8's image, rows.txt and run-matrix (NEXT 82)")
    pol = blob(HEAD, "target/secpol/lab-policy.txt")
    for b in ("t07bn", "t07bt"):
        ok(lines.count("%s_ktrace_rows=none" % b) == 1 and lines.count("%s_controller=reference" % b) == 1 and
           lines.count("%s_conf_sha256=%s" % (b, conf)) == 1,
           "%s: ktrace_rows=none, controller=reference, conf_sha256 the committed configuration's" % b)
        ok(files.get("%s_staged_policy" % b, (None, None, None))[1:] == (hx(pol), len(pol)),
           "%s: the staged policy is target/secpol/lab-policy.txt at %s (sha256 %s..., %d bytes)" % (
               b, HEAD[:7], hx(pol)[:16], len(pol)))
        mk = [l for l in lines if l.startswith("cmd mkqnximage-%s: " % b)]
        ok(len(mk) == 1 and mk[0].split().count("--secpol=secure") == 1 and "--secpol=open" not in mk[0]
           and lines.count("rc mkqnximage-%s=0" % b) == 1,
           "%s: one mkqnximage line, with --secpol=secure and no --secpol=open, rc 0" % b)
    ok(files.get("f8_rows_src", (None, None, None))[1:] ==
       (hx(blob(HEAD, "docs/evidence/T-07b/stop3/f8_rows.c")), len(blob(HEAD, "docs/evidence/T-07b/stop3/f8_rows.c"))),
       "the driver's source in the record is stop3/f8_rows.c at %s" % HEAD[:7])
    return hamlines, conf


def block_checks():
    ok(os.path.isfile(LOG), "the block log %s exists" % os.path.relpath(LOG, REPO))
    log = open(LOG, encoding="utf-8", errors="replace").read()
    ll = log.splitlines()
    print("data block_log sha256=%s bytes=%d lines=%d" % (sha(LOG), os.path.getsize(LOG), len(ll)))
    print("data block_guard sha256=%s bytes=%d" % (sha(GUARD), os.path.getsize(GUARD)))
    ok("block-t07b: HEAD %s" % HEAD[:7] in ll, "the block ran at HEAD %s" % HEAD[:7])
    ok("== block-t07b summary: t07b-run 1:t07bn exit=0 2:t07bt exit=0" in ll, "the block's summary line (NEXT 82)")
    ok("run-block: block exit=0" in ll, "run-block: block exit=0")
    ok(re.search(r"(?m)^run-block: run-time check: PASS \(execs checked: 728; pinned QEMU programs traced "
                 r"\(locks/host-tools\.lock\): 4; .*killed 0 processes left by the block;", log) is not None,
       "run-block: run-time check: PASS (execs checked 728, pinned QEMU programs traced 4, killed 0; NEXT 82)")
    ok("t07b-run: t07bt: extract=OK; decoded: 1 same=yes, 0 same=no" in ll,
       "the block log's t07bt line: extract=OK; decoded: 1 same=yes, 0 same=no (NEXT 82)")
    kept = os.path.join(REPO, "build", "run-block", BLOCK_SHA + ".sh")
    ok(os.path.isfile(kept) and sha(kept) == BLOCK_SHA == hx(blob(HEAD, "docs/evidence/T-07b/block-t07b.sh")),
       "the kept block file is HEAD's block-t07b.sh (%s, R348's listing)" % BLOCK_SHA[:8])
    card = blob(HEAD, "docs/tasks/T-07b.md").decode("utf-8")
    ok(card.count("`_lead/APPROVED.txt` gains `%s\n  docs/evidence/T-07b/block-t07b.sh`" % BLOCK_SHA) == 1,
       "R348 in docs/tasks/T-07b.md at %s lists the block for _lead/APPROVED.txt (the mirror's file, which run-block "
       "reads, is not in the repository)" % HEAD[:7])
    n = log.count("blockcheck")
    if n:
        ok(re.search(r"blockcheck: PASS \(8 run forms checked, 1 deferred", log) is not None,
           "the log's blockcheck line: PASS, 8 run forms, 1 deferred (NEXT 82)")
    else:
        print("data NEXT 82's 'blockcheck PASS (8 run forms, 1 deferred: \"$TP\")': run-block prints it before the "
              "block; no file the block wrote holds it (block log lines with 'blockcheck': 0): not checked")


def boot_checks(run, ssha, sbytes, kevs, files, hamlines, conf):
    b = run.split("-")[0]
    d = os.path.join(S, "runs", run)
    rt = open(os.path.join(d, "run.txt"), encoding="utf-8").read()
    f = kv(rt)
    ok(f.get("qemu_rc") == "0" and f.get("stop_how") == "guest" and f.get("done_lines") == "1",
       "%s: qemu_rc=0 stop_how=guest done_lines=1" % run)
    ok(f.get("serial_sha256") == ssha and f.get("serial_bytes") == str(sbytes),
       "%s: run.txt's serial hash and size are NEXT 82's" % run)
    sl = os.path.join(d, "serial.log")
    ok(sha(sl) == ssha and os.path.getsize(sl) == sbytes, "%s: serial.log is that file" % run)
    ok(f.get("run") == run and f.get("image") == b and f.get("repo_head") == HEAD and
       f.get("build_record_sha256") == BUILD_SHA and
       f.get("t07b_run_sh_sha256") == hx(blob(HEAD, "docs/evidence/T-07b/t07b-run.sh")),
       "%s: image %s, repo_head, the build record's and t07b-run.sh's hashes (434459c1...)" % (run, b))
    ql = f.get("qemu_line", "")
    ok(re.search(r"version=QEMU emulator version 8\.2\.2 ", f.get("qemu", "")) is not None and f.get("accel") == "tcg"
       and " -smp 2 -m 1G -accel tcg " in ql and "icount" not in ql,
       "%s: QEMU 8.2.2, accel=tcg, the QEMU line with -smp 2 -m 1G -accel tcg and no -icount" % run)
    print("data %s qemu=%s" % (run, f.get("qemu", "").replace(HOME, "~")))
    print("data %s host_os=%s" % (run, f.get("host_os")))
    for role in ("ifs", "vmdk", "disk"):
        m = re.search(r"(?m)^file %s_%s \S+ sha256=([0-9a-f]{64}) bytes=(\d+)$" % (b, role), rt)
        want = files.get("%s_%s" % (b, role))
        ok(m is not None and want is not None and (m.group(1), int(m.group(2))) == want[1:],
           "%s: the booted image's %s is the build record's" % (run, role))
    ref = open(os.path.join(d, "ref-qemu.txt")).read()
    mine = open(os.path.join(d, "qemu-line.txt")).read()
    norm = lambda s: re.sub(r"(build/run/[^/ ]+|~/t07b-scratch/stop3/runs/[^/ ]+)/", "<run>/", s)  # noqa: E731
    ok(norm(ref) == norm(mine) and ref != mine, "%s: the QEMU line differs from T-04d's only in the run folder's paths"
       % run)
    wd = open(os.path.join(d, "qemu-word-diff.txt"), encoding="utf-8").read()
    changed = re.findall(r"\[-(.*?)-\]\{\+(.*?)\+\}", wd)
    ok(len(changed) == 5, "%s: the word diff changes 5 words (%d; NEXT 82: the five paths only)" % (run, len(changed)))
    print("data %s start_utc=%s end_utc=%s" % (run, f.get("start_utc"), f.get("end_utc")))
    raw = open(sl, "rb").read().decode("latin-1").split("\n")
    sl_lines = [l[:-1] if l.endswith("\r") else l for l in raw]
    env = [l for l in sl_lines if l.startswith("secpolgenerate: ")]
    ok(env == ["secpolgenerate: absent"], "%s: the guest's env section says secpolgenerate: absent, once" % run)
    dm = dumps(sl_lines)
    want = {"bin/" + n: "%s_staged_bin_%s" % (b, n) for n in BINS}
    want.update({"ham/ham": b + "_staged_ham_ham", "ham/hamctrl": b + "_staged_ham_hamctrl",
                 "ham/libham.so.2": b + "_staged_ham_libham.so.2", "ham.conf": b + "_staged_conf",
                 "f8/rows.txt": b + "_staged_rows", "f8/run-matrix": b + "_staged_run_matrix"})
    want.update({"f8/%s.scn" % s: "scn_" + s for s in SCNS})
    names = sorted(want) + ["f8/image"]
    ok(sorted(dm) == sorted(names), "%s: the dumps are exactly the %d staged files (%d)" % (run, len(names), len(dm)))
    for name in sorted(want):
        size, data, bad = dm.get(name, (None, None, "no dump"))
        w = files.get(want[name])
        got = (hx(data), len(data)) if data is not None else None
        ok(bad is None and data is not None and w is not None and got == w[1:] and size == len(data),
           "%s: dump %s = the build record's %s (sha256 %s, %s bytes)%s" % (
               run, name, want[name], got[0][:16] + "..." if got else None, got[1] if got else None,
               "" if bad is None else "; " + bad))
        if name in A2:
            n = A2[name]
            m = re.fullmatch(r"([0-9a-f]{64})  (~?/\S+)", hamlines[n - 1])
            ok(m is not None and got is not None and got[0] == m.group(1),
               "%s: A2, dump %s = line %d of the committed HAM record" % (run, name, n))
    size, data, bad = dm.get("f8/image", (None, None, "no dump"))
    ok(bad is None and data == (b + "\n").encode() and size == len(data), "%s: dump f8/image is '%s'" % (run, b))
    blobs = {"f8/rows.txt": "docs/evidence/T-07b/stop3/rows/%s.txt" % b, "ham.conf": "target/image/ham.conf"}
    blobs.update({"f8/%s.scn" % s: "docs/evidence/T-07b/stop3/scn/%s.scn" % s for s in SCNS})
    for name, path in sorted(blobs.items()):
        data = dm.get(name, (None, None, None))[1]
        ok(data is not None and data == blob(HEAD, path), "%s: dump %s is %s at %s" % (run, name, path, HEAD[:7]))
    ok(dm.get("ham.conf", (None, None, None))[1] is not None and hx(dm["ham.conf"][1]) == conf,
       "%s: the ham.conf dump's sha256 is the committed configuration's" % run)
    if kevs is not None:
        ex = open(os.path.join(d, "ktrace", "extract.txt")).read().splitlines()
        dec = open(os.path.join(d, "ktrace", "decode.txt")).read()
        ok(ex[-1] == "extract=OK" and sum(l.startswith("kev ") and l.endswith("match=yes") for l in ex) == kevs,
           "%s: extract=OK, %d .kev matching its KTRACE line" % (run, kevs))
        ok(dec.count("same=yes") == kevs and "same=no" not in dec, "%s: %d decoded twice, same=yes" % (run, kevs))
        for l in ex:
            if l.startswith("kev "):
                print("data %s %s" % (run, l))
        for l in dec.splitlines():
            print("data %s %s" % (run, l.replace(HOME, "~")))
        for fn in sorted(os.listdir(os.path.join(d, "ktrace"))):
            p = os.path.join(d, "ktrace", fn)
            print("data %s ktrace/%s sha256=%s bytes=%d (not committed)" % (run, fn, sha(p), os.path.getsize(p)))


def main():
    rec = os.path.join(S, "records", "build-t07b.txt")
    ok(os.path.isfile(rec) and sha(rec) == BUILD_SHA, "build record %s sha256 %s (NEXT 82)" % (rec, BUILD_SHA))
    text = open(rec, encoding="utf-8").read()
    lines = text.splitlines()
    files = {m.group(1): (m.group(2), m.group(3), int(m.group(4))) for m in
             re.finditer(r"(?m)^file (\S+) (\S+) sha256=([0-9a-f]{64}) bytes=(\d+)$", text)}
    print("data build record %s; %s" % (lines[0], [l for l in lines if l.startswith("finished ")]))
    hamlines, conf = build_checks(text, lines, files)
    block_checks()
    for run, (ssha, sbytes, kevs) in RUNS.items():
        boot_checks(run, ssha, sbytes, kevs, files, hamlines, conf)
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
