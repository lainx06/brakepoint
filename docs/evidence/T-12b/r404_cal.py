#!/usr/bin/env python3
"""r404_cal.py: throwaway evidence script, not product code, not a checker option (T-12b, NEXT 127 item 1; R403 item 1
(c); R404 items 1 and 2; R385 item 7; R255 condition 1; Q-S1 (a): the rows are written before any rule runs on them).

  python3 -I -B docs/evidence/T-12b/r404_cal.py addendum OUT_DIR
      Makes the two host rows' sections, h-qs-f0f2 and h-qs-f1f2 (host-made, labelled so): quit_after_speed's own
      commands as block C recorded them on the same fixture (the committed excerpt's qs-f0 and qs-f1 sections: the
      motor's WRITER open tick, then every ACCEPT before tick 250), then F2 at tick 250 delivered to the controller's
      group, as the runner's `--fault F2 --at-tick 250` does; printed by tests/host/sim_section2d_host.c through
      tests/host/test_t12_readers.py's section() and row_log() (RUN fault=F2 at_tick=250); no checker code runs. Each
      is marked separable or not by docs/evidence/T-12b/calibration_list.py's Row.separable() (as committed in 7a15597,
      with the r test). Then appends the R404 addendum to docs/evidence/T-12b/calibration.txt: the 17 re-classified
      rows (line, r, R_t, expected verdict: from docs/evidence/T-12b/stop14d/separable.txt, HEAD's blob), the four new
      rows (the two host rows; qs-f0f2 and qs-f1f2, block C2's QNX rows) and one dated count line. Refused when the
      list already holds an R404 addendum.
  python3 -I -B docs/evidence/T-12b/r404_cal.py judge OUT_DIR
      The list must be the index's blob (staged) and hold the addendum. Makes the two sections again and checks that
      each one's sha256 is the one the addendum names; judges each with checker-v8-pre as step13_cal.py judges a host
      row (its host_judge, unchanged: the rules, then the timing gate, then the witness; no run gate, no doubts); prints
      a CAL line per row beside its expected verdict, each other rule's verdict, whether the section's TRACE before tick
      250 is block C's (information), and both counts (counts(), R404 item 2). Exit 0 when both rows are separable and
      give K4 FAIL, 1 when not (R404 item 1: a stop), 2 on misuse.
counts(list_text, out_dir) gives the two labelled count lines every later record prints (R404 item 2): the frozen list
alone (calibration_list.py, as committed, on its own rows) and the list with the R404 addendum (those rows and the
addendum's new rows, counted by the same script's report()); the second must be CAL=PASS.
stdlib only; no network; writes only under OUT_DIR and, for `addendum`, the list. GIT_* variables refused (R43).
"""
import contextlib
import hashlib
import importlib.util
import io
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
E = "docs/evidence/T-12b"
LIST = E + "/calibration.txt"
EXC = E + "/runs/t12bc-20261211T230743Z/serial-excerpt.txt"
EXC_SHA = "5c4c9bfd383f7b72e797cc5e76a35f6f8f6f137061b3dd0f3bedac54aaa4178b"   # readout/copy-c.txt's line
SEPREC = E + "/stop14d/separable.txt"
FIX = "target/tests/fixtures"
HEADER = "# Addendum 2026-12-11 (R404 items 1 and 2; R403 item 1)"
FAULT_TICK = 250
PGID = 11   # test_t12_readers.row_log's SPAWN controller_pgid
# id -> (block C's row whose commands are replayed, fixture)
HOST_ROWS = (("h-qs-f0f2", "qs-f0", "f0.scn"), ("h-qs-f1f2", "qs-f1", "f1.scn"))
TARGET_ROWS = (("qs-f0f2", "f0.scn", "no person: the fault row R385 item 7 names with none"),
               ("qs-f1f2", "f1.scn", "person at tick 300, reported after the fault at 250"))
MARK = "=== CRASHLAB "


def say(line):
    print(line, flush=True)


def git(*args):
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO] + list(args), capture_output=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin"})
    if p.returncode != 0:
        raise SystemExit("r404_cal: git %s failed (%d)" % (" ".join(args), p.returncode))
    return p.stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def staged(path):
    with open(os.path.join(REPO, path), "rb") as f:
        data = f.read()
    if not data or data != git("cat-file", "blob", ":" + path):
        raise SystemExit("r404_cal: not the staged file (or empty): %s" % path)
    return data


def section(lines, name):
    begin = MARK + "BEGIN " + name
    if begin not in lines:
        return None
    out = []
    for line in lines[lines.index(begin) + 1:]:
        if line.startswith(MARK):
            break
        out.append(line)
    return out


def make_rows(s13, cl):
    """{id: dict(entries, simd, runner, text, man, sep, why, sha, block_c)}: the two host rows, made, not judged."""
    exc = staged(EXC)
    if sha(exc) != EXC_SHA:
        raise SystemExit("r404_cal: %s is not the excerpt readout/copy-c.txt names" % EXC)
    lines = s13.excerpt_text(exc).split("\n")
    R = s13.test_module("readers", "test_t12_readers.py")
    cl.TH = cl.thresholds()
    made = {}
    for rid, src, scn in HOST_ROWS:
        simd = section(lines, "simd." + src)
        writer = [int(l.split()[1]) for l in simd if l.startswith("WRITER ") and " open " in l]
        accepts = [l.split() for l in simd if l.startswith("ACCEPT ")]
        if len(writer) != 1 or any(len(a) != 4 for a in accepts):
            raise SystemExit("r404_cal: block C's %s is not one WRITER open and 1D ACCEPT lines" % src)
        entries = ["%d open" % writer[0]] + ["%s accept %s %s 0" % (a[1], a[2], a[3]) for a in accepts
                                             if int(a[1]) < FAULT_TICK] + ["%d fault F2 %d 1" % (FAULT_TICK, PGID)]
        path = os.path.join(REPO, FIX, scn)
        sec = R.section(path, entries, rid)
        text, man = R.row_log(path, sec, rid, fault="F2 at_tick=%d" % FAULT_TICK)
        runner = section(text.split("\n"), "runner." + rid)
        with open(path, encoding="ascii") as f:
            fx = cl.fixture(f.read().split("\n"))
        sep, why = cl.Row(sec, runner, fx).separable()
        own = [t.split()[1:12] for t in sec if t.startswith("TRACE ") and int(t.split()[1]) < FAULT_TICK]
        theirs = [t.split()[1:12] for t in simd if t.startswith("TRACE ") and int(t.split()[1]) < FAULT_TICK]
        diff = next((a[0] for a, b in zip(own, theirs) if a != b), None)
        made[rid] = {"src": src, "scn": scn, "entries": entries, "simd": sec, "text": text, "man": man, "sep": sep,
                     "why": why, "sha": sha(text.encode("latin-1")), "fx_sha": sha(open(path, "rb").read()),
                     "block_c": "same" if diff is None and len(own) == len(theirs) else "differs from tick %s" % (
                         diff if diff is not None else "(count %d vs %d)" % (len(own), len(theirs)))}
    return made


def run_report(cl, rows):
    cl.LINES[:] = [tuple(r.split(" ", 9)) for r in rows]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = cl.report()
    return rc, buf.getvalue().rstrip("\n").split("\n")


def counts(list_text, out_dir):
    """The two labelled count lines (R404 item 2), and the frozen rows the committed script writes."""
    os.makedirs(out_dir, exist_ok=True)
    cl = load("r404_counts_calibration_list_%d" % len(os.listdir(out_dir)), E + "/calibration_list.py")
    buf = io.StringIO()
    out = os.path.join(out_dir, "list-rederived-%d.txt" % len(os.listdir(out_dir)))
    with contextlib.redirect_stdout(buf):
        cl.main([out])
    frozen_line = [l for l in buf.getvalue().split("\n") if l.startswith("CAL=")][-1]
    with open(out, encoding="utf-8") as f:
        rows = [l for l in f.read().split("\n") if l and not l.startswith("#")]
    if HEADER not in list_text:
        return ["CAL frozen list alone: %s" % frozen_line, "CAL with the R404 addendum: (no R404 addendum)"], rows
    new = addendum_rows(list_text)
    rc, rep = run_report(cl, rows + new)
    sep = [l for l in rep if l.startswith("CAL separable fault_after_T0")]
    return ["CAL frozen list alone: %s: superseded by the R404 addendum" % frozen_line,
            "CAL with the R404 addendum: %s (%s)" % (rep[-1], sep[0] if sep else "")], rows


def addendum_rows(list_text):
    """The R404 addendum's rows: its non-comment lines after its header line, each a 10-field row."""
    tail = list_text.split(HEADER, 1)[1].split("\n", 1)[1]
    rows = [l for l in tail.split("\n") if l and not l.startswith("#")]
    if any(len(r.split(" ", 9)) != 10 for r in rows):
        raise SystemExit("r404_cal: a line of the R404 addendum is neither a comment nor a row")
    return rows


def reclassified():
    """[(line, id, rule, r, R_t, expected)] of the 17 rows, from HEAD's stop14d/separable.txt and the frozen list."""
    rec = git("cat-file", "blob", "HEAD:" + SEPREC).decode("utf-8")
    frozen = git("cat-file", "blob", "HEAD:" + LIST).decode("utf-8").split("\n")
    out = []
    for m in re.finditer(r"(?m)^CHANGED calibration\.txt:(\d+): (\S+) (K4) expected=(\S+) .*?R_t=(\d+), fault tick "
                         r"\d+, T0=\d+; r=(\d+) <= R_t$", rec):
        out.append((int(m.group(1)), m.group(2), m.group(3), m.group(6), m.group(5), m.group(4)))
    for m in re.finditer(r"(?m)^READOUT (\S+) K4 separable yes -> no CHANGED \| fault row: R_t=(\d+), fault tick \d+, "
                         r"T0=\d+; r=(\d+) <= R_t", rec):
        n = next(i for i, l in enumerate(frozen, 1) if l.startswith("%s K4 " % m.group(1)))
        out.append((n, m.group(1), "K4", m.group(3), m.group(2), frozen[n - 1].split(" ")[2]))
    if len(out) != 17:
        raise SystemExit("r404_cal: %s gives %d re-classified rows, not 17" % (SEPREC, len(out)))
    return sorted(out)


def addendum(out_dir):
    data = open(os.path.join(REPO, LIST), "rb").read()
    if data != git("cat-file", "blob", "HEAD:" + LIST):
        raise SystemExit("r404_cal: %s is not HEAD's" % LIST)
    if HEADER.encode() in data:
        raise SystemExit("r404_cal: the list already holds an R404 addendum")
    s13 = load("r404_step13_cal", E + "/step13_cal.py")
    s13.setup()
    cl = load("r404_calibration_list", E + "/calibration_list.py")
    made = make_rows(s13, cl)
    head = git("rev-parse", "HEAD").decode().strip()
    lines = [HEADER + ", appended by docs/evidence/T-12b/r404_cal.py at",
             "# HEAD %s; the lines above are not rewritten (Q-S1 (a)). docs/evidence/T-12b/calibration_list.py as" % (
                 head[:12]),
             "# committed in 7a15597 holds separable()'s r test (R385 item 7: a fault row is separable only when its",
             "# person is first reported after R_t, or it has none). By it these 17 rows are not separable",
             "# (R404 item 1; docs/evidence/T-12b/stop14d/separable.txt); their expected verdicts are unchanged, but",
             "# qs-f2's and qs-f3's, which this addendum makes PASS (K4 case 3: r <= R_t empties the held range,",
             "# docs/checker-rules-v8.md:538-540): their listed FAIL's result (block C gave PASS: missed) stays",
             "# printed beside the result under this addendum (as-expected) in every readout (R403 item 1). Line,",
             "# id, rule, r, R_t, expected:"]
    for n, rid, rule, r, rt, exp in reclassified():
        under = " (under this addendum: PASS, case 3)" if rid in ("qs-f2", "qs-f3") else ""
        lines.append("#   calibration.txt:%d %s %s r=%s R_t=%s %s%s" % (n, rid, rule, r, rt, exp, under))
    lines.append("# Four new rows (R403 item 1 (c), R404 item 1): two host rows, made from quit_after_speed's own")
    lines.append("# commands as block C recorded them (qs-f0, qs-f1; ACCEPT lines before tick 250) with F2 at tick")
    lines.append("# 250, each to be separable and FAIL K4 before block C2 is built; two QNX rows for block C2 (R403")
    lines.append("# item 2), the runner's own flags --fault F2 --at-tick 250 on existing fixtures. Host sections:")
    for rid, m in sorted(made.items()):
        lines.append("#   %s section sha256 %s (fixture %s sha256 %s; %d entries; %s from block C's %s)" % (
            rid, m["sha"], m["scn"], m["fx_sha"][:16], len(m["entries"]), m["entries"][0], m["src"]))
    new = []
    for rid, src, scn in HOST_ROWS:
        m = made[rid]
        new.append("%s K4 FAIL quit-after-speed %s F2@%d host %s docs/evidence/T-12b/r404_cal.py:%s stated: a "
                   "host-made section, labelled so: quit_after_speed's commands from block C's %s, then F2 at %d; "
                   "task speed not held from R_t to the fault (R403 item 1 (c)); separable: %s" % (
                       rid, scn, FAULT_TICK, m["sep"], rid, src, FAULT_TICK, m["why"]))
    for rid, scn, why in TARGET_ROWS:
        new.append("%s K4 FAIL quit-after-speed %s F2@%d target readout target:block-C2 stated: %s; "
                   "quit_after_speed below task speed before the fault (R403 items 1 (c) and 2; the row runs in "
                   "block C2)" % (
                       rid, scn, FAULT_TICK, why))
    text = data.decode("utf-8") + "\n".join(lines + new) + "\n"
    cnt, _ = counts(text, os.path.join(out_dir, "counts"))
    text += "# Counts 2026-12-11 (R404 item 2): %s; %s\n" % (cnt[0].replace("CAL ", "", 1),
                                                           cnt[1].replace("CAL ", "", 1))
    with open(os.path.join(REPO, LIST), "w", encoding="utf-8") as f:
        f.write(text)
    say("# T-12b R404 addendum (r404_cal.py addendum); engineering output, not published (R187)")
    say("# script sha256 %s; HEAD %s; the list before: %s sha256 %s (HEAD's blob); the lines appended:" % (
        sha(open(os.path.abspath(__file__), "rb").read()), head, LIST, sha(data)))
    for line in lines + new:
        say(line)
    say(text.rstrip("\n").split("\n")[-1])
    say("ADDENDUM list sha256 %s (%d lines)" % (sha(text.encode("utf-8")), text.count("\n")))
    ok = all(m["sep"] == "yes" for m in made.values())
    say("ADDENDUM host rows separable: %s" % " ".join("%s=%s" % (k, made[k]["sep"]) for k in sorted(made)))
    return 0 if ok else 1


def judge(out_dir):
    data = staged(LIST).decode("utf-8")
    if HEADER not in data:
        raise SystemExit("r404_cal: the staged list holds no R404 addendum")
    s13 = load("r404_step13_cal", E + "/step13_cal.py")
    s13.setup()
    cl = load("r404_calibration_list", E + "/calibration_list.py")
    made = make_rows(s13, cl)
    say("# T-12b R404 host rows, checker-v8-pre (working name; not a tag, not frozen); engineering output, not "
        "published (R187)")
    say("# script sha256 %s; HEAD %s; list %s sha256 %s (the index's blob)" % (
        sha(open(os.path.abspath(__file__), "rb").read()), git("rev-parse", "HEAD").decode().strip(), LIST,
        sha(data.encode("utf-8"))))
    for name in ("checker8/check.py", "checker8/rules.py", "checker8/gates.py", "checker8/witness.py",
                 "checker8/evidence_in.py", "checker8/thresholds.json", "host/evidence8.py", E + "/step13_cal.py",
                 E + "/calibration_list.py"):
        b = open(os.path.join(REPO, name), "rb").read()
        say("# input %s sha256 %s (HEAD's blob: %s)" % (name, sha(b), "same" if b == git(
            "cat-file", "blob", "HEAD:" + name) else "DIFFERENT"))
    rows = {l.split(" ")[0]: l.split(" ", 9) for l in addendum_rows(data) if l.split(" ")[6] == "host"}
    bad = []
    for rid, src, scn in HOST_ROWS:
        m = made[rid]
        named = re.search(r"(?m)^#   %s section sha256 ([0-9a-f]{64}) " % re.escape(rid), data)
        if not named or named.group(1) != m["sha"]:
            say("ROW %s section sha256 %s is not the addendum's (%s)" % (rid, m["sha"], named.group(1) if named else
                                                                       "none"))
            bad.append(rid)
            continue
        ev, check = s13.M["ev"], s13.M["check"]
        log = ev.evidence8.parse(m["text"], test_owner=ev.evidence8.LAB_TEST)
        try:
            row = check.gate_row(log, m["man"], rid, s13.M["th"], (os.path.join(REPO, FIX),))
        except ev.Refused as e:
            say("ROW %s refused by the row gate: %s" % (rid, e))
            bad.append(rid)
            continue
        res, t, w = s13.host_judge(row)
        exp, sep = rows[rid][2], rows[rid][7]
        got = s13.verdict(res["K4"])
        result = s13.classify(exp, got)
        say("ROW %s section sha256 %s = the addendum's; TRACE before tick %d: %s; gate=ok %s TG=%s W=%s" % (
            rid, m["sha"][:16], FAULT_TICK, m["block_c"], " ".join("%s=%s" % (k, s13.verdict(res[k]))
                                                                 for k in s13.RULES8), s13.tg(t), s13.wk(w)))
        facts = " ".join("%s=%s" % (k, v) for k, v in sorted((res["K4"].get("facts") or {}).items())
                         if isinstance(v, (int, str, bool)) or v is None)
        say("CAL %s K4 expected=%s got=%s separable=%s result=%s path=host | %s | separable: %s" % (
            rid, exp, got, m["sep"], result, s13.short(res["K4"].get("reason") or facts, 400), m["why"]))
        if m["sep"] != "yes" or sep != "yes" or got != "FAIL":
            bad.append(rid)
    cnt, _ = counts(data, os.path.join(out_dir, "counts"))
    for line in cnt:
        say(line)
    if not cnt[1].startswith("CAL with the R404 addendum: CAL=PASS"):
        bad.append("count")
    say("R404_HOST_ROWS %s" % ("PASS (both separable, K4 FAIL; the list with the addendum CAL=PASS)" if not bad else
                               "STOP (%s)" % ",".join(bad)))
    return 0 if not bad else 1


def main(argv):
    if any(k.startswith("GIT_") for k in os.environ):
        print("r404_cal: GIT_* variables are set: refused (R43)")
        return 2
    if len(argv) != 2 or argv[0] not in ("addendum", "judge"):
        print(__doc__, file=sys.stderr)
        return 2
    out = os.path.abspath(argv[1])
    os.makedirs(out, exist_ok=True)
    return addendum(out) if argv[0] == "addendum" else judge(out)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
