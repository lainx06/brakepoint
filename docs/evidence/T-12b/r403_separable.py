#!/usr/bin/env python3
"""r403_separable.py: throwaway evidence script, not product code (T-12b, NEXT 126 item 2; R403 item 1; R385 item 7;
R255 condition 1). The calibration list re-derived with separable()'s `r` test, and every row whose separability
changes listed (R403 item 1 expects qs-f2 and qs-f3 only; any other row is a stop):

    python3 -I -B docs/evidence/T-12b/r403_separable.py OUT_DIR

1. The list as HEAD's docs/evidence/T-12b/calibration_list.py writes it (the script's HEAD blob, copied to
   OUT_DIR/old/ and loaded there with the repository as its REPO) and as the working tree's script writes it (with the
   `r` test), each into OUT_DIR; both read HEAD's committed inputs only (the script's own rule). The old rows must be
   the committed list's rows (HEAD's calibration.txt without its comment lines): CAL_ROWS_SAME. Each line the new
   script writes differently is printed (CHANGED), and must differ only in its separable field and by the reason's
   added r clause; then both scripts' own count lines.
2. The list's target K4 rows marked `readout` (block C): their separability by the old and the new rule, computed as
   docs/evidence/T-12b/readout_c.py computes it (its section() and find_fixture(), HEAD's, unchanged), from block C's
   serial excerpt on disk, which must have the sha256 that the committed copy record names
   (docs/evidence/T-12b/readout/copy-c.txt): the excerpt itself is not committed (Q-14c-4).
3. `SEPARABLE_CHANGED list=<n> (<ids>) readout=<n> (<ids>)`, then `R403_ITEM1_EXPECTED qs-f2,qs-f3: <AS_RULED|STOP
   (<the other rows>)>`.
stdlib only; no network; writes only under OUT_DIR. Exit 0 when the result is as R403 item 1 expects, 1 when not (a
stop), 2 on misuse.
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
SCRIPT = E + "/calibration_list.py"
LIST = E + "/calibration.txt"
EXC = E + "/runs/t12bc-20261211T230743Z/serial-excerpt.txt"
COPY_RECORD = E + "/readout/copy-c.txt"
CLAUSE = re.compile(r"; r=[0-9]+ <= R_t \(R385 item 7, R403 item 1\)")


def say(line):
    print(line, flush=True)


def git(*args):
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO] + list(args), capture_output=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin"})
    if p.returncode != 0:
        raise SystemExit("r403_separable: git %s failed (%d)" % (" ".join(args), p.returncode))
    return p.stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_list(mod, out):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = mod.main([out])
    with open(out, "rb") as f:
        data = f.read()
    rows = [l for l in data.decode("utf-8").split("\n") if l and not l.startswith("#")]
    return rc, buf.getvalue().rstrip("\n").split("\n"), rows, data


def main(argv):
    if any(k.startswith("GIT_") for k in os.environ):
        print("r403_separable: GIT_* variables are set: refused (R43)")
        return 2
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    out = os.path.abspath(argv[0])
    os.makedirs(os.path.join(out, "old"), exist_ok=True)
    head = git("rev-parse", "HEAD").decode().strip()
    old_src = git("cat-file", "blob", "HEAD:" + SCRIPT)
    with open(os.path.join(REPO, SCRIPT), "rb") as f:
        new_src = f.read()
    with open(os.path.join(out, "old", "calibration_list.py"), "wb") as f:
        f.write(old_src)
    say("# T-12b R403 item 1: the calibration list re-derived with separable()'s r test; HEAD %s" % head)
    say("# script sha256 %s" % sha(open(os.path.abspath(__file__), "rb").read()))
    say("# old %s = HEAD's blob sha256 %s; new %s = the working tree's sha256 %s (%s HEAD's)" % (
        SCRIPT, sha(old_src), SCRIPT, sha(new_src), "same as" if new_src == old_src else "differs from"))

    old = load("r403_old_calibration_list", os.path.join(out, "old", "calibration_list.py"))
    old.REPO = REPO
    new = load("r403_new_calibration_list", os.path.join(REPO, SCRIPT))
    orc, orep, orows, odata = run_list(old, os.path.join(out, "list-old.txt"))
    nrc, nrep, nrows, ndata = run_list(new, os.path.join(out, "list-new.txt"))
    committed = git("cat-file", "blob", "HEAD:" + LIST)
    numbered = [(n, l) for n, l in enumerate(committed.decode("utf-8").split("\n"), 1) if l and not l.startswith("#")]
    crows, cline = [l for _, l in numbered], [n for n, _ in numbered]
    say("# committed %s sha256 %s: %d rows; list-old sha256 %s (%d rows, exit %d); list-new sha256 %s (%d rows, "
        "exit %d)" % (LIST, sha(committed), len(crows), sha(odata), len(orows), orc, sha(ndata), len(nrows), nrc))
    say("CAL_ROWS_SAME=%s (the old script's rows against the committed list's rows, line for line)" % (
        "YES" if orows == crows else "NO"))
    if orows != crows or len(nrows) != len(orows):
        say("R403_ITEM1_EXPECTED qs-f2,qs-f3: STOP (the old rows are not the committed ones, or the counts differ)")
        return 1

    changed, bad = [], []
    for n, (a, b) in enumerate(zip(orows, nrows), 1):
        if a == b:
            continue
        fa, fb = a.split(" ", 9), b.split(" ", 9)
        only = fa[:7] == fb[:7] and fa[8] == fb[8] and CLAUSE.sub("", fb[9]) == fa[9]
        (changed if only else bad).append((cline[n - 1], fa, fb))
    for n, fa, fb in changed:
        why = re.search(r"separable: (fault row: [^|]*?)(?: \(|$)", fb[9])
        say("CHANGED calibration.txt:%d: %s %s expected=%s controller=%s scenario=%s fault=%s separable %s -> %s "
            "| %s" % (
            n, fb[0], fb[1], fb[2], fb[3], fb[4], fb[5], fa[7], fb[7],
            re.search(r"fault row: R_t=[^;]*; r=[0-9]+ <= R_t", fb[9]).group(0) if why else fb[9][-160:]))
    for n, fa, fb in bad:
        say("CHANGED_OTHER calibration.txt:%d: %s %s: more than the separable field changed" % (n, fb[0], fb[1]))
    for line in orep:
        if line.startswith(("CAL separable", "CAL=")):
            say("OLD %s" % line)
    for line in nrep:
        if line.startswith(("CAL separable", "CAL=")):
            say("NEW %s" % line)

    # 2. block C's readout rows
    with open(os.path.join(REPO, EXC), "rb") as f:
        exc = f.read()
    rec = git("cat-file", "blob", "HEAD:" + COPY_RECORD).decode("utf-8")
    named = re.search(r"(?m)^runs/t12bc-20261211T230743Z/serial-excerpt\.txt sha256 ([0-9a-f]{64}) ", rec)
    say("# excerpt %s sha256 %s bytes %d (not committed, Q-14c-4); %s names %s: %s" % (
        EXC, sha(exc), len(exc), COPY_RECORD, named.group(1) if named else "nothing",
        "same" if named and named.group(1) == sha(exc) else "DIFFERENT"))
    if not named or named.group(1) != sha(exc):
        say("R403_ITEM1_EXPECTED qs-f2,qs-f3: STOP (the excerpt is not the one the copy record names)")
        return 1
    rc_path = os.path.join(out, "old", "readout_c.py")
    with open(rc_path, "wb") as f:
        f.write(git("cat-file", "blob", "HEAD:%s/readout_c.py" % E))
    s13_path = os.path.join(out, "old", "step13_cal.py")
    with open(s13_path, "wb") as f:
        f.write(git("cat-file", "blob", "HEAD:%s/step13_cal.py" % E))
    rc = load("r403_readout_c", rc_path)
    rc.REPO = REPO
    s13 = load("r403_step13_cal", s13_path)
    lines = s13.excerpt_text(exc).split("\n")
    old.TH, new.TH = old.thresholds(), new.thresholds()
    rchanged = []
    for row in crows:
        f = row.split(" ", 9)
        if f[6] != "target" or f[1] != "K4" or f[7] != "readout":
            continue
        rid = f[0]
        runner, simd = rc.section(lines, "runner." + rid) or [], rc.section(lines, "simd." + rid) or []
        trace = [l.split() for l in simd if l.startswith("TRACE ")]
        runl = s13.kv("\n".join(l.replace(" ", "\n") for l in runner if l.startswith("RUN ")))
        fx = rc.find_fixture(runl.get("scenario", ""), runl.get("scenario_sha256", ""))
        if fx is None or not trace or any(len(t) != 13 for t in trace):
            say("READOUT %s K4 separable - (not a 1D row the list's rule reads)" % rid)
            continue
        a = old.Row(simd, runner, old.fixture(fx.split("\n"))).separable()
        b = new.Row(simd, runner, new.fixture(fx.split("\n"))).separable()
        if a != b:
            rchanged.append(rid)
        say("READOUT %s K4 separable %s -> %s%s | %s" % (rid, a[0], b[0], "" if a == b else " CHANGED", b[1]))

    lc = [fb[0] for _, _, fb in changed]
    say("SEPARABLE_CHANGED list=%d (%s) readout=%d (%s)" % (len(lc), ",".join(lc) or "none", len(rchanged),
                                                            ",".join(rchanged) or "none"))
    others = [x for x in lc + rchanged if x not in ("qs-f2", "qs-f3")] + ["%s(other fields)" % fb[0]
                                                                         for _, _, fb in bad]
    missing = [x for x in ("qs-f2", "qs-f3") if x not in lc + rchanged]
    ok = not others and not missing
    say("R403_ITEM1_EXPECTED qs-f2,qs-f3: %s" % ("AS_RULED" if ok else "STOP (%s)" % "; ".join(
        (["other rows change: " + ",".join(others)] if others else []) +
        (["not changed: " + ",".join(missing)] if missing else []))))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
