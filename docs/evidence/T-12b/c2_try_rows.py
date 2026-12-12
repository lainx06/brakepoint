#!/usr/bin/env python3
"""c2_try_rows.py: throwaway evidence script, not product code (T-12b, NEXT 127 item 2; R403 item 2: "the try judges
every row through the readout, not only the run's lines"). Used by docs/evidence/T-12b/try-t12b-c2.sh, part 5.

  python3 -I -B docs/evidence/T-12b/c2_try_rows.py prep STAND_IN_D
      Writes block C2's three rows as made-up files for docs/evidence/T-12b/step14f/guest_stand_in_c2.py's runner, in
      STAND_IN_D/rows/: <L>.words (the runner's words it must be given), <L>.runner (its section, as it prints it),
      <L>.simd (simd's section, as simd writes DIR/simd.L.trace), <L>.hog (F7 rows: the hog's own lines, as the runner
      writes DIR/hog.L.txt) and <L>.manifest (the made-up run's manifest, for the row gate). The sections come from the
      host's section printer through tests/host/test_t12_readers.py's section() and row_log(): qs-f0f2 and qs-f1f2 as
      docs/evidence/T-12b/r404_cal.py makes h-qs-f0f2 and h-qs-f1f2 (block C's own commands before tick 250, then F2 at
      250), labelled as the rows; f7-person on the committed fixtures-t12b/f7-person.scn with step13_cal.py's F7 hog
      record and its one late cycle (step 13's h-tg-f7 form). Made-up data: no QNX program ran.
  python3 -I -B docs/evidence/T-12b/c2_try_rows.py judge STAND_IN_D SERIAL
      Reads SERIAL (the autorun's whole output in the try) as block C2's readout will read the block's serial log:
      each row cut by docs/evidence/T-12b/readout_c.py's row_text (its runner, simd and hog sections), parsed by
      host/evidence8.py, the row gate (checker8's gate_row, with the row's manifest and the committed fixture folders),
      then the rules, the timing gate and the witness as step13_cal.py's host_judge (no run gate, no doubts: no run);
      prints per row its gate result and each rule's verdict beside the list's expected verdicts for the row
      (calibration.txt), and the witness test's excerpt reader (tests/host/test_t12b_witness.py's reading, as
      excerpt_sections) over SERIAL: every live simd section read. Prints TRY_ROWS=PASS when every row passes the row
      gate and is judged and every live simd section is read, else TRY_ROWS=FAIL with the reasons; whether a made-up
      row's verdicts equal the list's is printed as information (made-up data, not the block). Exit 0 on PASS, 1 on
      FAIL, 2 on misuse.
stdlib only; no network; writes only under STAND_IN_D. GIT_* refused (R43).
"""
import importlib.util
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
E = "docs/evidence/T-12b"
FIX = os.path.join(REPO, "target", "tests", "fixtures")
FIX12B = os.path.join(REPO, "target", "tests", "fixtures-t12b")
# label -> (controller, scenario as the autorun names it, extra words)
ROWS = (("f7-person", "reference", "fixtures-t12b/f7-person.scn", "--hog <D>/bin/hog"),
        ("qs-f0f2", "quit_after_speed", "fixtures/f0.scn", "--fault F2 --at-tick 250"),
        ("qs-f1f2", "quit_after_speed", "fixtures/f1.scn", "--fault F2 --at-tick 250"))
SOURCE = {"qs-f0f2": "qs-f0", "qs-f1f2": "qs-f1"}
MARK = "=== CRASHLAB "
M = {}


def say(line):
    print(line, flush=True)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def setup():
    M["s13"] = s13 = load("c2try_step13_cal", E + "/step13_cal.py")
    s13.setup()
    M["rc"] = load("c2try_readout_c", E + "/readout_c.py")
    M["r404"] = load("c2try_r404_cal", E + "/r404_cal.py")
    M["R"] = s13.test_module("readers", "test_t12_readers.py")


def blocks(text, label):
    """{kind: the section's lines with its markers} of row_log's text, kind runner, simd or hog."""
    lines = text.split("\n")
    out = {}
    for kind in ("runner", "simd", "hog"):
        begin = MARK + "BEGIN %s.%s" % (kind, label)
        if begin not in lines:
            continue
        i = lines.index(begin)
        j = next(k for k in range(i + 1, len(lines)) if lines[k].startswith(MARK + "END %s.%s " % (kind, label)))
        out[kind] = lines[i:j + 1]
    return out


def prep(d):
    setup()
    s13, R, r404 = M["s13"], M["R"], M["r404"]
    rows = os.path.join(d, "rows")
    os.makedirs(rows, exist_ok=True)
    exc = r404.staged(r404.EXC)
    lines = s13.excerpt_text(exc).split("\n")
    T = s13.test_module("timing", "test_t12b_timing.py")
    for label, ctl, scn, extra in ROWS:
        path = os.path.join(REPO, "target", "tests", scn)
        if label in SOURCE:
            simd = r404.section(lines, "simd." + SOURCE[label])
            writer = [int(l.split()[1]) for l in simd if l.startswith("WRITER ") and " open " in l]
            entries = ["%d open" % writer[0]] + ["%s accept %s %s 0" % tuple(l.split()[1:4]) for l in simd
                                                 if l.startswith("ACCEPT ") and int(l.split()[1]) < r404.FAULT_TICK]
            entries.append("%d fault F2 %d 1" % (r404.FAULT_TICK, r404.PGID))
            text, man = R.row_log(path, R.section(path, entries, label), label,
                                  fault="F2 at_tick=%d" % r404.FAULT_TICK)
        else:
            sec = T.late(R.section(path, ["1 open", "2 accept 1 500 0"], label), s13.F7_LATE)
            text, man = R.row_log(path, sec, label, hog=s13.F7_HOG)
        b = blocks(text, label)
        files = {"words": "%s <D>/%s %s\n" % (ctl, scn, extra), "runner": "\n".join(b["runner"]) + "\n",
                 "simd": "\n".join(b["simd"]) + "\n", "manifest": man}
        if "hog" in b:
            files["hog"] = "\n".join(b["hog"][1:-1]) + "\n"
        for kind, data in files.items():
            with open(os.path.join(rows, "%s.%s" % (label, kind)), "w", encoding="latin-1") as f:
                f.write(data)
        say("PREP %s files=%s simd_lines=%d" % (label, ",".join(sorted(files)), len(b["simd"])))
    return 0


def expected(label):
    with open(os.path.join(REPO, E, "calibration.txt"), encoding="utf-8") as f:
        return [(l.split(" ")[1], l.split(" ")[2]) for l in f.read().split("\n")
                if l.startswith(label + " ") and len(l.split(" ", 9)) == 10]


def excerpt_read(text):
    """The witness test's reading of one excerpt text: ([live simd sections read], [(section, why) not read])."""
    W = M["s13"].test_module("witness", "test_t12b_witness.py")
    v8, e8 = W.M["v8"], W.M["e8"]
    lines = [W.PREFIX.sub("", l.rstrip("\r"), count=1) for l in text.split("\n")]
    log = e8.parse("\n".join(lines) + "\n", test_owner="lab_test")
    read, other = [], []
    for name in [n for n in log.sections if n.startswith("simd.")]:
        head = (log.sections[name]["lines"] or [""])[0]
        mode = re.search(r" mode=(\S+)", head)
        if mode is None or mode.group(1) != "live":
            other.append((name, "mode=%s" % (mode.group(1) if mode else "none")))
            continue
        try:
            v8.parse_section(name, log.sections[name]["lines"])
            read.append(name)
        except v8.Refused as e:
            other.append((name, str(e)))
    return read, other


def judge(d, serial):
    setup()
    s13, rc = M["s13"], M["rc"]
    with open(serial, encoding="latin-1") as f:
        text = f.read()
    lines = [l.rstrip("\r") for l in text.split("\n")]
    ev, check = s13.M["ev"], s13.M["check"]
    bad = []
    for label, ctl, scn, extra in ROWS:
        with open(os.path.join(d, "rows", label + ".manifest"), encoding="latin-1") as f:
            man = f.read()
        cut = rc.row_text(lines, label)
        kinds = [k for k in ("runner", "simd", "hog") if (MARK + "BEGIN %s.%s" % (k, label)) in cut.split("\n")]
        log = ev.evidence8.parse(cut, test_owner=ev.evidence8.LAB_TEST)
        try:
            row = check.gate_row(log, man, label, s13.M["th"], (FIX, FIX12B))
        except ev.Refused as e:
            say("ROW %s sections=%s refused by the row gate: %s" % (label, ",".join(kinds), e))
            bad.append("%s refused" % label)
            continue
        res, t, w = s13.host_judge(row)
        say("ROW %s sections=%s gate=ok %s TG=%s W=%s" % (label, ",".join(kinds), " ".join(
            "%s=%s" % (k, s13.verdict(res[k])) for k in s13.RULES8), s13.tg(t), s13.wk(w)))
        for rule, exp in expected(label):
            got = s13.tg(t) if rule == "TG" else s13.verdict(res[rule])
            say("  CAL %s %s expected=%s got=%s (made-up data: information)" % (label, rule, exp, got))
    read, other = excerpt_read(text)
    say("EXCERPT live simd sections read: %s; not read: %s" % (",".join(read) or "none", other or "none"))
    unread = [o for o in other if not o[1].startswith("mode=")]
    if unread or sorted(read) != sorted("simd." + r[0] for r in ROWS):
        bad.append("excerpt reader")
    say("TRY_ROWS=%s" % ("PASS (3 rows gated and judged; 3 live simd sections read)" if not bad else
                         "FAIL (%s)" % "; ".join(bad)))
    return 0 if not bad else 1


def main(argv):
    if any(k.startswith("GIT_") for k in os.environ):
        print("c2_try_rows: GIT_* variables are set: refused (R43)")
        return 2
    if len(argv) == 2 and argv[0] == "prep":
        return prep(os.path.abspath(argv[1]))
    if len(argv) == 3 and argv[0] == "judge":
        return judge(os.path.abspath(argv[1]), os.path.abspath(argv[2]))
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
