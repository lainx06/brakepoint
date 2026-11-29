#!/usr/bin/env python3
"""throwaway, not product code (S-02 E5, R186). Stop Q4a: the tries of docs/evidence/S-02/scratch/e5_gate.py.

Synthetic run folders and build records, one change per case, judged by e5_gate.py --trial (a try of the script, never
a record). Every synthetic serial log is made from the committed T-04d run
docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z (read from git at HEAD: `reference` on the matrix fixtures,
two CPUs, row M5 traced): its four condensed `dump ...` lines become od dumps of small synthetic files (the build
record names their SHA-256 and size), and its KTRACE lines become the e5u form (KTRACE-ROWS none, no KTRACE row line,
no kernel-trace dump) or the e5t form (KTRACE-ROWS M1 M2 M3 M4 M5, a KTRACE row line and a kernel-trace dump per row).
A late cycle is planted by moving one TRACE wall_ns only (that cycle is late by the amount; the next deadline stays on
its grid, sim_next_deadline). The committed deploy manifest is the clone's. Each case runs e5_gate.py in its own
process with its own --work folder under the try's root, and wants the lines named; case T1 also wants each row's
checker-v7 cells equal to the committed matrix.json's of that run (the judged form gives the committed verdicts).
Also the span cases S1-S5 call e5_gate.py's spans() and withheld_of() directly. Writes only under the root given.
Usage (repository root): python3 -I -B docs/evidence/S-02/q4a/readout_trials.py ROOT [--gate PATH]
  ROOT must not exist; --gate tries another copy of e5_gate.py (a mutant) in place of the committed one.
"""

import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys

GATE = "docs/evidence/S-02/scratch/e5_gate.py"
BASE = "docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z"
BASE_V = "docs/evidence/T-04d/verdicts/matrix-reference-20261119T175128Z"
ROWS = ["M1", "M2", "M3", "M4", "M5"]
BINS = ["lab_test", "reference", "runner", "simd"]
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
GATE_PATH = [GATE]   # --gate: a mutant copy (readout_mutants.py)


def git_blob(path):
    p = subprocess.run(["/usr/bin/git", "cat-file", "blob", "HEAD:" + path], stdin=subprocess.DEVNULL,
                       capture_output=True, env=ENV, check=True)
    return p.stdout


def sha(b):
    return hashlib.sha256(b).hexdigest()


def od(data):
    out = []
    for i in range(0, len(data), 16):
        out.append(" " + " ".join("%02x" % c for c in data[i:i + 16]))
    return out


def fake(name, n=48):
    return hashlib.sha256(name.encode()).digest() * (n // 32 + 1)


class Run:
    """One synthetic run: its image and the edits to the base log, applied in make()."""

    def __init__(self, img, i):
        self.img, self.i, self.name = img, i, "%s-20261130T10%02d00Z" % (img, i)
        self.late = []          # (row, cycle, lateness wanted in ns)
        self.drop_trace = []    # (row, tick)
        self.edits = []         # functions lines -> lines
        self.runtxt_edit = None


def base_lines():
    return git_blob(BASE + "/serial.log").decode("latin-1").split("\n")


def bin_bytes(img, name):
    return fake("%s/%s" % (img, name), 48 + 16 * BINS.index(name))


def kev_bytes(img, row):
    return fake("kev %s %s" % (img, row), 64)


def section_range(lines, name):
    b = [i for i, l in enumerate(lines) if l.rstrip("\r") == "=== CRASHLAB BEGIN %s" % name]
    e = [i for i, l in enumerate(lines) if l.rstrip("\r").startswith("=== CRASHLAB END %s " % name)]
    assert len(b) == 1 and len(e) == 1, name
    return b[0], e[0]


def plant_late(lines, row, k, want):
    """Move TRACE k's wall_ns in simd.<row> so that cycle k's lateness (measure 2) is `want` ns."""
    a, b = section_range(lines, "simd." + row)
    idx = {}
    for i in range(a + 1, b):
        l = lines[i].rstrip("\r")
        if l.startswith("TRACE "):
            idx[int(l.split(" ")[1])] = i
    walls = {t: int(lines[i].rstrip("\r").split(" ")[-1]) for t, i in idx.items()}
    d = walls[0] + 10_000_000
    for t in range(1, k):
        d = d + 10_000_000 if d + 10_000_000 > walls[t] else walls[t] + 10_000_000
    new = d + want
    assert walls[k - 1] < new < walls[k + 1], (row, k)
    l = lines[idx[k]]
    cr = "\r" if l.endswith("\r") else ""
    f = l.rstrip("\r").split(" ")
    f[-1] = str(new)
    lines[idx[k]] = " ".join(f) + cr


def make_serial(r):
    lines = base_lines()
    out = []
    for l in lines:
        s = l.rstrip("\r")
        cr = "\r" if l.endswith("\r") else ""
        m = re.match(r"^dump /data/crashlab/bin/(\S+): \d+ B, sha256 [0-9a-f]{64}, matches manifest: yes$", s)
        if m:
            data = bin_bytes(r.img, m.group(1))
            out.append("=== CRASHLAB DUMP BEGIN %s %d%s" % (m.group(1), len(data), cr))
            out += [x + cr for x in od(data)]
            out.append("=== CRASHLAB DUMP END %s%s" % (m.group(1), cr))
            continue
        if s.startswith("ktrace M5: "):
            if r.img == "e5t":
                for row in ROWS:
                    data = kev_bytes(r.img, row)
                    out.append("=== CRASHLAB KDUMP BEGIN %s %d%s" % (row, len(data), cr))
                    out += [x + cr for x in od(data)]
                    out.append("=== CRASHLAB KDUMP END %s%s" % (row, cr))
            continue
        if s == "KTRACE-ROWS M5":
            out.append(("KTRACE-ROWS none" if r.img == "e5u" else "KTRACE-ROWS M1 M2 M3 M4 M5") + cr)
            continue
        if s.startswith("KTRACE row=M5 "):
            continue
        m = re.match(r"^TEST (M\d) ", s)
        if m and r.img == "e5t":
            data = kev_bytes(r.img, m.group(1))
            out.append("KTRACE row=%s state=ok tracelogger_exit=0 kev_bytes=%d kev_sha256=%s tracelogger_sha256=%s "
                       "logger_lines=0 start_ms=1 stop_ms=2 start_errno=0 stop_errno=0%s" % (
                           m.group(1), len(data), sha(data), "ed4d46d1" * 8, cr))
        out.append(l)
    for row, k, want in r.late:
        plant_late(out, row, k, want)
    for row, k in r.drop_trace:
        a, b = section_range(out, "simd." + row)
        hit = [i for i in range(a + 1, b) if out[i].rstrip("\r").startswith("TRACE %d " % k)]
        assert len(hit) == 1
        del out[hit[0]]
    for e in r.edits:
        out = e(out)
    return "\n".join(out).encode("latin-1")


def build_record(runs_imgs, edit=None):
    lines = ["build-q4a: S-02 stop Q4a owner build (no QEMU); started 2026-11-30T10:00:00Z (TRIAL)",
             "commit=" + "0" * 40]
    man = git_blob(BASE + "/deploy-manifest.txt")
    lines.append("file clone_manifest clone/build/image/deploy-manifest.txt sha256=%s bytes=%d" % (sha(man), len(man)))
    lines.append("trial=SAME")
    for img in ("e5u", "e5t"):
        for role in ("ifs", "vmdk", "disk"):
            b = ("%s %s" % (img, role)).encode()
            lines.append("file %s_%s image-%s/output/%s sha256=%s bytes=%d" % (img, role, img, role, sha(b), len(b)))
        for n in BINS:
            b = bin_bytes(img, n)
            lines.append("file %s_staged_bin_%s image-%s/stage/bin/%s sha256=%s bytes=%d" % (img, n, img, n, sha(b), len(b)))
        lines.append("%s_ktrace_rows=%s" % (img, "none" if img == "e5u" else "M1 M2 M3 M4 M5"))
    lines.append("build_q4a=OK")
    text = "\n".join(lines) + "\n"
    if edit:
        text = edit(text)
    return text.encode(), man


def run_txt(r, serial, record):
    lines = ["e5-run: S-02 E5 run record", "run=" + r.name, "image=" + r.img, "start_utc=2026-11-30T10:00:00Z",
             "build_record_sha256=" + sha(record),
             "qemu=/usr/bin/qemu-system-x86_64 sha256=%s version=QEMU emulator version 8.2.2 (TRIAL)" % ("8" * 64),
             "accel=tcg", "host_os=Linux (TRIAL) x86_64"]
    for role in ("ifs", "vmdk", "disk"):
        b = ("%s %s" % (r.img, role)).encode()
        lines.append("file %s_%s runs/%s/image/output/%s sha256=%s bytes=%d" % (r.img, role, r.name, role, sha(b), len(b)))
    lines += ["qemu_rc=0", "stop_how=guest", "serial_sha256=" + sha(serial), "serial_bytes=%d" % len(serial),
              "done_lines=1"]
    text = "\n".join(lines) + "\n"
    if r.runtxt_edit:
        text = r.runtxt_edit(text)
    return text.encode()


def standard():
    return [Run("e5u", i) for i in range(1, 7)] + [Run("e5t", i) for i in range(7, 13)]


def setup(root, case, runs, record_edit=None, manifest_edit=None):
    d = os.path.join(root, case)
    os.makedirs(os.path.join(d, "records"))
    record, man = build_record([r.img for r in runs], record_edit)
    if manifest_edit:
        man = manifest_edit(man)
    with open(os.path.join(d, "records", "build-q4a.txt"), "xb") as f:
        f.write(record)
    with open(os.path.join(d, "records", "clone-deploy-manifest.txt"), "xb") as f:
        f.write(man)
    folders = []
    for r in runs:
        rd = os.path.join(d, "runs", r.name)
        os.makedirs(rd)
        serial = make_serial(r)
        with open(os.path.join(rd, "serial.log"), "xb") as f:
            f.write(serial)
        with open(os.path.join(rd, "run.txt"), "xb") as f:
            f.write(run_txt(r, serial, record))
        folders.append(rd)
    return d, folders


def gate(d, folders, extra=()):
    argv = [sys.executable, "-I", "-B", GATE_PATH[0], "--rev", "HEAD", "--work", os.path.join(d, "work"), "--build",
            os.path.join(d, "records", "build-q4a.txt"), "--trial"] + list(extra)
    for f in folders:
        argv += ["--run", f]
    p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, env=ENV, timeout=900)
    text = p.stdout.decode("utf-8", "replace")
    with open(os.path.join(d, "gate.txt"), "x") as f:
        f.write(text + p.stderr.decode("utf-8", "replace"))
    return p.returncode, text.split("\n"), p.stderr.decode("utf-8", "replace")


def has(lines, pattern):
    return [l for l in lines if re.search(pattern, l)]


def committed_cells():
    m = json.loads(git_blob(BASE_V + "/matrix.json"))
    return {(r["row"], k): ("does not apply" if v["verdict"] is None else v["verdict"])
            for r in m["rows"] for k, v in r["rules"].items()}


def drop_line(prefix):
    return lambda ls: [l for l in ls if not l.rstrip("\r").startswith(prefix)]


def sub_line(prefix, new):
    def e(ls):
        hit = [i for i, l in enumerate(ls) if l.rstrip("\r").startswith(prefix)]
        assert len(hit) == 1, prefix
        cr = "\r" if ls[hit[0]].endswith("\r") else ""
        ls = list(ls)
        ls[hit[0]] = new + cr
        return ls
    return e


def cases():
    """(tag, what, runs, setup kwargs, wanted line patterns, unwanted patterns)."""
    rs = standard()
    yield "T1", "6 e5u and 6 e5t runs, nothing planted", rs, {}, [
        r"^e5: reproduce matrix-logblock-20261119T175705Z: .* PASS", r"^E5\.c3=PASS 0 of 30 rows withheld",
        r"^E5=INCONCLUSIVE \(stop Q4a", r"^e5\.e5u: readable rows 30;.* rows withheld 0",
        r"^e5\.e5t: readable rows 30;.* rows withheld 0", r"^e5: data: tracing overhead all rows"], [r"WITHHELD"]
    rs = standard()
    rs[0].late.append(("M2", 300, 6_000_000))
    yield "T2", "one late cycle (6 ms, M2 cycle 300) in one tracing-off run", rs, {}, [
        r"^E5\.c3=PASS 1 of 30 rows withheld", r"\.M2: .*WITHHELD \(K1: cycle 300, K2: cycle 300, K4: cycle 300\)"], []
    rs = standard()
    rs[0].late.append(("M2", 300, 6_000_000))
    rs[1].late.append(("M4", 100, 7_000_000))
    yield "T3", "late cycles in two rows of the tracing-off runs", rs, {}, [r"^E5\.c3=FAIL 2 rows withheld",
                                                                        r"^E5=FAIL \(stop Q4a"], []
    rs = standard()
    rs[0].late += [("M2", 300, 6_000_000), ("M2", 400, 6_000_000)]
    yield "T4", "two late cycles in the same row", rs, {}, [r"^E5\.c3=PASS 1 of 30 rows withheld"], []
    rs = standard()
    rs[0].late.append(("M2", 300, 5_000_000))
    rs[1].late.append(("M4", 100, 5_000_000))
    yield "T5", "two cycles exactly 5 ms late (within the limit)", rs, {}, [r"^E5\.c3=PASS 0 of 30 rows withheld"], [
        r"WITHHELD"]
    rs = standard()
    rs[0].late.append(("M2", 300, 5_000_001))
    rs[1].late.append(("M4", 100, 5_000_001))
    yield "T6", "two cycles 5.000001 ms late", rs, {}, [r"^E5\.c3=FAIL 2 rows withheld"], []
    rs = standard()
    rs[2].edits.append(sub_line("KTRACE-ROWS none", "KTRACE-ROWS M5"))
    yield "T7", "a tracing-off run whose lab_test traced M5 (the lab's image, not the design's)", rs, {}, [
        r"\.complete=INCONCLUSIVE .*KTRACE-ROWS lines \['KTRACE-ROWS M5'\]",
        r"^E5\.c3=INCONCLUSIVE 6 tracing-off runs given, 5 with"], []
    rs = standard()
    del rs[5]
    yield "T8", "only 5 tracing-off runs", rs, {}, [r"^E5\.c3=INCONCLUSIVE 5 tracing-off runs given, 5 with"], []
    rs = standard()
    rs[5].edits.append(drop_line("=== CRASHLAB DONE"))
    rs[0].late.append(("M2", 300, 6_000_000))
    rs[1].late.append(("M3", 450, 6_000_000))
    yield "T9", "one tracing-off run incomplete (no DONE), 2 rows withheld in the others", rs, {}, [
        r"\.complete=INCONCLUSIVE .*DONE lines 0", r"^E5\.c3=FAIL 2 rows withheld"], []
    rs = standard()
    rs[3].edits.append(_flip_first_byte_of_simd)
    yield "T10", "a dumped file one bit off the record's", rs, {}, [
        r"\.inputs=INCONCLUSIVE .*the guest's simd is not the record's staged file", r"^E5\.c3=INCONCLUSIVE"], []
    rs = standard()
    yield "T11", "the build record says trial=DIFFERS", rs, {"record_edit": lambda t: t.replace(
        "\ntrial=SAME\n", "\ntrial=DIFFERS\n")}, [r"\.inputs=INCONCLUSIVE .*no single trial=SAME",
                                                  r"^E5\.c3=INCONCLUSIVE 6 tracing-off runs given, 0 with"], []
    rs = standard()
    rs[0].drop_trace.append(("M3", 350))
    yield "T12", "a TRACE line missing in M3", rs, {}, [r"\.M3=UNREADABLE", r"^E5\.c3=INCONCLUSIVE"], []
    rs = standard()
    rs[8].edits.append(lambda ls: _drop_kdump(ls, "M3"))
    yield "T13", "a traced run without M3's kernel-trace dump", rs, {}, [
        r"\.complete=INCONCLUSIVE .*row M3: no kernel-trace dump", r"^E5\.c3=PASS 0 of 30"], []
    rs = standard()
    rs[9].edits.append(lambda ls: [re.sub(r"^KTRACE row=M2 state=ok", "KTRACE row=M2 state=start_failed", l)
                                   for l in ls])
    yield "T14", "a traced run whose M2 trace did not start", rs, {}, [
        r"\.complete=INCONCLUSIVE .*row M2: KTRACE row lines", r"^E5\.c3=PASS 0 of 30"], []
    rs = standard()
    rs[7].late.append(("M5", 500, 8_000_000))
    yield "T15", "a late cycle in a traced run only", rs, {}, [r"^E5\.c3=PASS 0 of 30",
                                                               r"^e5\.e5t: readable rows 30;.* rows withheld 1"], []
    rs = standard()
    rs[4].runtxt_edit = lambda t: re.sub(r"serial_bytes=\d+", "serial_bytes=1", t)
    yield "T16", "run.txt records another serial.log size", rs, {}, [
        r"\.inputs=INCONCLUSIVE serial.log is not the file run.txt records", r"^E5\.c3=INCONCLUSIVE"], []
    rs = standard()
    yield "T17", "the manifest beside the record is not the record's clone_manifest", rs, {
        "manifest_edit": lambda m: m + b"x\n"}, [r"\.inputs=INCONCLUSIVE .*deploy manifest", r"^E5\.c3=INCONCLUSIVE"], []
    rs = standard()
    rs[0].edits.append(lambda ls: _scenario_sha(ls, "M4"))
    yield "T18", "a SCENARIO line whose fixture hash checker-v7 refuses", rs, {}, [
        r"\.M4=UNREADABLE checker-v7 refused the row", r"^E5\.c3=INCONCLUSIVE"], []


def _flip_first_byte_of_simd(ls):
    i = next(j for j, x in enumerate(ls) if x.startswith("=== CRASHLAB DUMP BEGIN simd ")) + 1
    first = bin_bytes("e5u", "simd")[0]
    out = list(ls)
    assert out[i].startswith(" %02x " % first)
    out[i] = " %02x" % (first ^ 1) + out[i][3:]
    return out


def _drop_kdump(ls, row):
    a = [i for i, l in enumerate(ls) if l.rstrip("\r").startswith("=== CRASHLAB KDUMP BEGIN %s " % row)]
    b = [i for i, l in enumerate(ls) if l.rstrip("\r") == "=== CRASHLAB KDUMP END %s" % row]
    assert len(a) == 1 and len(b) == 1
    return ls[:a[0]] + ls[b[0] + 1:]


def _scenario_sha(ls, row):
    a, b = section_range(ls, "simd." + row)
    out = list(ls)
    for i in range(a + 1, b):
        if out[i].startswith("SCENARIO sha256="):
            out[i] = "SCENARIO sha256=" + "0" * 64 + out[i][len("SCENARIO sha256=") + 64:]
            return out
    raise AssertionError("no SCENARIO line")


def span_cases(gm):
    def res(rule, verdict, **facts):
        return {"rule": rule, "verdict": verdict, "facts": facts}
    yield "S1", "K1 FAIL at 595, K2 FAIL at 511, K4 PASS, no declared fault", lambda: gm.spans(
        [res("K1", "FAIL", contact_tick=595), res("K2", "FAIL", first_break_tick=511), res("K3", None),
         res("K4", "PASS")], {"fault": None, "at_tick": None}, 700) == {"K1": (1, 595), "K2": (1, 511), "K4": (1, 700)}
    yield "S2", "K3 PASS N=250 and K4 PASS with the declared F2 at 250", lambda: gm.spans(
        [res("K1", "PASS"), res("K3", "PASS", fault_tick=250), res("K4", "PASS")],
        {"fault": "F2", "at_tick": 250}, 700) == {"K1": (1, 700), "K3": (1, 250), "K4": (1, 250)}
    yield "S3", "K1 does not apply and K2 INCONCLUSIVE: no span", lambda: gm.spans(
        [res("K1", None), res("K2", "INCONCLUSIVE")], {"fault": None, "at_tick": None}, 700) == {}
    yield "S4", "K2 FAIL without first_break_tick: UNREADABLE", lambda: _raises(gm, lambda: gm.spans(
        [res("K2", "FAIL")], {"fault": None, "at_tick": None}, 700))
    yield "S5", "a late cycle at 300 outside spans 1..250: not withheld; at 250: withheld", lambda: (
        gm.withheld_of({"K3": (1, 250), "K4": (1, 250)}, _one_late(700, 300)) == {} and
        gm.withheld_of({"K3": (1, 250)}, _one_late(700, 250)) == {"K3": 250})


def _one_late(total, k):
    late = {j: 0 for j in range(1, total + 1)}
    late[k] = 6_000_000
    return late


def _raises(gm, f):
    try:
        f()
    except gm.Unreadable:
        return True
    return False


def main():
    if len(sys.argv) == 4 and sys.argv[2] == "--gate":
        GATE_PATH[0] = sys.argv[3]
    elif len(sys.argv) != 2:
        sys.exit(__doc__)
    root = sys.argv[1]
    if os.path.lexists(root):
        print("trials: STOPPED: %s exists" % root)
        return 1
    os.makedirs(root)
    print("trials: script sha256=%s; e5_gate.py sha256=%s; base run %s (HEAD's blobs)" % (
        sha(open(os.path.realpath(__file__), "rb").read()), sha(open(GATE_PATH[0], "rb").read()), BASE))
    oks = []
    spec = importlib.util.spec_from_file_location("e5_gate_trial", GATE_PATH[0])
    gm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gm)
    for tag, what, f in span_cases(gm):
        ok = bool(f())
        oks.append(ok)
        print("trial.%s=%s %s" % (tag, "PASS" if ok else "FAIL", what))
    want_cells = committed_cells()
    for tag, what, runs, kw, want, unwanted in cases():
        d, folders = setup(root, tag, runs, **kw)
        rc, lines, err = gate(d, folders)
        miss = [p for p in want if not has(lines, p)]
        bad = [p for p in unwanted if has(lines, p)]
        trial_ok = all(l.endswith("(TRIAL: not a record)") for l in lines if l.strip())
        extra = ""
        if tag == "T1":
            got = {}
            for l in lines:
                m = re.match(r"^(e5[ut]-\S+)\.(M\d): cells (.*?) \(checker-v7", l)
                if m:
                    for kv in m.group(3).split(" "):
                        k, v = kv.split("=", 1)
                        got[(m.group(1), m.group(2), k)] = v.replace("-", " ")
            rows_seen = {(n, r) for n, r, _ in got}
            same = all(got.get((n, r, k)) == want_cells[(r, k)]
                       for n, r in rows_seen for k in ("K1", "K2", "K3", "K4", "K5"))
            cells_ok = len(rows_seen) == 60 and same
            extra = "; cells of 60 rows equal the committed matrix.json's: %s" % ("yes" if cells_ok else "NO")
            miss += [] if cells_ok else ["cells"]
        ok = rc == 0 and not miss and not bad and trial_ok and not err.strip()
        oks.append(ok)
        print("trial.%s=%s %s: exit %d; missing %s; unwanted %s; every line TRIAL: %s%s%s" % (
            tag, "PASS" if ok else "FAIL", what, rc, miss or "none", bad or "none", "yes" if trial_ok else "NO", extra,
            "; stderr: " + err.strip().splitlines()[-1] if err.strip() else ""))
    v = "PASS" if all(oks) else "FAIL"
    print("trials=%s (%d cases)" % (v, len(oks)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
