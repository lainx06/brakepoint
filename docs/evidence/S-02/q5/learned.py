#!/usr/bin/env python3
"""throwaway, not product code (S-02 E8, R186; R314 Q-Q4a-6: E8's policy-generation stop, Q5).

Reads the learning boot's run folder (~/s02-scratch/q5a/runs/e8l-<UTC>: serial.log and run.txt, written by
docs/evidence/S-02/q5/e8-run-q5.sh) and the q5a build record, and takes from the serial log's
secpol_generated_policy section (the learning image's /dev/secpolgenerate/policy, printed by
docs/evidence/S-02/scratch/e8q5_autorun.sh after the monitor's end) the statements about the monitor's type e8mon_t.
Read only but the --out file; no QEMU, no network, no AI; stdlib only; git by its absolute path, read commands only.

What it keeps, mechanically, each statement verbatim (its lines as the guest printed them, \\r removed):
- part A: every statement whose subject is e8mon_t (allow e8mon_t ..., allow_attach e8mon_t ..., allow_link e8mon_t
  ..., derive_type e8mon_t ...), but `type e8mon_t;` (docs/evidence/S-02/q5/e8mon-type.txt declares it already);
- part B: every other statement that names e8mon_t as a whole word (for example a settypeid:e8mon_t ability of the
  type that started the monitor). Part B changes a type the lab policy already has, so it is written apart, marked,
  for the lead to rule on (R314 asks for one type added); nothing of part B is taken without that ruling.
Everything else in the section (rules for other types, the record's comments, mount-point lines) is left out and
listed, one line each, as data. The errors and unused sections are printed whole, as data. A section that is missing,
repeated or not ended with rc=0, or a statement that does not parse (unbalanced braces, no closing ;), refuses the
run (learned=REFUSED). No statement at all about e8mon_t gives learned=EMPTY: nothing was learned for the monitor.
The --out file is a candidate only: the builder commits docs/evidence/S-02/q5/e8mon-learned.txt from it after the
lead's ruling at the read stop, and build-q5b.sh appends that committed file to the policy copy.

Usage (repository root):
  python3 -I -B docs/evidence/S-02/q5/learned.py --rev <commit> --run <e8l folder> [--build <record>] [--out <file>]
  --trial --serial <file>: for the builder's tries on synthetic logs only (no run.txt or record read, no rev check;
  every line says TRIAL; never a record).
"""

import argparse
import hashlib
import os
import re
import subprocess
import sys

GIT = "/usr/bin/git"
SELF_PATH = "docs/evidence/S-02/q5/learned.py"
TYPE = "e8mon_t"
SECTIONS = ("policy", "errors", "unused")
WORD = re.compile(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % TYPE)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def git(*args):
    p = subprocess.run([GIT] + list(args), stdin=subprocess.DEVNULL, capture_output=True,
                       env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, timeout=60)
    return p.returncode, p.stdout


def sections(lines):
    """{name: (lines, ended_rc)} of the secpol_generated_* sections; a list of problems."""
    out, problems, cur = {}, [], None
    for l in lines:
        m = re.match(r"^=== CRASHLAB BEGIN secpol_generated_(\w+)$", l)
        if m:
            if cur is not None:
                problems.append("section %s begins inside %s" % (m.group(1), cur))
            if m.group(1) in out:
                problems.append("section %s begins twice" % m.group(1))
            cur = m.group(1)
            out[cur] = ([], None)
            continue
        m = re.match(r"^=== CRASHLAB END secpol_generated_(\w+) rc=(-?\d+)$", l)
        if m:
            if m.group(1) != cur:
                problems.append("section %s ends but %s is open" % (m.group(1), cur))
            else:
                out[cur] = (out[cur][0], int(m.group(2)))
            cur = None
            continue
        if l.startswith("=== CRASHLAB ") and cur is not None:
            problems.append("a marker line inside section %s: %s" % (cur, l[:80]))
            cur = None
            continue
        if cur is not None:
            out[cur][0].append(l)
    if cur is not None:
        problems.append("section %s is not ended" % cur)
    for n in SECTIONS:
        if n not in out:
            problems.append("no section secpol_generated_%s" % n)
        elif out[n][1] != 0:
            problems.append("section secpol_generated_%s ended rc=%s" % (n, out[n][1]))
    return out, problems


def statements(lines):
    """[(first line number, [lines])] of the policy text's statements; comment and blank lines in a second list."""
    stmts, comments, cur, depth, start = [], [], [], 0, None
    for i, l in enumerate(lines, 1):
        s = l.strip()
        if not cur and (not s or s.startswith("#")):
            if s:
                comments.append((i, l))
            continue
        if start is None:
            start = i
        cur.append(l)
        code = s.split("#", 1)[0]
        depth += code.count("{") - code.count("}")
        if depth < 0:
            raise ValueError("line %d: unbalanced }" % i)
        if depth == 0 and code.rstrip().endswith(";"):
            stmts.append((start, cur))
            cur, start = [], None
    if cur or depth:
        raise ValueError("a statement from line %s has no closing ; (or an open {)" % start)
    return stmts, comments


def subject(stmt_lines):
    toks = " ".join(stmt_lines).replace("{", " { ").split()
    if len(toks) >= 2 and toks[0] in ("allow", "allow_attach", "allow_link", "derive_type", "type"):
        return toks[0], toks[1].rstrip(";")
    return (toks[0] if toks else ""), None


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev")
    ap.add_argument("--run")
    ap.add_argument("--build", default=os.path.join(os.path.expanduser("~"), "s02-scratch", "q5a", "records",
                                                     "build-q5a.txt"))
    ap.add_argument("--out")
    ap.add_argument("--trial", action="store_true")
    ap.add_argument("--serial")
    a = ap.parse_args(argv)
    mark = " (TRIAL: not a record)" if a.trial else ""

    def out(s):
        print(s + mark)

    me = read(os.path.realpath(__file__))
    if a.trial:
        if not a.serial or a.run or a.rev:
            out("learned=REFUSED a trial takes --serial only")
            return 2
        serial = read(a.serial)
        if not serial:
            out("learned=REFUSED the serial file is missing or empty")
            return 2
        out("learned: script sha256=%s; serial %s sha256=%s bytes=%d" % (sha(me), os.path.basename(a.serial),
                                                                         sha(serial), len(serial)))
    else:
        if not a.rev or not a.run or a.serial:
            out("learned=REFUSED usage: --rev <commit> --run <e8l folder> [--build <record>] [--out <file>]")
            return 2
        rc, o = git("rev-parse", "--verify", a.rev + "^{commit}")
        rev = o.decode().strip() if rc == 0 else None
        at_rev = None
        if rev is not None:
            rc, at_rev = git("cat-file", "blob", "%s:%s" % (rev, SELF_PATH))
            at_rev = at_rev if rc == 0 else None
        state = "absent" if at_rev is None else "same" if at_rev == me else "differs"
        out("learned: rev=%s script_sha256=%s script_at_rev=%s" % (rev, sha(me), state))
        if state != "same":
            out("learned=REFUSED this file is not the blob of %s at --rev" % SELF_PATH)
            return 2
        serial = read(os.path.join(a.run, "serial.log"))
        runtxt = read(os.path.join(a.run, "run.txt"))
        build = read(a.build)
        if not serial or not runtxt or not build:
            out("learned=REFUSED serial.log, run.txt or the build record is missing or empty")
            return 2
        rk = dict(l.split("=", 1) for l in runtxt.decode("utf-8", "replace").split("\n") if re.match(r"^\w+=", l))
        btext = build.decode("utf-8", "replace")
        problems = []
        if rk.get("serial_sha256") != sha(serial) or rk.get("serial_bytes") != str(len(serial)):
            problems.append("serial.log is not the file run.txt records")
        if rk.get("build_record_sha256") != sha(build):
            problems.append("the build record is not the one run.txt names")
        if rk.get("image") != "e8l":
            problems.append("run.txt does not name image e8l")
        blines = btext.rstrip("\n").split("\n")
        if blines[-1:] != ["build_q5a=OK"] or blines.count("trial=SAME") != 1:
            problems.append("the build record does not end build_q5a=OK with one trial=SAME line")
        out("learned: run=%s serial.log sha256=%s bytes=%d; build record sha256=%s" % (
            os.path.basename(os.path.normpath(a.run)), sha(serial), len(serial), sha(build)))
        if problems:
            out("learned=REFUSED " + "; ".join(problems))
            return 2
    lines = [l.rstrip("\r") for l in serial.decode("utf-8", "replace").split("\n")]
    env_gen = [l for l in lines if l.startswith("e8 secpolgenerate: ")]
    out("learned: env line(s) %s" % env_gen)
    secs, problems = sections(lines)
    if env_gen != ["e8 secpolgenerate: present"]:
        problems.append("the env section has not one 'e8 secpolgenerate: present' line (not the learning image?)")
    if problems:
        out("learned=REFUSED " + "; ".join(problems))
        return 2
    pol = secs["policy"][0]
    head = [l for l in pol if l.startswith("# This represents policy updates for policy id ")]
    out("learned: policy section %d lines; header %s" % (len(pol), head))
    try:
        stmts, comments = statements(pol)
    except ValueError as e:
        out("learned=REFUSED the policy section does not parse: %s" % e)
        return 2
    part_a, part_b, left = [], [], []
    for start, sl in stmts:
        kind, subj = subject(sl)
        named = any(WORD.search(l.split("#", 1)[0]) for l in sl)
        if kind == "type" and subj == TYPE:
            left.append((start, sl, "declared already by q5/e8mon-type.txt"))
        elif subj == TYPE:
            part_a.append((start, sl))
        elif named:
            part_b.append((start, sl, subj))
        else:
            left.append((start, sl, "subject %s" % subj))
    for start, sl in part_a:
        out("keep A (subject %s), policy line %d: %s" % (TYPE, start, " | ".join(x.strip() for x in sl)))
    for start, sl, subj in part_b:
        out("keep B (subject %s, names %s; for the lead), policy line %d: %s" % (subj, TYPE, start,
                                                                              " | ".join(x.strip() for x in sl)))
    for start, sl, why in left:
        out("left out (%s), policy line %d: %s" % (why, start, sl[0].strip()[:120]))
    for i, l in comments:
        out("comment, policy line %d: %s" % (i, l.strip()[:120]))
    for n in ("errors", "unused"):
        body = secs[n][0]
        out("data: secpol_generated_%s, %d lines" % (n, len(body)))
        for l in body:
            out("  %s: %s%s" % (n, l[:200], "   <- names %s" % TYPE if WORD.search(l) or "e8_monitor" in l else ""))
    if a.out:
        txt = ["# Candidate only (learned.py): the statements about %s from the learning run's" % TYPE,
               "# secpol_generated_policy section, verbatim. Part B is for the lead's ruling (R314: one type added)."]
        txt += ["# %s" % h for h in head]
        txt += ["", "# ---- part A: subject %s" % TYPE]
        for _, sl in part_a:
            txt += sl
        txt += ["", "# ---- part B: other subjects naming %s (NOT taken without the lead's ruling)" % TYPE]
        for _, sl, _s in part_b:
            txt += ["# " + x for x in sl]
        with open(a.out, "w") as f:
            f.write("\n".join(txt) + "\n")
        out("learned: wrote %s sha256=%s" % (os.path.basename(a.out), sha(read(a.out))))
    v = "EMPTY" if not part_a and not part_b else "OK"
    out("learned=%s kept_a=%d kept_b=%d left_out=%d comments=%d" % (v, len(part_a), len(part_b), len(left),
                                                                    len(comments)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
