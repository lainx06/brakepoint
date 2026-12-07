#!/usr/bin/env python3
"""throwaway, not product code (T-11b step 6; CLAUDE.md "every condition a check claims to test must be in its PASS
expression; show that condition failing once"; T-17's lesson: a seed whose path a broader rule also refuses shows
nothing about its own rule, so each try looks for its own rule's reason among those printed). The tries of readout.py,
readcheck.py and copy_runs.py on planted copies, under the fixed folder build/t11b/s6/tries/ (emptied first):
- readout.py --root <try>: the committed copies readout.py reads (the excerpt, run.txt, qnx-target.txt, run-block.sh's
  log) and the four scenario files, one thing changed per try; each try names the A6 word it expects and a text that
  only its own rule prints;
- readcheck.py --root <try>: the originals (serial.log, run.txt, the build record, the owner's two records, run-block's
  log and guard file), one thing changed per try; each try names the check line it expects to FAIL (and the base try
  that every check is ok);
- copy_runs.py --check --dir <try>: the copies with one byte changed, and copy_runs.leaks() on planted texts (the home
  folder, the two root folders, a TMPDIR value this script sets (a folder under its own), the login name read at run
  time).
stdlib only; no network; writes only under build/t11b/s6/. Usage (repository root):
  python3 -I -B docs/evidence/T-11b/readout_tries.py > docs/evidence/T-11b/readout/readout-tries.txt
Last line: TRIES=PASS (<n> of <n>) or TRIES=FAIL (<k> of <n>).
"""

import importlib.util
import os
import pwd
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
E = "docs/evidence/T-11b"
HOME = os.path.expanduser("~")
TRIES = os.path.join(REPO, "build", "t11b", "s6", "tries")
RUN = "t11b-20261207T205333Z"
BLK = "24d2dcb3b5467547b7210dd6336b31439c66a2889223195b191a59f88b87cd75-20261207T205333Z"
EXC = os.path.join(E, "runs", RUN, "serial-excerpt.txt")
RUNTXT = os.path.join(E, "runs", RUN, "run.txt")
TGT = os.path.join(E, "runs", "build", "qnx-target.txt")
LOG = os.path.join(E, "runs", "run-block", BLK + ".log")
SCN = ["target/tests/fixtures-t11b/b-1d.scn", "target/tests/fixtures-t11b/b-2d.scn",
       "target/tests/fixtures-t11b/b-flood.scn", "target/tests/fixtures/s1.scn"]
ORIG = {"serial.log": os.path.join(HOME, "t11b-scratch", "runs", RUN, "serial.log"),
        "run.txt": os.path.join(HOME, "t11b-scratch", "runs", RUN, "run.txt"),
        "build-t11b.txt": os.path.join(HOME, "t11b-scratch", "step5", "records", "build-t11b.txt"),
        "qnx-target.txt": os.path.join(REPO, "build", "t11b", "qnx-target.txt"),
        "build-t11b-console.txt": os.path.join(REPO, "build", "t11b", "build-t11b-console.txt"),
        "run-block.log": os.path.join(REPO, "build", "run-block", BLK + ".log"),
        "guard.txt": os.path.join(REPO, "build", "run-block", BLK + "-guard.txt")}


class Planted(Exception):
    pass


def read(p):
    return open(p, "rb").read().decode("latin-1")


def write(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(t.encode("latin-1"))


def once(text, old, new):
    """text with old replaced by new; old must occur exactly once (a plant that hits nothing is the try's fault)."""
    if text.count(old) != 1:
        raise Planted("the plant's text occurs %d times: %r" % (text.count(old), old[:80]))
    return text.replace(old, new)


def in_section(text, begin, end, old, new, nth=0):
    """In the excerpt, replace the nth line of the section begin .. end whose body (after the number) starts with old
    by the body new (new may be None: the line is removed)."""
    lines = text.split("\n")
    body = lambda l: l.split("\t", 1)[1] if "\t" in l else l
    i = next((k for k, l in enumerate(lines) if body(l) == begin), None)
    j = next((k for k in range(i + 1, len(lines)) if body(lines[k]).startswith(end)), None) if i is not None else None
    if j is None:
        raise Planted("no section %s" % begin)
    hits = [k for k in range(i + 1, j) if body(lines[k]).startswith(old)]
    if len(hits) <= nth:
        raise Planted("no line %d starting %r in %s" % (nth, old, begin))
    k = hits[nth]
    if new is None:
        del lines[k]
    else:
        lines[k] = lines[k].split("\t", 1)[0] + "\t" + new
    return "\n".join(lines)


def line_of(text, begin, end, start, nth=0):
    lines = [l.split("\t", 1)[1] for l in text.split("\n") if "\t" in l]
    i = lines.index(begin)
    sec = lines[i:next(k for k in range(i, len(lines)) if lines[k].startswith(end)) + 1]
    return [l for l in sec if l.startswith(start)][nth]


def simd(lab):
    return "=== CRASHLAB BEGIN simd.%s" % lab, "=== CRASHLAB END simd.%s rc=" % lab


def dump_edit(text, name, old, new):
    """Re-encode a kept od dump (od -An -tx1 -v rows of 16) after replacing old by new (same length) in its bytes."""
    if len(old) != len(new):
        raise Planted("a dump plant must keep the size")
    lines = text.split("\n")
    body = lambda l: l.split("\t", 1)[1] if "\t" in l else l
    i = next(k for k, l in enumerate(lines) if body(l).startswith("=== CRASHLAB DUMP BEGIN %s " % name))
    j = next(k for k in range(i + 1, len(lines)) if body(lines[k]) == "=== CRASHLAB DUMP END %s" % name)
    data = bytes.fromhex("".join(body(l) for l in lines[i + 1:j]).replace(" ", ""))
    if data.count(old) != 1:
        raise Planted("the dump plant's text occurs %d times" % data.count(old))
    data = data.replace(old, new)
    rows = ["".join(" %02x" % b for b in data[o:o + 16]) for o in range(0, len(data), 16)]
    if len(rows) != j - i - 1:
        raise Planted("the dump's row count changed")
    for k, r in zip(range(i + 1, j), rows):
        lines[k] = lines[k].split("\t", 1)[0] + "\t" + r
    return "\n".join(lines)


def base_readout(root):
    for rel in (EXC, RUNTXT, TGT, LOG, *SCN):
        os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
        shutil.copyfile(os.path.join(REPO, rel), os.path.join(root, rel))


def ex(f):
    """A plant on the excerpt."""
    def plant(root):
        p = os.path.join(root, EXC)
        write(p, f(read(p)))
    return plant


def onfile(rel, old, new):
    def plant(root):
        p = os.path.join(root, rel)
        write(p, once(read(p), old, new))
    return plant


def remove(rel):
    def plant(root):
        os.remove(os.path.join(root, rel))
    return plant


def sec_sub(lab, start, old, new, nth=0):
    """A plant on the excerpt: in simd.<lab>'s nth line starting with start, old (once) replaced by new."""
    return ex(lambda t: in_section(t, *simd(lab), start, once(line_of(t, *simd(lab), start, nth), old, new), nth))


def swap_first_two_flood(t):
    a, b = line_of(t, *simd("flood"), "REJECT ", 0), line_of(t, *simd("flood"), "REJECT ", 1)
    return in_section(in_section(t, *simd("flood"), "REJECT ", b, 0), *simd("flood"), "REJECT ", a, 1)


# (name, plant, the A6 word expected or None (any but PASS), a text only the try's own rule prints)
READOUT = [
    ("base", None, "A6=PASS", "A6=PASS"),
    ("missing_excerpt", remove(EXC), "A6=INCONCLUSIVE", "missing input(s): excerpt"),
    ("missing_log", remove(LOG), "A6=INCONCLUSIVE", "missing input(s): log"),
    ("make_exit", onfile(TGT, "\nexit=0\n", "\nexit=2\n"), "A6=INCONCLUSIVE", "make target did not end exit=0"),
    ("make_elf", onfile(TGT, "elf_check_failures=0", "elf_check_failures=1"), "A6=INCONCLUSIVE",
     "make target did not end exit=0"),
    ("done_rc", ex(lambda t: once(t, "\t=== CRASHLAB DONE rc=0", "\t=== CRASHLAB DONE rc=1")), "A6=INCONCLUSIVE",
     "the block did not end as a whole run"),
    ("block_exit", onfile(LOG, "run-block: block exit=0", "run-block: block exit=1"), "A6=INCONCLUSIVE",
     "the block did not end as a whole run"),
    ("done_lines", onfile(RUNTXT, "done_lines=1", "done_lines=2"), "A6=INCONCLUSIVE",
     "the block did not end as a whole run"),
    ("qemu_rc", onfile(RUNTXT, "qemu_rc=0", "qemu_rc=124"), "A6=INCONCLUSIVE", "the block did not end as a whole run"),
    ("log_done", ex(lambda t: in_section(t, *simd("a-ref1"), "LOG 4 56 replied 11", "LOG 4 56 replied 12")),
     "A6=FAIL", "row a-ref1 RECOMPUTE=MISMATCH"),
    ("lost", ex(lambda t: in_section(t, *simd("c-4"), "SUMMARY ", line_of(t, *simd("c-4"), "SUMMARY ").replace(
        " lost=0 ", " lost=1 "))), "A6=INCONCLUSIVE", "row c-4 RECOMPUTE=INCOMPLETE"),
    ("row_end", ex(lambda t: in_section(t, "=== CRASHLAB BEGIN simd.c-4", "=== CRASHLAB DONE",
                                        "=== CRASHLAB END simd.c-4", "=== CRASHLAB END simd.c-4x rc=0")),
     "A6=INCONCLUSIVE", "row c-4 incomplete"),
    ("scenario", lambda root: write(os.path.join(root, SCN[2]), read(os.path.join(root, SCN[2])) + "# planted\n"),
     None, "row flood: SCENARIO is not the committed file"),
    ("reject_reason", ex(lambda t: in_section(t, *simd("a-lb"), "REJECT ", line_of(t, *simd("a-lb"), "REJECT ").replace(
        "reason=EXPIRED", "reason=STALE"))), "A6=INCONCLUSIVE", "row a-lb: REJECT lines out of form"),
    ("reject_pid", ex(lambda t: in_section(t, *simd("flood"), "REJECT ", re.sub(r"pid=\d+", "pid=1", line_of(
        t, *simd("flood"), "REJECT ", 9)), 9)), "A6=INCONCLUSIVE", "row flood: REJECT lines out of form"),
    ("reject_tick", ex(lambda t: in_section(t, *simd("flood"), "REJECT ", re.sub(r"^REJECT \d+", "REJECT 401", line_of(
        t, *simd("flood"), "REJECT ", 9)), 9)), "A6=INCONCLUSIVE", "row flood: REJECT lines out of form"),
    ("reject_seq", ex(lambda t: in_section(t, *simd("p-5"), "REJECT 4 ", line_of(t, *simd("p-5"), "REJECT 4 ").replace(
        "seq=0", "seq=3"))), "A6=INCONCLUSIVE", "row p-5: REJECT lines out of form"),
    ("kept", ex(lambda t: in_section(t, *simd("a-lb"), "REJECT ", None, 5)), "A6=INCONCLUSIVE",
     "row a-lb: kept is not min(reject_total, 4096)"),
    ("flood_total", sec_sub("flood", "SUMMARY ", "reject_total=4204", "reject_total=4205"), "A6=FAIL",
     "differs: reject_total 4205, the probe's refusals 4204"),
    ("flood_first", ex(swap_first_two_flood), "A6=FAIL", "differs: the first four records"),
    ("flood_rest", sec_sub("flood", "REJECT ", "bytes=11", "bytes=12", 99), "A6=FAIL", "differs: the other records"),
    ("probe_r06", ex(lambda t: dump_edit(t, "out/controller.flood.txt", b"rejected=4200", b"rejected=4199")), "A6=FAIL",
     "differs: r06 rejected=4199, r05 emsgsize=4200"),
    ("probe_r01", ex(lambda t: dump_edit(t, "out/controller.flood.txt", b"rc=EINVAL", b"rc=EAGAIN")), "A6=FAIL",
     "r01-r04 refused 3 of 4"),
    ("p5_seq", ex(lambda t: in_section(t, *simd("p-5"), "REJECT 3 ", line_of(t, *simd("p-5"), "REJECT 3 ").replace(
        "seq=5", "seq=4"))), "A6=PASS", "with no motor REJECT of the same tick, seq and reason: 1"),
]

# (name, file under the root, old, new, the check line expected)
READCHECK = [
    ("base", None, None, None, None),
    ("serial_byte", "serial.log", "=== CRASHLAB DONE rc=0", "=== CRASHLAB DONE rc=1", "check serial: FAIL"),
    ("run_head", "run.txt", "repo_head=9e61a3c", "repo_head=8e61a3c", "check run_txt: FAIL"),
    ("run_stop", "run.txt", "stop_how=guest", "stop_how=timeout", "check run_txt: FAIL"),
    ("record_ok", "build-t11b.txt", "\nbuild_t11b=OK", "\nbuild_t11b=FAIL", "check record: FAIL"),
    ("record_trial", "build-t11b.txt", "\ntrial=SAME\n", "\ntrial=DIFFERENT\n", "check record: FAIL"),
    ("bin_byte", "serial.log", None, None, "check bin_dumps: FAIL"),
    ("scn_byte", "serial.log", None, None, "check scn_dumps: FAIL"),
    ("probe_size", "serial.log", "=== CRASHLAB DUMP BEGIN out/controller.flood.txt 388",
     "=== CRASHLAB DUMP BEGIN out/controller.flood.txt 389", "check probe_dumps: FAIL"),
    ("owner_exit", "qnx-target.txt", "\nexit=0\n", "\nexit=1\n", "check owner: FAIL"),
    ("console_exit", "build-t11b-console.txt", "exit=0", "exit=2", "check owner: FAIL"),
    ("block_exit", "run-block.log", "run-block: block exit=0", "run-block: block exit=1", "check run_block: FAIL"),
    ("guard", "guard.txt", "execguard: PASS", "execguard: FAIL", "check run_block: FAIL"),
    ("missing", "guard.txt", "", "", "check inputs: FAIL guard is missing"),
]


def first_dump_byte(text, prefix):
    """Change the first od byte of the first dump section whose name starts with prefix (00 <-> 01)."""
    m = re.search(r"(?m)^=== CRASHLAB DUMP BEGIN %s\S* \d+\r?\n (..)" % re.escape(prefix), text)
    if not m:
        raise Planted("no dump %s" % prefix)
    b = m.group(1)
    return text[:m.start(1)] + ("%02x" % (int(b, 16) ^ 1)) + text[m.end(1):]


def run(args):
    r = subprocess.run([sys.executable, "-I", "-B"] + args, capture_output=True, timeout=900,
                       env={"PATH": "/usr/bin:/bin", "HOME": HOME})
    return r.returncode, r.stdout.decode("latin-1")


def main():
    if os.path.lexists(TRIES):
        shutil.rmtree(TRIES)
    os.makedirs(TRIES)
    results = []
    print("== readout.py --root <try>")
    for name, plant, word, own in READOUT:
        root = os.path.join(TRIES, "readout", name)
        base_readout(root)
        try:
            if plant:
                plant(root)
        except Planted as e:
            print("try readout %s: FAIL the plant: %s" % (name, e))
            results.append(False)
            continue
        rc, out = run([os.path.join(REPO, E, "readout.py"), "--root", root])
        last = out.rstrip("\n").split("\n")[-1]
        ok = rc == 0 and (word is None or last.startswith(word)) and own in out and \
            (name == "base" or name == "p5_seq" or not last.startswith("A6=PASS"))
        results.append(ok)
        print("try readout %s: %s (last line %s; its own rule's text %s)" % (
            name, "ok" if ok else "FAIL", last[:200], "printed" if own in out else "NOT printed: " + own))
    print("== readcheck.py --root <try>")
    for name, f, old, new, want in READCHECK:
        root = os.path.join(TRIES, "readcheck", name)
        os.makedirs(root)
        for k, src in ORIG.items():
            shutil.copyfile(src, os.path.join(root, k))
        try:
            if name == "missing":
                os.remove(os.path.join(root, f))
            elif name in ("bin_byte", "scn_byte"):
                p = os.path.join(root, f)
                write(p, first_dump_byte(read(p), "bin/simd" if name == "bin_byte" else "fixtures-t11b/b-1d.scn"))
            elif f:
                p = os.path.join(root, f)
                write(p, once(read(p), old, new))
        except Planted as e:
            print("try readcheck %s: FAIL the plant: %s" % (name, e))
            results.append(False)
            continue
        rc, out = run([os.path.join(REPO, E, "readcheck.py"), "--root", root])
        lines = out.rstrip("\n").split("\n")
        if want is None:
            ok = rc == 0 and lines[-1] == "readcheck=PASS" and all(l.endswith(": ok") for l in lines[:-1])
        else:
            ok = rc == 0 and lines[-1] == "readcheck=FAIL" and any(l.startswith(want) for l in lines)
        results.append(ok)
        print("try readcheck %s: %s (%s; %s)" % (name, "ok" if ok else "FAIL", lines[-1], "; ".join(
            l[:120] for l in lines[:-1] if "FAIL" in l) or "every check ok"))
    print("== copy_runs.py --check --dir <try>, copy_runs.leaks()")
    for name in ("base", "one_byte"):
        d = os.path.join(TRIES, "copy", name)
        shutil.copytree(os.path.join(REPO, E, "runs"), d)
        if name == "one_byte":
            p = os.path.join(d, "build", "build-t11b.txt")
            write(p, once(read(p), "\nbuild_t11b=OK", "\nbuild_t11b=OK "))
        rc, out = run([os.path.join(REPO, E, "copy_runs.py"), "--check", "--dir", d])
        last = out.rstrip("\n").split("\n")[-1]
        ok = (rc, last) == ((0, "copy_check=PASS (11 files)") if name == "base" else (1, "copy_check=FAIL (11 files)"))
        if name == "one_byte":
            ok = ok and "FAIL runs/build/build-t11b.txt" in out
        results.append(ok)
        print("try copy %s: %s (%s)" % (name, "ok" if ok else "FAIL", last))
    spec = importlib.util.spec_from_file_location("copy_runs_try", os.path.join(REPO, E, "copy_runs.py"))
    cr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cr)
    login = pwd.getpwuid(os.getuid()).pw_name
    td = os.path.join(TRIES, "tmpdir-plant")   # a planted TMPDIR value: the record maker passes no TMPDIR
    os.environ["TMPDIR"] = td
    plants = [("clean", b"no path here\n", []), ("home", ("x %s/y\n" % HOME).encode(), "home folder path"),
              ("root_home", b"x /" + b"home" + b"/y\n", "root folder home"),
              ("root_tmp", b"x /" + b"tmp" + b"/y\n", "root folder tmp"),
              ("login", ("by %s.\n" % login).encode(), "login name"),
              ("login_inside", ("x%sx\n" % login).encode(), [])]
    plants.append(("tmpdir", ("x %s y\n" % td).encode(), "TMPDIR's value"))
    for name, b, want in plants:
        got = cr.leaks(b)
        ok = got == [] if want == [] else want in got
        results.append(ok)
        print("try leaks %s: %s (found: %s)" % (name, "ok" if ok else "FAIL", ", ".join(got) or "nothing"))
    n, k = len(results), sum(1 for r in results if not r)
    print("TRIES=%s (%d of %d)" % ("PASS" if k == 0 else "FAIL", n - k if k == 0 else k, n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
