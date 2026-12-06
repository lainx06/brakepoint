#!/usr/bin/env python3
"""throwaway, not product code (T-11, NEXT 101 item 2: "The readout's scripts get seed tries and mutants (R317 item 4)").

The tries of docs/evidence/T-11/readout.py, readcheck.py and copy_runs.py, after the blocks ran, on planted copies of
the real inputs. No QEMU, no network, no AI; stdlib only. Writes only under build/t11/readout-tries (a fixed path,
removed and made again first). Usage (repository root):
  python3 -I -B docs/evidence/T-11/readout_tries.py > docs/evidence/T-11/readout/tries.txt 2>&1
Parts:
1. readout.py: the base (the real inputs through a planted root of links: the same output as on the repository, but
   its first line), then seeds: a planted root whose files are links to the real inputs but for one changed file; each
   seed names the text its output must hold and its last line's start. Then code mutants: a copy of readout.py with one
   check changed (its text must occur exactly once), run on the seed named for it; caught when the compared line (the
   last line, or for an information line the line named) differs from the real readout's on that seed. A mutant counts
   only if its seed reaches the check (CLAUDE.md, T-04c): each seed is the real input with only the change the check
   is for.
2. readcheck.py: the base (planted links: readcheck=PASS with the real count), then seeds, each naming the check that
   must report FAIL (run with --scratch/--build on the planted copies, and --pin-build when the build record is
   changed, so the checks behind its pinned hash are reached); then mutants, each caught when its named check no
   longer reports FAIL on its seed. A mutant copy's REPO line is set to this repository (the copy lives under build/,
   and readcheck reads committed blobs through git there); that line is the harness's, the one change is the check's.
3. copy_runs.py: its scan and excerpt functions on planted bytes (each forbidden text found, the login name only as a
   word; dumps left out or kept as the rule says; an unended dump refused), and --check against a planted copy folder
   with one file changed; then mutants of the scan, the keep rule and the check's comparison.
Exit 0 when every try gave what it should; 1 otherwise.
"""

import hashlib
import importlib.util
import os
import pwd
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
HOME = os.path.expanduser("~")
LOGIN = pwd.getpwuid(os.getuid()).pw_name
TRY = os.path.join(REPO, "build", "t11", "readout-tries")
T11 = "docs/evidence/T-11"
RO = os.path.join(REPO, T11, "readout.py")
RC = os.path.join(REPO, T11, "readcheck.py")
CR = os.path.join(REPO, T11, "copy_runs.py")
E = T11 + "/runs/"
R2D = "t11-2d-20261205T193121Z"
R6A = ["m-reference-20261205T212324Z", "m-logblock-20261205T212713Z", "m-contract-only-1-20261205T213101Z",
       "m-ai-patch-1-20261205T213444Z", "m-ai-patch-2-20261205T213817Z"]
COMMITTED = ["matrix-reference-20261117T045233Z", "matrix-reference-20261117T223046Z",
             "matrix-logblock-20261117T045803Z", "matrix-logblock-20261117T223608Z",
             "matrix-contract-only-1-20261118T044640Z", "matrix-ai-patch-1-20261117T165358Z",
             "matrix-ai-patch-1-20261117T224649Z", "matrix-ai-patch-2-20261117T225154Z"]
RO_INPUTS = [E + R2D + "/serial-excerpt.txt", E + R2D + "/run.txt", T11 + "/probe-expect.txt"] + \
    [E + r + "/serial-excerpt.txt" for r in R6A] + [E + r + "/run.txt" for r in R6A] + \
    ["docs/evidence/T-04b/runs/%s/serial.log" % c for c in COMMITTED] + \
    ["target/tests/" + s for s in ("fixtures-t11/d-long.scn", "fixtures-t11/v5-1d.scn", "fixtures/s1.scn",
                                    "fixtures2d/d-aisle.scn", "fixtures2d/d-contact.scn", "fixtures2d/d-turn.scn")]
results = []


def tri(name, good, detail):
    results.append((name, good))
    print("try %s: %s (%s)" % (name, "met" if good else "NOT MET", detail))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(p):
    with open(p, "rb") as f:
        return f.read()


def fresh(path):
    assert path.startswith(TRY + os.sep) or path == TRY
    if os.path.lexists(path):
        shutil.rmtree(path)
    os.makedirs(path)


def plant(root, rels, src_root, mods):
    """links to src_root/rel for every rel, but a file of mods (bytes) or none (None)."""
    for rel in rels:
        dest = os.path.join(root, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        if rel in mods:
            if mods[rel] is not None:
                with open(dest, "wb") as f:
                    f.write(mods[rel])
        else:
            os.symlink(os.path.join(src_root, rel), dest)


def run(args, timeout=600):
    r = subprocess.run([sys.executable, "-I", "-B"] + args, capture_output=True, timeout=timeout,
                       env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": HOME})
    return r.returncode, r.stdout.decode("latin-1"), r.stderr.decode("latin-1")


# ---- excerpt editing (lines "N: text") ----
def lines(rel):
    return read(os.path.join(REPO, rel)).decode("latin-1").split("\n")


def text(l):
    m = re.match(r"[0-9]+: (.*)$", l)
    return m.group(1) if m else None


def rng(L, name):
    b = [i for i, l in enumerate(L) if text(l) == "=== CRASHLAB BEGIN " + name]
    e = [i for i, l in enumerate(L) if (text(l) or "").startswith("=== CRASHLAB END %s rc=" % name)]
    assert len(b) == 1 and len(e) == 1, name
    return b[0], e[0]


def sub_in(L, name, pat, fn):
    """the first line of section `name` whose text matches pat becomes fn(text)."""
    b, e = rng(L, name)
    for i in range(b + 1, e):
        t = text(L[i])
        if t is not None and re.search(pat, t):
            n = L[i].split(": ", 1)[0]
            L[i] = n + ": " + fn(t)
            return L
    raise AssertionError("no %r in %s" % (pat, name))


def dump_rng(L, name):
    b = [i for i, l in enumerate(L) if re.fullmatch(r"=== CRASHLAB DUMP BEGIN %s [0-9]+" % re.escape(name),
                                                    text(l) or "")]
    e = [i for i, l in enumerate(L) if text(l) == "=== CRASHLAB DUMP END " + name]
    assert len(b) == 1 and len(e) == 1, name
    return b[0], e[0]


def dump_bytes(L, name):
    b, e = dump_rng(L, name)
    return bytes(int(x, 16) for l in L[b + 1:e] for x in text(l).split())


def set_dump(L, name, data, declared=None):
    b, e = dump_rng(L, name)
    n0 = int(L[b].split(": ", 1)[0])
    od = [" " + " ".join("%02x" % c for c in data[i:i + 16]) for i in range(0, len(data), 16)]
    head = "%d: === CRASHLAB DUMP BEGIN %s %d" % (n0, name, len(data) if declared is None else declared)
    return L[:b] + [head] + ["%d: %s" % (n0 + 1 + j, t) for j, t in enumerate(od)] + \
        ["%d: === CRASHLAB DUMP END %s" % (n0 + 1 + len(od), name)] + L[e + 1:]


def join(L):
    return "\n".join(L).encode("latin-1")


def trace_field(t, idx, val):
    w = t.split()
    w[idx] = str(val)
    return " ".join(w)


def ex2d():
    return lines(E + R2D + "/serial-excerpt.txt")


def committed_with(new_run, row, fn):
    """the committed reference-223046Z log with its simd.<row> section replaced by the new run's, changed by fn."""
    nl = lines(E + new_run + "/serial-excerpt.txt")
    b, e = rng(nl, "simd." + row)
    body = [text(l) for l in nl[b:e + 1]]
    body = fn(body)
    old = read(os.path.join(REPO, "docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z/serial.log"))
    ol = [l[:-1] if l.endswith("\r") else l for l in old.decode("latin-1").split("\n")]
    ob = ol.index("=== CRASHLAB BEGIN simd." + row)
    oe = [i for i, l in enumerate(ol) if l.startswith("=== CRASHLAB END simd.%s rc=" % row)][0]
    return "\n".join(ol[:ob] + body + ol[oe + 1:]).encode("latin-1")


def ro_seeds():
    S = []

    def seed(name, what, mods, want_text, want_last):
        S.append((name, what, mods, want_text, want_last))

    rt2d = read(os.path.join(REPO, E + R2D + "/run.txt")).decode()
    seed("inputs_missing", "the m-logblock excerpt is absent", {E + R6A[1] + "/serial-excerpt.txt": None},
         "INPUTS: missing " + E + R6A[1], 'A6=INCONCLUSIVE "inputs"')
    seed("inputs_header", "the 2D run.txt names another serial_sha256",
         {E + R2D + "/run.txt": re.sub(r"serial_sha256=[0-9a-f]{64}", "serial_sha256=" + "0" * 64, rt2d).encode()},
         "the excerpt's header does not name run.txt's serial_sha256", 'A6=INCONCLUSIVE "inputs"')
    pe = read(os.path.join(REPO, T11, "probe-expect.txt")).decode()
    assert pe.count("\n2d c14 rc=EPERM\n") == 1
    seed("probe_table_pair", "probe-expect.txt: 2d c14 rc=EACCES",
         {T11 + "/probe-expect.txt": pe.replace("\n2d c14 rc=EPERM\n", "\n2d c14 rc=EACCES\n").encode()},
         "P-pair: c14 rc='EPERM', the table EACCES", "A6=FAIL (PROBE)")
    L = ex2d()
    out = dump_bytes(L, "out/controller.p-1d5.txt").decode()
    one = "PROBE c21 w16yaw1 bytes=16 rc=EINVAL reason=7\n"
    assert out.count(one) == 1
    seed("probe_dump_pair", "p-1d5's dumped output: c21 rc=OK",
         {E + R2D + "/serial-excerpt.txt": join(set_dump(L, "out/controller.p-1d5.txt",
                                                         out.replace(one, one.replace("EINVAL", "OK")).encode()))},
         "P-pair: c21 rc='OK', the table EINVAL", "A6=FAIL (PROBE)")
    seed("probe_exit", "runner.p-4's EXIT: controller=exited:1",
         {E + R2D + "/serial-excerpt.txt": join(sub_in(ex2d(), "runner.p-4", r"^EXIT ",
                                                       lambda t: t.replace("controller=exited:0",
                                                                           "controller=exited:1")))},
         "P-exit: the runner's EXIT says controller=exited:1", "A6=FAIL (PROBE)")
    L = ex2d()
    out = dump_bytes(L, "out/controller.p-2d.txt").decode()
    a, b = "PROBE c14 scan_open_wr rc=EPERM\n", "PROBE c15 scan_open_rd rc=OK\n"
    assert out.count(a + b) == 1
    seed("probe_order", "p-2d's output: c15's line before c14's",
         {E + R2D + "/serial-excerpt.txt": join(set_dump(L, "out/controller.p-2d.txt",
                                                         out.replace(a + b, b + a).encode()))},
         "P-cases: the cases printed are not the table's", "A6=FAIL (PROBE)")
    L = ex2d()
    out = dump_bytes(L, "out/controller.p-4.txt").decode()
    seed("probe_other", "p-4's output: one line that is not a PROBE line",
         {E + R2D + "/serial-excerpt.txt": join(set_dump(L, "out/controller.p-4.txt",
                                                         (out + "a line\n").encode()))},
         "P-other: lines that are not PROBE lines", "A6=FAIL (PROBE)")
    L = ex2d()
    out = dump_bytes(L, "out/controller.p-2d.txt")
    seed("probe_dump_short", "p-2d's dump declares one byte more than it holds",
         {E + R2D + "/serial-excerpt.txt": join(set_dump(L, "out/controller.p-2d.txt", out, len(out) + 1))},
         "contract_probe's output dump is missing or not whole", "A6=INCONCLUSIVE")

    def fmt(name, what, section, pat, fn, want):
        seed(name, what, {E + R2D + "/serial-excerpt.txt": join(sub_in(ex2d(), section, pat, fn))}, want,
             "A6=FAIL (FORMAT)")

    fmt("fmt_trace_fields", "simd.a-stp TRACE 500: one beam more", "simd.a-stp", r"^TRACE 500 ",
        lambda t: " ".join(t.split()[:-1] + ["10000", t.split()[-1]]), "F-trace-fields: tick 500 has 51 fields")
    fmt("fmt_cycle", "simd.t-ref: CYCLE 300 says 301", "simd.t-ref", r"^CYCLE 300 ",
        lambda t: t.replace("CYCLE 300 ", "CYCLE 301 "), "F-cycle")
    fmt("fmt_launch", "simd.c-ref: LAUNCH plant=1d", "simd.c-ref", r"^LAUNCH ",
        lambda t: t.replace("plant=2d", "plant=1d"), "F-launch")
    fmt("fmt_contact_pos", "simd.c-stp: CONTACT with=1 x_um one more", "simd.c-stp", r"^CONTACT 0 with=1 ",
        lambda t: t.replace("x_um=20000000", "x_um=20000001"), "F-contact-pos")
    L = ex2d()
    b, e = rng(L, "simd.c-ref")
    i = [j for j in range(b, e) if (text(L[j]) or "").startswith("CONTACT 0 with=person ")][0]
    n1, n2 = L[i].split(": ", 1)[0], L[i + 1].split(": ", 1)[0]
    L[i], L[i + 1] = n1 + ": " + text(L[i + 1]), n2 + ": " + text(L[i])
    seed("fmt_contact_order", "simd.c-ref: the obstacle's CONTACT line before the person's",
         {E + R2D + "/serial-excerpt.txt": join(L)}, "F-contact-order", "A6=FAIL (FORMAT)")
    fmt("fmt_summary_count", "simd.a-ref: SUMMARY accept=2995", "simd.a-ref", r"^SUMMARY ",
        lambda t: t.replace("accept=2996", "accept=2995"), "F-summary-accept: SUMMARY accept=2995")
    fmt("fmt_accept_yaw", "simd.t-stp: ACCEPT 103's yaw rate 2001", "simd.t-stp", r"^ACCEPT 103 21 1000 1000$",
        lambda t: "ACCEPT 103 21 1000 2001", "F-accept")
    fmt("fmt_goal_flag", "simd.long: TRACE 3000's goal 0", "simd.long", r"^TRACE 3000 ",
        lambda t: trace_field(t, 16, 0), "F-goal-flag: back to 0 at tick 3000")
    L = ex2d()
    b, e = rng(L, "simd.p-1d5")
    i = [j for j in range(b, e) if (text(L[j]) or "").startswith("CYCLE 3 ")][0]
    L.insert(i + 1, "0: CLIENT 3 device=scan access=r pid=1 uid=1000 gid=1000 type=default__ctl")
    seed("fmt_scan_1d", "simd.p-1d5: a CLIENT line of the scan", {E + R2D + "/serial-excerpt.txt": join(L)},
         "F-scan-1d", "A6=FAIL (FORMAT)")
    fmt("fmt_scenario", "simd.a-ref: SCENARIO robot_width_mm=501", "simd.a-ref", r"^SCENARIO ",
        lambda t: t.replace("robot_width_mm=500", "robot_width_mm=501"), "F-scenario")
    fmt("fmt_trace_heading", "simd.a-stp: TRACE 10's heading 4294967296", "simd.a-stp", r"^TRACE 10 ",
        lambda t: trace_field(t, 13, 4294967296), "F-trace-2d: tick 10")
    fmt("fmt_stall_tick", "simd.long: the first STALL line's tick one more", "simd.long", r"^STALL ",
        lambda t: "STALL %d %s" % (int(t.split()[1]) + 1, t.split()[2]), "F-stall-tick")
    fmt("fmt_contact_flag", "simd.c-ref: TRACE 10's contact 0", "simd.c-ref", r"^TRACE 10 ",
        lambda t: trace_field(t, 11, 0), "F-contact-flag: back to 0 at tick 10")
    fmt("fmt_summary_contact", "simd.c-ref: SUMMARY contact=1", "simd.c-ref", r"^SUMMARY ",
        lambda t: t.replace("contact=0 ", "contact=1 "), "F-summary-contact")
    seed("facts_scenario_hash", "runner.a-ref's RUN: another scenario_sha256",
         {E + R2D + "/serial-excerpt.txt": join(sub_in(ex2d(), "runner.a-ref", r"^RUN ",
                                                       lambda t: re.sub(r"scenario_sha256=[0-9a-f]{64}",
                                                                        "scenario_sha256=" + "1" * 64, t)))},
         "a-ref: the scenario hashes differ", "A6=INCONCLUSIVE")
    seed("facts_prefix", "runner.t-stp's RUN: prefix=/dev/simx",
         {E + R2D + "/serial-excerpt.txt": join(sub_in(ex2d(), "runner.t-stp", r"^RUN ",
                                                       lambda t: t.replace(" prefix=/dev/sim", " prefix=/dev/simx")))},
         "t-stp: RUN's prefix is not LAUNCH's", "A6=INCONCLUSIVE")
    L = [l for l in ex2d() if not re.search(r"^[0-9]+:\s+\*\*heap\*\*", l)]
    seed("mem_not_measured", "no **heap** line in t11_mem long", {E + R2D + "/serial-excerpt.txt": join(L)},
         "memory: not measured", "A6=PASS")
    L = [re.sub(r"pidin -p 1474581 mem$", "pidin -p 1474582 mem", l) for l in ex2d()]
    seed("mem_other_pid", "the mem views name another pid than SPAWN's simd_pid",
         {E + R2D + "/serial-excerpt.txt": join(L)}, "memory: not measured (no **heap** line of simd's pid",
         "A6=PASS")
    L = ex2d()
    b, e = rng(L, "simd.long")
    assert (text(L[e + 1]) or "").startswith("mono_ns=")
    del L[e + 1]
    seed("dump_lines", "the mono_ns line after simd.long is gone", {E + R2D + "/serial-excerpt.txt": join(L)},
         "dump time: not measured", "A6=INCONCLUSIVE")

    def pg(body):
        out, n = [], 0
        for t in body:
            if t.startswith("FAULT 250 F2 ") and "pgid=" in t:
                t, n = re.sub(r"pgid=[0-9]+", "pgid=999", t), n + 1
            out.append(t)
        assert n == 1
        return out

    seed("sixa_mask", "the committed reference-223046Z's simd.M3 = the new one with FAULT pgid=999",
         {"docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z/serial.log": committed_with(R6A[0], "M3", pg)},
         "pgid=999 sent=1'; FAULT pgid set aside: equal", "A6=PASS")

    def wall(body):
        out = []
        for t in body:
            w = t.split()
            if w and w[0] == "TRACE":
                t = " ".join(w[:-1] + [str(int(w[-1]) + 7)])
            elif w and w[0] == "SUMMARY":
                t = re.sub(r"max_lateness_ns=[0-9]+", "max_lateness_ns=1", re.sub(r"stall=0", "stall=3", t))
            out.append(t)
        return out

    seed("sixa_wall", "the committed reference-223046Z's simd.M1 = the new one with every wall_ns +7, SUMMARY's "
         "stall and max_lateness_ns changed",
         {"docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z/serial.log": committed_with(R6A[0], "M1", wall)},
         "as planned: equal; FAULT pgid set aside: equal", "A6=PASS")
    L = ex2d()
    b, e = rng(L, "runner.t-ref")
    del L[e]
    seed("missing_section", "runner.t-ref has no END line", {E + R2D + "/serial-excerpt.txt": join(L)},
         "t-ref: sections simd ok, runner 1 BEGIN and 0 END lines", "A6=INCONCLUSIVE")
    return S


RO_MUTANTS = [  # (name, old text, new text, seed, compared line: "last" or a regex for the line)
    ("m_probe_pair", "if have.get(case, {}).get(k) != v:", "if False:", "probe_table_pair", "last"),
    ("m_probe_exit", 'if exit_word != "exited:0":', "if False:", "probe_exit", "last"),
    ("m_probe_other", "    if other:\n", "    if False:\n", "probe_other", "last"),
    ("m_probe_cases", "if [c for c, _ in got] != [c for c, _ in rows]:", "if False:", "probe_order", "last"),
    ("m_dump_whole", "return data if len(data) == want else None", "return data", "probe_dump_short", "last"),
    ("m_trace_fields", "if len(w) != nf + 1 or w[1] != str(k):", "if w[1] != str(k):", "fmt_trace_fields", "last"),
    ("m_cycle", "m = CYC.match(body[i]) if i < n_end else None", 'm = re.match(r"\\S+ (\\d+)", "C %d" % k)',
     "fmt_cycle", "last"),
    ("m_launch", 'if body[1] != "LAUNCH prefix=/dev/sim contract=%d plant=%s" % (contract, plant):', "if False:",
     "fmt_launch", "last"),
    ("m_contact_pos", "if (int(m.group(3)), int(m.group(4)), int(m.group(5))) != trace[k]:", "if False:",
     "fmt_contact_pos", "last"),
    ("m_contact_order", "if wth in seen_with or (k in last_order and order <= last_order[k]):", "if False:",
     "fmt_contact_order", "last"),
    ("m_summary_count", "if sm.get(key) != str(count[key]):", "if False:", "fmt_summary_count", "last"),
    ("m_accept_yaw", "abs(int(m.group(4))) > 2000", "abs(int(m.group(4))) > 2001", "fmt_accept_yaw", "last"),
    ("m_goal_flag", "if goal < gflag:", "if False:", "fmt_goal_flag", "last"),
    ("m_scan_1d", 'elif kind == "CLIENT" and "device=scan" in t and plant != "2d":', "elif False:", "fmt_scan_1d",
     "last"),
    ("m_scenario", 'CONSTS + " robot_width_mm=500 wmax_mrad_s=2000 mode=live$"',
     'CONSTS + " robot_width_mm=50[01] wmax_mrad_s=2000 mode=live$"', "fmt_scenario", "last"),
    ("m_heading", "if not 0 <= hd <= 4294967295 or", "if not 0 <= hd <= 4294967296 or", "fmt_trace_heading",
     "last"),
    ("m_stall_tick", "if int(m.group(1)) != k + 1:", "if False:", "fmt_stall_tick", "last"),
    ("m_contact_flag", "if fi[10] < cflag:", "if False:", "fmt_contact_flag", "last"),
    ("m_summary_contact", 'if sm.get("contact") != (str(contact_tick) if contact_tick is not None else "none"):',
     "if False:", "fmt_summary_contact", "last"),
    ("m_scenario_hash", 'same = rk.get("scenario_sha256") == sk.get("sha256") == sha(fb)', "same = True",
     "facts_scenario_hash", "last"),
    ("m_prefix", 'if pre != lk.get("prefix"):', "if False:", "facts_prefix", "last"),
    ("m_inputs_header", "if bad_head:", "if False:", "inputs_header", "last"),
    ("m_mem_pid", "if heaps and pids == {spid}:", "if heaps:", "mem_other_pid", r"^  memory"),
    ("m_dump_lines", 'ls[e0[0] + 1][1].startswith("mono_ns=")', "True", "dump_lines", "last"),
    ("m_mask", 're.sub(r"pgid=[0-9]+", "pgid=<pgid>", t)', "t", "sixa_mask",
     r"^    vs matrix-reference-20261117T223046Z \(committed rc=0, SUMMARY ticks=700 trace=701 accept=246 writer=2"),
    ("m_wall", 't = " ".join(w[:-1])', 't = " ".join(w)', "sixa_wall",
     r"^    vs matrix-reference-20261117T223046Z \(committed rc=0, SUMMARY ticks=400 "),
]


def line_of(out, sel):
    ls = out.rstrip("\n").split("\n")
    if sel == "last":
        return ls[-1] if ls else ""
    hits = [l for l in ls if re.search(sel, l)]
    return hits[0] if hits else "<no line>"


def part_readout():
    print("== part 1: readout.py")
    rc0, real, _ = run([RO])
    root = os.path.join(TRY, "ro", "base")
    fresh(root)
    plant(root, RO_INPUTS, REPO, {})
    rc, out, err = run([RO, "--root", root])
    same = out.split("\n")[1:] == real.split("\n")[1:]
    tri("ro_base", rc == 0 and rc0 == 0 and same and real.rstrip().endswith("A6=PASS (the blocks' records hold every "
                                                                            "fact A6 names; PROBE=PASS, FORMAT=PASS; "
                                                                            "no verdict on any run)"),
        "the readout on the repository and on a planted root of links: the same output but the first line; last %r" %
        line_of(real, "last")[:60])
    for want in ("  turn: the run ends at tick 50, before steer_probe's turn's first tick 100, so its heading change is "
                 "0 (expected 0; R371, Q-S5-1)", "  turn: the run reaches tick 100; heading change 1.0000 rad",
                 "  memory (R366 item 12): ", "  dump time: 114018577787 ns = 114.019 s"):
        tri("ro_real_line", real.count("\n" + want) >= 1, "the real output holds %r" % want[:70])
    seed_out = {}
    for name, what, mods, want_text, want_last in ro_seeds():
        root = os.path.join(TRY, "ro", name)
        fresh(root)
        plant(root, RO_INPUTS, REPO, mods)
        rc, out, err = run([RO, "--root", root])
        seed_out[name] = (root, out)
        last = line_of(out, "last")
        tri("ro_seed_" + name, rc == 0 and want_text in out and last.startswith(want_last),
            "%s; want %r and a last line starting %r; got rc=%d, text %s, last %r" % (
                what, want_text[:60], want_last, rc, "found" if want_text in out else "NOT found", last[:80]))
    src = read(RO).decode()
    for name, old, new, seed, sel in RO_MUTANTS:
        if src.count(old) != 1:
            tri("ro_mutant_" + name, False, "the text occurs %d times" % src.count(old))
            continue
        d = os.path.join(TRY, "mut", "ro-" + name, T11)
        fresh(os.path.join(TRY, "mut", "ro-" + name))
        os.makedirs(d)
        p = os.path.join(d, "readout.py")
        with open(p, "w") as f:
            f.write(src.replace(old, new))
        root, sout = seed_out[seed]
        rc, out, err = run([p, "--root", root])
        a, b = line_of(sout, sel), line_of(out, sel)
        tri("ro_mutant_" + name, a != b, "seed %s, compared line %s: the readout %r, the mutant (rc=%d) %r" % (
            seed, sel if sel == "last" else "named", a[:90], rc, b[:90] if rc == 0 else
            (err.strip().split("\n") or [""])[-1][:90]))


def rc_files():
    """(scratch rels, build rels) readcheck.py reads."""
    s = ["step4/records/build-t11.txt"] + ["step4/records/clone-%s-deploy-manifest.txt" % m for m in
                                           ("ref", "m-reference", "m-logblock", "m-contract-only-1",
                                            "m-ai-patch-1", "m-ai-patch-2")]
    for r in [R2D] + R6A:
        s += ["runs/%s/%s" % (r, n) for n in ("run.txt", "serial.log", "qemu-line.txt", "ref-qemu.txt")]
        if r != R2D:
            s += ["runs/%s/ktrace/%s" % (r, n) for n in ("extract.txt", "decode.txt")]
    b2d = "028b9279886c33fabc8a77d86c7004652ec4da3178784c463370dcf181b4459f"
    b6a = "8d6016662a443cf795caeb6e7df208e871b839d12afa377ba4e06bac35e66e3d"
    b = ["t11/qnx-target.txt", "t11/qnx-image-lab.txt", "run-block/%s-20261205T193121Z.log" % b2d,
         "run-block/%s-20261205T193121Z-guard.txt" % b2d, "run-block/%s-20261205T212324Z.log" % b6a,
         "run-block/%s-20261205T212324Z-guard.txt" % b6a, "run-block/%s-20261205T194547Z.log" % b6a] + \
        ["run/%s/serial.log" % c for c in COMMITTED]
    return s, b


def rc_checks(out):
    return {m.group(1): m.group(2) for m in re.finditer(r"(?m)^check (\S+): (ok|FAIL)", out)}


def rc_root(name, smods, bmods):
    root = os.path.join(TRY, "rc", name)
    fresh(root)
    s, b = rc_files()
    plant(os.path.join(root, "scratch"), s, os.path.join(HOME, "t11-scratch"), smods)
    plant(os.path.join(root, "build"), b, os.path.join(REPO, "build"), bmods)
    return root


def scr(rel):
    return read(os.path.join(HOME, "t11-scratch", rel))


def serial_edit(run_, fn):
    raw = scr("runs/%s/serial.log" % run_).decode("latin-1")
    return fn(raw).encode("latin-1")


def od_first_hex(raw, name, new_first):
    """the first od line of dump `name` with its first byte replaced."""
    i = raw.index("=== CRASHLAB DUMP BEGIN %s " % name)
    j = raw.index("\n", i) + 1
    k = raw.index("\n", j)
    w = raw[j:k].split()
    w[0] = new_first
    return raw[:j] + " " + " ".join(w) + ("\r" if raw[j:k].endswith("\r") else "") + raw[k:]


def drop_od_line(raw, name):
    i = raw.index("=== CRASHLAB DUMP BEGIN %s " % name)
    j = raw.index("\n", i) + 1
    k = raw.index("\n", j) + 1
    return raw[:j] + raw[k:]


def rc_seeds():
    rec = scr("step4/records/build-t11.txt").decode()
    S = []

    def seed(name, what, smods, bmods, want, pin=None):
        S.append((name, what, smods, bmods, want, pin))

    def recmod(name, what, old, new, want):
        assert rec.count(old) == 1, old
        b = rec.replace(old, new).encode()
        seed(name, what, {"step4/records/build-t11.txt": b}, {}, want, sha(b))

    recmod("rec_rc_line", "a build step's rc 2", "rc make-target-ref=0\n", "rc make-target-ref=2\n",
           "build_record_steps_rc0")
    recmod("rec_trial", "trial=DIFFERS", "\ntrial=SAME", "\ntrial=DIFFERS", "build_record_trial")
    recmod("rec_src_blob", "m-ai-patch-1's source blob not equal", "equal=yes\nm-ai-patch-1_manifest",
           "equal=no\nm-ai-patch-1_manifest", "build_record_src_blob_m-ai-patch-1")
    recmod("rec_policy_tail", "the policy's last line another statement",
           "policy_last_line=allow_attach default { /dev/sim/scan };", "policy_last_line=allow_attach default { "
           "/dev/sim/lidar };", "build_record_policy_tail")
    seed("rec_pin", "one byte of the build record changed, the real pin",
         {"step4/records/build-t11.txt": rec.replace("build_t11=OK", "build_t11=OK ").encode()}, {},
         "build_record_sha256")
    man = scr("step4/records/clone-m-logblock-deploy-manifest.txt")
    seed("manifest", "the m-logblock manifest one byte longer",
         {"step4/records/clone-m-logblock-deploy-manifest.txt": man + b"\n"}, {}, "manifest_m-logblock")
    qt = read(os.path.join(REPO, "build/t11/qnx-target.txt")).decode()
    seed("owner_exit", "qnx-target.txt ends exit=2", {}, {"t11/qnx-target.txt": (qt[:qt.rindex("exit=0")] +
                                                                                 "exit=2\n").encode()},
         "owner_qnx-target.txt")

    def runmod(name, what, run_, fn, want):
        rt = scr("runs/%s/run.txt" % run_).decode()
        seed(name, what, {"runs/%s/run.txt" % run_: fn(rt).encode()}, {}, want)

    runmod("run_end", "m-logblock's run.txt qemu_rc=124", R6A[1], lambda t: t.replace("qemu_rc=0", "qemu_rc=124"),
           R6A[1] + "_run_end")
    runmod("run_serial", "t11-2d's run.txt names another serial_sha256", R2D,
           lambda t: re.sub(r"serial_sha256=[0-9a-f]{64}", "serial_sha256=" + "2" * 64, t), R2D + "_serial_sha256")
    runmod("run_image_file", "m-ai-patch-2's ifs line another sha256", R6A[4],
           lambda t: re.sub(r"(file m-ai-patch-2_ifs \S+ sha256=)[0-9a-f]{64}", r"\g<1>" + "3" * 64, t),
           R6A[4] + "_image_files")
    q = scr("runs/%s/qemu-line.txt" % R6A[0]).decode()
    seed("qemu_icount", "m-reference's QEMU line with -icount shift=0",
         {"runs/%s/qemu-line.txt" % R6A[0]: q.replace(" -nic none", " -icount shift=0 -nic none").encode()}, {},
         R6A[0] + "_qemu_line")
    q = scr("runs/%s/qemu-line.txt" % R2D).decode()
    seed("qemu_timeout", "t11-2d's QEMU line with timeout 1200",
         {"runs/%s/qemu-line.txt" % R2D: q.replace("--kill-after=10 3600 ", "--kill-after=10 1200 ").encode()}, {},
         R2D + "_qemu_line")
    seed("dump_program", "t11-2d's bin/simd dump: its first byte 7e",
         {"runs/%s/serial.log" % R2D: serial_edit(R2D, lambda r: od_first_hex(r, "bin/simd", "7e"))}, {},
         R2D + "_programs")
    seed("dump_scenario", "t11-2d's fixtures2d/d-aisle.scn dump: its first byte 20",
         {"runs/%s/serial.log" % R2D: serial_edit(R2D, lambda r: od_first_hex(r, "fixtures2d/d-aisle.scn", "20"))},
         {}, R2D + "_scenarios")
    seed("dump_matrix_program", "m-contract-only-1's simd dump: its first byte 7e",
         {"runs/%s/serial.log" % R6A[2]: serial_edit(R6A[2], lambda r: od_first_hex(r, "simd", "7e"))}, {},
         R6A[2] + "_programs")
    seed("dump_not_whole", "m-reference's reference dump: one od line gone",
         {"runs/%s/serial.log" % R6A[0]: serial_edit(R6A[0], lambda r: drop_od_line(r, "reference"))}, {},
         R6A[0] + "_dumps_whole")
    # the log ends with the guest shell's prompt and no line end: the planted line starts a line of its own
    seed("done_twice", "m-ai-patch-2's log: a second DONE line after the prompt's line",
         {"runs/%s/serial.log" % R6A[4]: serial_edit(R6A[4], lambda r: r + "\r\n=== CRASHLAB DONE rc=0\r\n")}, {},
         R6A[4] + "_done_line")
    d = scr("runs/%s/ktrace/decode.txt" % R6A[3]).decode()
    seed("decode_same", "m-ai-patch-1's decode record same=no",
         {"runs/%s/ktrace/decode.txt" % R6A[3]: d.replace("same=yes", "same=no").encode()}, {},
         R6A[3] + "_ktrace_decode_twice_same")
    x = scr("runs/%s/ktrace/extract.txt" % R6A[1]).decode()
    seed("extract", "m-logblock's extract record extract=FAIL",
         {"runs/%s/ktrace/extract.txt" % R6A[1]: x.replace("extract=OK", "extract=FAIL").encode()}, {},
         R6A[1] + "_ktrace_extract")
    _, bfiles = rc_files()
    l6 = read(os.path.join(REPO, "build", bfiles[4])).decode()
    seed("block_summary", "the 6.A log's summary says 5:m-ai-patch-2 exit=1", {},
         {bfiles[4]: l6.replace("5:m-ai-patch-2 exit=0", "5:m-ai-patch-2 exit=1").encode()}, "block_6a_summary")
    seed("block_guard", "the 2D block's guard file says FAIL", {},
         {bfiles[3]: b"execguard: FAIL (planted)\n"}, "block_2d_guard_pass")
    return S


RC_MUTANTS = [  # (name, old, new, seed, the check that must stop failing)
    ("cm_programs_2d", 'ok(set(progs) == set(staged) and len(same) == len(staged), run + "_programs",',
     'ok(True, run + "_programs",', "dump_program", R2D + "_programs"),
    ("cm_programs_matrix", 'ok(set(dm) == set(staged) and len(same) == len(staged), run + "_programs",',
     'ok(True, run + "_programs",', "dump_matrix_program", R6A[2] + "_programs"),
    ("cm_qemu_equal", ' and qline == rline, run + "_qemu_line",', ', run + "_qemu_line",', "qemu_timeout",
     R2D + "_qemu_line"),
    ("cm_decode", 'any(re.match(r"decode row=M5 same=yes ", l) for l in del_)', "True", "decode_same",
     R6A[3] + "_ktrace_decode_twice_same"),
    ("cm_rc_lines", 'bad = [l for l in rcs if not l.endswith("=0")]', "bad = []", "rec_rc_line",
     "build_record_steps_rc0"),
    ("cm_done", "ok(len(done) == 1,", "ok(len(done) >= 1,", "done_twice", R6A[4] + "_done_line"),
    ("cm_whole", "whole = [k for k, v in dm.items() if v is None or not v[2]]", "whole = []", "dump_not_whole",
     R6A[0] + "_dumps_whole"),
    ("cm_summary", "ok(summ in ls,", "ok(True,", "block_summary", "block_6a_summary"),
    ("cm_scenarios", "eq += bool(blob is not None and dm[k] and dm[k][1] == blob)", "eq += 1", "dump_scenario",
     R2D + "_scenarios"),
    ("cm_pin", 'ok(b is not None and sha(b) == BUILD_SHA, "build_record_sha256"', 'ok(b is not None, '
     '"build_record_sha256"', "rec_pin", "build_record_sha256"),
    ("cm_src_blob", 'ok(len(src) == 1 and src[0].endswith(" equal=yes") and', "ok(len(src) == 1 and",
     "rec_src_blob", "build_record_src_blob_m-ai-patch-1"),
    ("cm_run_end", 'ok(kv("accel") == "tcg" and kv("qemu_rc") == "0" and', 'ok(kv("accel") == "tcg" and',
     "run_end", R6A[1] + "_run_end"),
]


def part_readcheck():
    print("== part 2: readcheck.py")
    root = rc_root("base", {}, {})
    rc, out, err = run([RC, "--scratch", os.path.join(root, "scratch"), "--build", os.path.join(root, "build")])
    ch = rc_checks(out)
    tri("rc_base", rc == 0 and out.rstrip().endswith("readcheck=PASS (115 checks)") and len(ch) == 115,
        "planted links to the originals: last %r" % line_of(out, "last"))
    seeds = {}
    for name, what, smods, bmods, want, pin in rc_seeds():
        root = rc_root(name, smods, bmods)
        args = [RC, "--scratch", os.path.join(root, "scratch"), "--build", os.path.join(root, "build")]
        if pin:
            args += ["--pin-build", pin]
        rc, out, err = run(args)
        ch = rc_checks(out)
        failed = sorted(k for k, v in ch.items() if v == "FAIL")
        seeds[name] = (args, ch)
        tri("rc_seed_" + name, rc == 1 and ch.get(want) == "FAIL" and "readcheck=FAIL" in line_of(out, "last"),
            "%s; want %s FAIL; got rc=%d, failed %s" % (what, want, rc, failed[:4]))
    src = read(RC).decode()
    repo_line = 'REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))'
    assert src.count(repo_line) == 1
    for name, old, new, seed, check in RC_MUTANTS:
        if src.count(old) != 1:
            tri("rc_mutant_" + name, False, "the text occurs %d times" % src.count(old))
            continue
        d = os.path.join(TRY, "mut", "rc-" + name)
        fresh(d)
        p = os.path.join(d, "readcheck.py")
        with open(p, "w") as f:
            f.write(src.replace(repo_line, "REPO = %r" % REPO).replace(old, new))
        args, ch0 = seeds[seed]
        rc, out, err = run([p] + args[1:])
        ch = rc_checks(out)
        tri("rc_mutant_" + name, ch0.get(check) == "FAIL" and ch.get(check) == "ok",
            "seed %s: %s is %s with readcheck.py, %s with the mutant (rc=%d)" % (seed, check, ch0.get(check),
                                                                                ch.get(check), rc))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def copy_tries(path, tag):
    """the copy_runs.py tries on the module at path; {name: (met, detail)}."""
    m = load(path, "copy_runs_" + tag)
    got = {}
    planted_tmp = "/planted-tmpdir-value"
    old_env = os.environ.get("TMPDIR")
    os.environ["TMPDIR"] = planted_tmp
    try:
        # the planted lines are built here and never printed: a record that quotes them would trip A5's check
        hr, tr = "/" + "home" + "/", "/" + "tmp" + "/"
        for name, what, line, want in (
                ("scan_home", "the home folder's path", "x " + HOME + "/a", "the home folder"),
                ("scan_home_root", "another user's folder under the home root", "x " + hr + "someone",
                 "the home root"),
                ("scan_tmp", "a path under the temporary root", "x " + tr + "a", "the temporary root"),
                ("scan_tmpdir", "TMPDIR's planted value", "x " + planted_tmp + "/b", "TMPDIR's value"),
                ("scan_login", "the login name as a word", "user " + LOGIN + " here", "the login name")):
            hits = m.scan("x", ("ok line\n" + line + "\n").encode())
            got[name] = ((want, 2) in hits, "line 2 holds %s: flagged as %r" % (what, hits))
        hits = m.scan("x", ("x" + LOGIN + "y and " + LOGIN + "_z\n").encode())
        got["scan_login_word"] = (hits == [], "the login name inside a longer word: %r" % hits)
    finally:
        if old_env is None:
            del os.environ["TMPDIR"]
        else:
            os.environ["TMPDIR"] = old_env
    raw = ("boot\r\n=== CRASHLAB DUMP BEGIN bin/x 32\r\n 7f 45\r\n 4c 46\r\n=== CRASHLAB DUMP END bin/x\r\n"
           "=== CRASHLAB DUMP BEGIN out/controller.p-2d.txt 2\r\n 41 0a\r\n=== CRASHLAB DUMP END "
           "out/controller.p-2d.txt\r\n=== CRASHLAB KDUMP BEGIN M5 3\r\n 01 02 03\r\n=== CRASHLAB KDUMP END M5\r\n"
           "done\r\n").encode()
    want = ["1: boot", "2: === CRASHLAB DUMP BEGIN bin/x 32", "[2 lines left out]", "5: === CRASHLAB DUMP END bin/x",
            "6: === CRASHLAB DUMP BEGIN out/controller.p-2d.txt 2", "7:  41 0a",
            "8: === CRASHLAB DUMP END out/controller.p-2d.txt", "9: === CRASHLAB KDUMP BEGIN M5 3",
            "[1 lines left out]", "11: === CRASHLAB KDUMP END M5", "12: done"]
    ex = m.excerpt("planted", raw).decode().split("\n")
    got["excerpt_rule"] = (ex[1:-1] == want and ex[-1] == "", "the planted log's excerpt: %r" % ex[1:-1])
    try:
        m.excerpt("planted", b"=== CRASHLAB DUMP BEGIN bin/x 2\n 01 02\n")
        got["excerpt_unended"] = (False, "an unended dump was not refused")
    except SystemExit:
        got["excerpt_unended"] = (True, "an unended dump refused (SystemExit)")
    pl = os.path.join(TRY, "copy", "out-" + tag)
    fresh(pl)
    src = os.path.join(REPO, E)
    for dp, dn, fn in os.walk(src):
        for f in fn:
            rel = os.path.relpath(os.path.join(dp, f), src)
            dest = os.path.join(pl, rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            os.symlink(os.path.join(dp, f), dest)
    victim = os.path.join(pl, R6A[4], "run.txt")
    b = read(victim)
    os.unlink(victim)
    with open(victim, "wb") as f:
        f.write(b.replace(b"qemu_rc=0", b"qemu_rc=1"))
    rc, out, err = run([path, "--out", pl, "--check"])
    got["check_differs"] = (rc == 1 and ("check %s/run.txt DIFFERS" % R6A[4]) in out and
                            line_of(out, "last").startswith("copy_check=FAIL"),
                            "a planted copy folder with %s/run.txt changed: rc=%d, last %r" % (R6A[4], rc,
                                                                                              line_of(out, "last")))
    return got


CR_MUTANTS = [
    ("km_login", '("the login name", bool(word.search(l)))', '("the login name", False)', "scan_login"),
    ("km_tmpdir", "(\"TMPDIR's value\", bool(tmpv) and tmpv in l)", "(\"TMPDIR's value\", False)", "scan_tmpdir"),
    ("km_keep", 'skip = mb.group(1) == "KDUMP" or not name.startswith("out/controller.")',
     'skip = mb.group(1) == "KDUMP"', "excerpt_rule"),
    ("km_unended", 'refuse("%s: the section %s never ends" % (run, name))', "pass", "excerpt_unended"),
    ("km_check", "same = have == b", "same = True", "check_differs"),
]


def part_copy():
    print("== part 3: copy_runs.py")
    got = copy_tries(CR, "real")
    for name, (met, detail) in got.items():
        tri("cr_" + name, met, detail)
    src = read(CR).decode()
    for name, old, new, which in CR_MUTANTS:
        if src.count(old) != 1:
            tri("cr_mutant_" + name, False, "the text occurs %d times" % src.count(old))
            continue
        d = os.path.join(TRY, "mut", "cr-" + name)
        fresh(d)
        p = os.path.join(d, "copy_runs.py")
        with open(p, "w") as f:
            f.write(src.replace(old, new))
        g = copy_tries(p, name)
        tri("cr_mutant_" + name, got[which][0] and not g[which][0],
            "try %s: met with copy_runs.py, %s with the mutant" % (which, "met" if g[which][0] else "not met"))


def main():
    fresh(TRY)
    print("# readout_tries.py (T-11, NEXT 101 item 2) sha256=%s; readout.py %s, readcheck.py %s, copy_runs.py %s" % (
        sha(read(os.path.realpath(__file__))), sha(read(RO)), sha(read(RC)), sha(read(CR))))
    part_readout()
    part_readcheck()
    part_copy()
    bad = [n for n, g in results if not g]
    print("readout_tries: %d of %d tries gave what they should; not met: %s" % (len(results) - len(bad), len(results),
                                                                               ", ".join(bad) if bad else "none"))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
