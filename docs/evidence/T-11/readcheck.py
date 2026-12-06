#!/usr/bin/env python3
"""throwaway, not product code (T-11, NEXT 101 item 2; plan.md Q-P7; R370, R371).

The read checks of the owner's builds and blocks, on the originals (the copies the readout reads are tied to them by
copy_runs.py --check). It reads the build record and the six deploy manifests (~/t11-scratch/step4/records/), the owner's
step-5 records (build/t11/qnx-target.txt, qnx-image-lab.txt), the six run folders (~/t11-scratch/runs/<run>/run.txt,
serial.log, qemu-line.txt, ref-qemu.txt, ktrace/extract.txt, ktrace/decode.txt), run-block.sh's logs and guard files
(build/run-block/), the committed scenario files at 00c4f6c (git, read only), and for the 6.A code sections the
committed T-04b runs' raw serial logs (build/run/<run>/serial.log, each first checked against the raw_serial_log_sha256
its committed dumps.txt records). It writes nothing and prints one line per check, `data` lines (information, no
check), then `readcheck=PASS (<n> checks)` or `readcheck=FAIL (<n> of <m> checks failed)` last.

Checks:
- the build record: its pinned SHA-256, commit=00c4f6c..., last line build_t11=OK, every `rc <step>=<n>` line n=0,
  trial=SAME and trial_ref=SAME, policy_compiled=yes and the policy's last line T-11's statement (R366 item 11), each
  matrix controller's source blob equal to its committed T-04b run's (equal=yes, R370), each manifest copy's SHA-256
  and size its `file clone_<x>_manifest` line's;
- the owner's step-5 records: last line exit=0 in both; `elf_check_failures=0`; the image record's `Compiling policy`;
- per run: run.txt's image, repo_head (00c4f6c...), t11_run_sh_sha256, build_record_sha256, the pinned QEMU binary's
  SHA-256 and version 8.2.2, accel=tcg, qemu_rc=0, stop_how=guest, done_lines=1, serial_sha256 = serial.log's; each
  image file line equal (SHA-256 and size) to the build record's line of the same name; the QEMU line with `-smp 2 -m
  1G -accel tcg`, no -icount, and equal to its reference run's line once each line's run-folder path is set aside,
  but for the 2D boot's timeout 3600 in place of 1200 (R223; the plan's Q-P7); exactly one `=== CRASHLAB DONE rc=<n>`
  line; every od dump whole (its bytes the BEGIN line's count) and, for the programs, equal to the build record's
  staged file (2D image: `file t11-2d_staged_bin_<name>`, SHA-256 and size; matrix images:
  `m-<x>_manifest_stage_bin_<name>`, SHA-256) with exactly the build record's set of programs dumped, and for the
  scenarios, equal to the committed file at 00c4f6c; the 6.A runs' kernel trace: extract=OK with match=yes, two
  decodes rc=0 and same=yes (R371);
- the blocks' logs: the summary lines with every t11-run exit=0, `run-block: block exit=0`, the guard's PASS line,
  for the 2D block's run and the 6.A block's run of record (21:23Z). The 6.A block's first start (19:45Z, ended by the
  owner's restart of the machine) is data: its log's last line.
Data (no check): each new matrix controller's code section (the ELF `.text` section of the dumped program) against
the same section of the controller dumped in each committed T-04b run of it (plan Q-P7, T-01 M4 lesson), and the
whole programs' SHA-256; contract_probe's three output dumps' SHA-256.
stdlib only; no network; git by its absolute path, read commands only. Usage (repository root):
  python3 -I -B docs/evidence/T-11/readcheck.py > docs/evidence/T-11/readout/readcheck.txt
  (--scratch DIR and --build DIR read planted copies in place of ~/t11-scratch and build/, and --pin-build SHA256
  pins a planted build record: the tries' seeds only.)
"""

import hashlib
import os
import re
import struct
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
HOME = os.path.expanduser("~")
SCR = os.path.join(HOME, "t11-scratch")
REC_DIR = os.path.join(SCR, "step4", "records")
BUILD = os.path.join(REPO, "build")
GIT = "/usr/bin/git"
HEAD = "00c4f6c9dd60ad21dabda75af0554d924cca1ac7"
BUILD_SHA = "0d1b1ca718e5a4717fa76b197c4a2f8074c25978e530bd479b71520e441f98a3"
T11_RUN_SHA = "0a79a015e5b1ddce608d8d49a4f5ec3a076368da418ee5527536a8179414bc1d"
QEMU_SHA = "8a35ccba41582fc6c38b9df85fc9e35fa1d42f414d2d7d8090ee9b2f5e7c0854"
RUNS = {  # run: (image, controller or None)
    "t11-2d-20261205T193121Z": ("t11-2d", None),
    "m-reference-20261205T212324Z": ("m-reference", "reference"),
    "m-logblock-20261205T212713Z": ("m-logblock", "logblock"),
    "m-contract-only-1-20261205T213101Z": ("m-contract-only-1", "contract-only-1"),
    "m-ai-patch-1-20261205T213444Z": ("m-ai-patch-1", "ai-patch-1"),
    "m-ai-patch-2-20261205T213817Z": ("m-ai-patch-2", "ai-patch-2"),
}
COMMITTED = {  # controller: its committed T-04b matrix runs
    "reference": ("matrix-reference-20261117T045233Z", "matrix-reference-20261117T223046Z"),
    "logblock": ("matrix-logblock-20261117T045803Z", "matrix-logblock-20261117T223608Z"),
    "contract-only-1": ("matrix-contract-only-1-20261118T044640Z",),
    "ai-patch-1": ("matrix-ai-patch-1-20261117T165358Z", "matrix-ai-patch-1-20261117T224649Z"),
    "ai-patch-2": ("matrix-ai-patch-2-20261117T225154Z",),
}
SCN_PATHS = {"fixtures2d/": "target/tests/fixtures2d/", "fixtures-t11/": "target/tests/fixtures-t11/",
             "fixtures/": "target/tests/fixtures/"}
B2D = "028b9279886c33fabc8a77d86c7004652ec4da3178784c463370dcf181b4459f"
B6A = "8d6016662a443cf795caeb6e7df208e871b839d12afa377ba4e06bac35e66e3d"
SUMMARY_2D = "== block-t11-2d summary: t11-run 1:t11-2d exit=0"
SUMMARY_6A = ("== block-t11-6a summary: t11-run 1:m-reference exit=0 2:m-logblock exit=0 3:m-contract-only-1 exit=0 "
              "4:m-ai-patch-1 exit=0 5:m-ai-patch-2 exit=0")
checks, fails = [], []


def ok(cond, what, detail=""):
    checks.append(what)
    if not cond:
        fails.append(what)
    print("check %s: %s%s" % (what, "ok" if cond else "FAIL", (" (%s)" % detail) if detail else ""))
    return cond


def data(text):
    print("data " + text)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def tilde(p):
    if p.startswith(REPO + os.sep):
        return os.path.relpath(p, REPO)
    return "~" + p[len(HOME):] if p.startswith(HOME + os.sep) else p


def readb(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def lines_of(b):
    ls = b.decode("latin-1").split("\n")
    if ls and ls[-1] == "":
        ls.pop()
    return [l[:-1] if l.endswith("\r") else l for l in ls]


def git_blob(path):
    r = subprocess.run([GIT, "-C", REPO, "show", HEAD + ":" + path], capture_output=True, timeout=60,
                       env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "HOME": HOME})
    return r.stdout if r.returncode == 0 else None


def dumps(ls):
    """name -> (declared bytes, the od bytes, whole); several sections of one name are an error (None)."""
    out, cur, buf, n = {}, None, None, 0
    for l in ls:
        m = re.match(r"=== CRASHLAB DUMP BEGIN (\S+) ([0-9]+)$", l)
        if m and cur is None:
            cur, n, buf = m.group(1), int(m.group(2)), bytearray()
            continue
        if cur is not None and l == "=== CRASHLAB DUMP END " + cur:
            out[cur] = None if cur in out else (n, bytes(buf), len(buf) == n)
            cur = None
            continue
        if cur is not None:
            try:
                buf += bytes(int(x, 16) for x in l.split())
            except ValueError:
                buf += b"?"
    return out


def text_section(elf):
    """the ELF64 .text section's bytes, or None."""
    try:
        if elf[:4] != b"\x7fELF" or elf[4] != 2:
            return None
        shoff = struct.unpack_from("<Q", elf, 0x28)[0]
        shentsize, shnum, shstrndx = struct.unpack_from("<HHH", elf, 0x3A)
        hdr = [struct.unpack_from("<IIQQQQ", elf, shoff + i * shentsize) for i in range(shnum)]
        stro = hdr[shstrndx][4]
        for name, _t, _f, _a, off, size in hdr:
            end = elf.index(b"\0", stro + name)
            if elf[stro + name:end] == b".text":
                return elf[off:off + size]
    except (struct.error, IndexError, ValueError):
        return None
    return None


def build_record():
    b = readb(os.path.join(REC_DIR, "build-t11.txt"))
    if not ok(b is not None and sha(b) == BUILD_SHA, "build_record_sha256", "pinned %s" % BUILD_SHA[:16]):
        return None
    ls = lines_of(b)
    ok(("commit=" + HEAD) in ls, "build_record_commit", "commit=" + HEAD[:12])
    ok(ls[-1] == "build_t11=OK", "build_record_last_line", ls[-1])
    rcs = [l for l in ls if re.match(r"rc \S+=", l)]
    bad = [l for l in rcs if not l.endswith("=0")]
    ok(len(rcs) >= 20 and not bad, "build_record_steps_rc0", "%d rc lines, not 0: %r" % (len(rcs), bad[:3]))
    ok("trial=SAME" in [l.strip() for l in ls] and "trial_ref=SAME" in [l.strip() for l in ls], "build_record_trial")
    ok(any(l.startswith("policy_compiled=yes") for l in ls), "build_record_policy_compiled")
    ok("policy_lines=552 policy_last_line=allow_attach default { /dev/sim/scan };" in ls, "build_record_policy_tail")
    for img, ctrl in RUNS.values():
        if ctrl:
            src = [l for l in ls if l.startswith(img + "_src_blob=")]
            # the run whose QEMU line the boot used is the controller's latest committed T-04b run
            ok(len(src) == 1 and src[0].endswith(" equal=yes") and
               ("committed_run=docs/evidence/T-04b/runs/" + COMMITTED[ctrl][-1] + " ") in src[0],
               "build_record_src_blob_" + img, src[0][:120] if src else "no line")
    for m in ("ref",) + tuple(i for i, c in RUNS.values() if c):
        line = [l for l in ls if l.startswith("file clone_%s_manifest " % m)]
        mm = re.search(r" sha256=([0-9a-f]{64}) bytes=([0-9]+)$", line[0]) if len(line) == 1 else None
        mb = readb(os.path.join(REC_DIR, "clone-%s-deploy-manifest.txt" % m))
        ok(mm is not None and mb is not None and sha(mb) == mm.group(1) and len(mb) == int(mm.group(2)),
           "manifest_" + m)
    data("build record: " + " | ".join(l for l in ls if l.startswith(("make=", "gcc=", "host_os="))))
    return ls


def owner_records():
    for n, extra in (("qnx-target.txt", "elf_check_failures=0"), ("qnx-image-lab.txt", "Compiling policy")):
        b = readb(os.path.join(BUILD, "t11", n))
        ls = lines_of(b) if b is not None else []
        ok(bool(ls) and ls[-1] == "exit=0" and extra in ls, "owner_" + n, "last line %r, %r present" % (
            ls[-1] if ls else None, extra))
        if b is not None:
            data("owner %s sha256=%s bytes=%d" % (n, sha(b), len(b)))


def qemu_norm(line, folder):
    return line.replace(folder + "/", "<RUN>/")


def one_run(run, img, ctrl, rec):
    d = os.path.join(SCR, "runs", run)
    rt_b, ser = readb(os.path.join(d, "run.txt")), readb(os.path.join(d, "serial.log"))
    if not ok(rt_b is not None and ser is not None, run + "_files", "run.txt and serial.log present"):
        return None
    rt = lines_of(rt_b)

    def kv(key):
        v = [l[len(key) + 1:] for l in rt if l.startswith(key + "=")]
        return v[0] if len(v) == 1 else None

    ok(kv("image") == img and kv("run") == run, run + "_image", "image=%s" % kv("image"))
    ok(kv("repo_head") == HEAD, run + "_repo_head")
    ok(kv("t11_run_sh_sha256") == T11_RUN_SHA, run + "_t11_run_sh")
    ok(kv("build_record_sha256") == BUILD_SHA, run + "_build_record")
    q = kv("qemu") or ""
    ok(("sha256=" + QEMU_SHA) in q and "version=QEMU emulator version 8.2.2 " in q, run + "_qemu_binary")
    ok(kv("accel") == "tcg" and kv("qemu_rc") == "0" and kv("stop_how") == "guest" and kv("done_lines") == "1",
       run + "_run_end", "accel=%s qemu_rc=%s stop_how=%s done_lines=%s" % (kv("accel"), kv("qemu_rc"),
                                                                           kv("stop_how"), kv("done_lines")))
    ok(kv("serial_sha256") == sha(ser) and kv("serial_bytes") == str(len(ser)), run + "_serial_sha256")
    flines = [l for l in rt if l.startswith("file %s_" % img)]
    good = 0
    for l in flines:
        name, sb = l.split()[1], re.search(r" (sha256=[0-9a-f]{64} bytes=[0-9]+)$", l)
        r = [x for x in rec if x.startswith("file %s " % name)]
        good += bool(sb and len(r) == 1 and r[0].endswith(" " + sb.group(1)))
    ok(len(flines) == 3 and good == 3, run + "_image_files", "%d of %d lines equal the build record's" % (
        good, len(flines)))
    ql = readb(os.path.join(d, "qemu-line.txt"))
    rq = readb(os.path.join(d, "ref-qemu.txt"))
    folder = "~/t11-scratch/runs/" + run
    qline = qemu_norm(lines_of(ql)[0], folder) if ql else ""
    m = re.search(r"-serial file:(build/run/[^/ ]+)/serial\.log", lines_of(rq)[0]) if rq else None
    rline = qemu_norm(lines_of(rq)[0], m.group(1)) if m else "?"
    if img == "t11-2d":
        rline = rline.replace("--kill-after=10 1200 ", "--kill-after=10 3600 ", 1)
    ok(" -smp 2 -m 1G -accel tcg " in qline and "icount" not in qline and qline == rline, run + "_qemu_line",
       "equal to the reference run's line, run folders set aside%s" % (", timeout 3600" if img == "t11-2d" else ""))
    sl = lines_of(ser)
    done = [l for l in sl if l.startswith("=== CRASHLAB DONE rc=")]
    ok(len(done) == 1, run + "_done_line", done[0] if done else "none")
    dm = dumps(sl)
    whole = [k for k, v in dm.items() if v is None or not v[2]]
    ok(not whole, run + "_dumps_whole", "%d dumps; not whole: %r" % (len(dm), whole[:3]))
    if img == "t11-2d":
        staged = {}
        for l in rec:
            mm = re.match(r"file t11-2d_staged_bin_(\S+) \S+ sha256=([0-9a-f]{64}) bytes=([0-9]+)$", l)
            if mm:
                staged["bin/" + mm.group(1)] = (mm.group(2), int(mm.group(3)))
        progs = {k: v for k, v in dm.items() if k.startswith("bin/")}
        same = [k for k, v in progs.items() if v and k in staged and (sha(v[1]), len(v[1])) == staged[k]]
        ok(set(progs) == set(staged) and len(same) == len(staged), run + "_programs",
           "%d dumped, %d staged, %d equal" % (len(progs), len(staged), len(same)))
        scns = [k for k in dm if k.startswith(tuple(SCN_PATHS))]
        eq = 0
        for k in scns:
            pre = [p for p in SCN_PATHS if k.startswith(p)][0]
            blob = git_blob(SCN_PATHS[pre] + k[len(pre):])
            eq += bool(blob is not None and dm[k] and dm[k][1] == blob)
        ok(len(scns) == 7 and eq == 7, run + "_scenarios", "%d dumped, %d equal to the committed file" % (
            len(scns), eq))
        for k in sorted(x for x in dm if x.startswith("out/controller.")):
            data("%s %s sha256=%s bytes=%d" % (run, k, sha(dm[k][1]), len(dm[k][1])))
    else:
        staged = {}
        for l in rec:
            mm = re.match(re.escape(img) + r"_manifest_stage_bin_(\S+)=([0-9a-f]{64})$", l)
            if mm:
                staged[mm.group(1)] = mm.group(2)
        same = [k for k, v in dm.items() if v and staged.get(k) == sha(v[1])]
        ok(set(dm) == set(staged) and len(same) == len(staged), run + "_programs",
           "%d dumped, %d in the manifest lines, %d equal" % (len(dm), len(staged), len(same)))
        ex = readb(os.path.join(d, "ktrace", "extract.txt"))
        de = readb(os.path.join(d, "ktrace", "decode.txt"))
        exl, del_ = (lines_of(ex) if ex else []), (lines_of(de) if de else [])
        ok("extract=OK" in exl and any(l.startswith("kev row=M5 ") and l.endswith(" match=yes") for l in exl),
           run + "_ktrace_extract")
        ok(any(re.match(r"decode row=M5 pass=1 rc=0 ", l) for l in del_) and
           any(re.match(r"decode row=M5 pass=2 rc=0 ", l) for l in del_) and
           any(re.match(r"decode row=M5 same=yes ", l) for l in del_), run + "_ktrace_decode_twice_same")
        if ctrl in dm and dm[ctrl]:
            new = dm[ctrl][1]
            nt = text_section(new)
            for crun in COMMITTED[ctrl]:
                craw = readb(os.path.join(BUILD, "run", crun, "serial.log"))
                want = re.search(r"raw_serial_log_sha256=([0-9a-f]{64})", (readb(os.path.join(
                    REPO, "docs", "evidence", "T-04b", "runs", crun, "dumps.txt")) or b"").decode())
                if craw is None or want is None or sha(craw) != want.group(1):
                    data("code_section %s vs %s: not available (the raw serial log is missing or not the committed "
                         "hash's): UNVERIFIED" % (ctrl, crun))
                    continue
                cdm = dumps(lines_of(craw))
                old = cdm.get(ctrl)
                ot = text_section(old[1]) if old else None
                data("code_section %s vs %s: new .text sha256=%s bytes=%s, committed .text sha256=%s bytes=%s, "
                     "same=%s; whole program new sha256=%s bytes=%d, committed sha256=%s bytes=%s" % (
                         ctrl, crun, sha(nt) if nt else None, len(nt) if nt else None, sha(ot) if ot else None,
                         len(ot) if ot else None, "yes" if nt is not None and nt == ot else "no", sha(new), len(new),
                         sha(old[1]) if old else None, len(old[1]) if old else None))
    data("%s done line %r; serial.log sha256=%s bytes=%d; start_utc=%s end_utc=%s" % (
        run, done[0] if done else None, sha(ser), len(ser), kv("start_utc"), kv("end_utc")))
    return True


def block_logs():
    def log(name):
        b = readb(os.path.join(BUILD, "run-block", name))
        return lines_of(b) if b is not None else []

    for tag, sh, stamp, summ in (("2d", B2D, "20261205T193121Z", SUMMARY_2D), ("6a", B6A, "20261205T212324Z",
                                                                               SUMMARY_6A)):
        ls, gl = log("%s-%s.log" % (sh, stamp)), log("%s-%s-guard.txt" % (sh, stamp))
        ok(summ in ls, "block_%s_summary" % tag, summ)
        ok("run-block: block exit=0" in ls, "block_%s_exit0" % tag)
        ok(len(gl) == 1 and gl[0].startswith("execguard: PASS ("), "block_%s_guard_pass" % tag,
           gl[0][:60] if gl else "no guard file")
    first = log("%s-20261205T194547Z.log" % B6A)
    data("the 6.A block's first start (19:45Z, ended by the owner's restart of the machine): %d lines, last %r, "
         "block exit line present=%s" % (len(first), first[-1][:100] if first else None,
                                         "yes" if any(l.startswith("run-block: block exit=") for l in first) else
                                         "no"))


def main(argv):
    global SCR, REC_DIR, BUILD, BUILD_SHA
    pinned = BUILD_SHA
    while argv[:1] in (["--scratch"], ["--build"], ["--pin-build"]) and len(argv) >= 2:
        if argv[0] == "--scratch":
            SCR = os.path.abspath(argv[1])
            REC_DIR = os.path.join(SCR, "step4", "records")
        elif argv[0] == "--build":
            BUILD = os.path.abspath(argv[1])
        else:
            BUILD_SHA = argv[1]
        argv = argv[2:]
    if argv:
        print("usage: readcheck.py [--scratch DIR] [--build DIR] [--pin-build SHA256]")
        return 2
    me = readb(os.path.realpath(__file__))
    print("# readcheck.py (T-11, NEXT 101 item 2) sha256=%s: the owner's builds and blocks, on the %s" % (
        sha(me) if me else None, "originals" if (SCR, BUILD) == (os.path.join(HOME, "t11-scratch"), os.path.join(
            REPO, "build")) else "planted copies (--scratch/--build)"))
    if BUILD_SHA != pinned:
        print("# --pin-build: the build record is pinned to %s for this run (a try's planted record)" % BUILD_SHA)
    rec = build_record()
    owner_records()
    if rec is not None:
        for run, (img, ctrl) in RUNS.items():
            one_run(run, img, ctrl, rec)
    block_logs()
    if fails:
        print("readcheck=FAIL (%d of %d checks failed: %s)" % (len(fails), len(checks), ", ".join(fails[:8])))
        return 1
    print("readcheck=PASS (%d checks)" % len(checks))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
