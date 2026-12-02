#!/usr/bin/env python3
"""throwaway, not product code (T-07b stop 1a; plan section 2.3; R332 Q-L2, Q-L3; R334).

Reads block A's learning boot (~/t07b-scratch/e3a/runs/e3l-<UTC>: serial.log and run.txt, written by
docs/evidence/T-07b/e3a-run.sh) and the build record (~/t07b-scratch/e3a/records/build-e3a.txt), and takes from the
serial log's secpol_generated_policy section (the learning image's /dev/secpolgenerate/policy, printed by
docs/evidence/T-07b/e3/e3_autorun.sh after the driver ends) the statements about HAM's type default__ham. It is S-02's
docs/evidence/S-02/q5/learned.py in form, with E3's type, run and record. Read only but the --out file; no QEMU, no
network, no AI; stdlib only; git by its absolute path, read commands only.

What it keeps, mechanically, each statement verbatim (its lines as the guest printed them, \\r removed):
- part A: every statement whose subject is default__ham (allow default__ham ..., allow_attach default__ham ...,
  allow_link default__ham ..., derive_type default__ham ...), but the three statements docs/evidence/T-07b/e3/
  e3-type-a.txt declares already (left out, named);
- part B: every other statement that names default__ham as a whole word (for example an ability of the type that
  starts HAM, or R332 Q-L2 (c)'s one rule letting default connect to default__ham's channel). Part B changes a type
  the lab policy already has, so it is written apart, marked, for the lead's ruling; nothing of it is taken without
  that ruling;
- part C: every other statement that names default__ctl as a whole word. R334: default__ctl's rules do not change,
  so part C is never taken; it is listed for the lead (a need of the restarted controller that the lab's policy does
  not meet in block B).
Everything else in the section (rules for other types, the record's comments) is left out and listed, one line each,
as data. The errors section is printed whole, as data. Also printed as data, unread by any rule: the driver's and the
launcher's own lines (CONF, HAM, PIDIN, FIND, HAMCALL, ARMED, LEFTOVER, ROWEND, HAMSTOP, HAMVIEW, GROUP, HAMLOG,
E3LAUNCH, E3LAUNCH_EXEC) and HAM's log (section e3_ham_log), from which the read stop fixes block B's log patterns
(R332 Q-L4). A section that is missing, repeated or not ended with rc=0, or a statement that does not parse
(unbalanced braces, no closing ;), refuses the run (learned=REFUSED). No statement at all in parts A, B and C gives
learned=EMPTY.
The --out file is a candidate only: after the lead's ruling at the read stop the builder commits the ruled statements
as block B's policy part, and block B's build appends that committed file.

Usage (repository root):
  python3 -I -B docs/evidence/T-07b/e3/learned.py --rev <commit> --run <e3l folder> [--build <record>] [--out <file>]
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
SELF_PATH = "docs/evidence/T-07b/e3/learned.py"
TYPE = "default__ham"
CTL = "default__ctl"
IMAGE = "e3l"
SECTIONS = ("policy", "errors")
# e3-type-a.txt's three statements, whitespace-normalised: a generated copy of one is left out, named
DECLARED = ("type default__ham;", "derive_type default ham default__ham;", "derive_type default__ham ctl default__ctl;")
WORD = re.compile(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % TYPE)
CTL_WORD = re.compile(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % CTL)
DATA = re.compile(r"^(CONF|HAM|PIDIN|FIND|HAMCALL|ARMED|LEFTOVER|ROWEND|HAMSTOP|HAMVIEW|GROUP|HAMLOG|E3LAUNCH|"
                  r"E3LAUNCH_EXEC) ")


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


def section_lines(lines, name):
    """The lines of every "=== CRASHLAB BEGIN <name>" .. "=== CRASHLAB END <name> rc=N" section (data only)."""
    out, on = [], False
    for l in lines:
        if l == "=== CRASHLAB BEGIN %s" % name:
            on = True
            continue
        if on and re.match(r"^=== CRASHLAB END %s rc=-?\d+$" % re.escape(name), l):
            on = False
            continue
        if on:
            out.append(l)
    return out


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


def normal(stmt_lines):
    return " ".join(" ".join(x.split("#", 1)[0] for x in stmt_lines).split()).replace(" ;", ";")


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev")
    ap.add_argument("--run")
    ap.add_argument("--build", default=os.path.join(os.path.expanduser("~"), "t07b-scratch", "e3a", "records",
                                                     "build-e3a.txt"))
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
            out("learned=REFUSED usage: --rev <commit> --run <e3l folder> [--build <record>] [--out <file>]")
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
        if rk.get("image") != IMAGE:
            problems.append("run.txt does not name image %s" % IMAGE)
        blines = btext.rstrip("\n").split("\n")
        if blines[-1:] != ["build_e3a=OK"] or blines.count("trial=SAME") != 1:
            problems.append("the build record does not end build_e3a=OK with one trial=SAME line")
        if blines.count("a2_sdp=PASS") != 1 or blines.count("%s_secpol=open" % IMAGE) != 1:
            problems.append("the build record has not one a2_sdp=PASS and one %s_secpol=open line" % IMAGE)
        out("learned: run=%s serial.log sha256=%s bytes=%d; build record sha256=%s" % (
            os.path.basename(os.path.normpath(a.run)), sha(serial), len(serial), sha(build)))
        if problems:
            out("learned=REFUSED " + "; ".join(problems))
            return 2
    lines = [l.rstrip("\r") for l in serial.decode("utf-8", "replace").split("\n")]
    env_gen = [l for l in lines if l.startswith("secpolgenerate: ") and l in ("secpolgenerate: present",
                                                                              "secpolgenerate: absent")]
    out("learned: env line(s) %s" % env_gen)
    secs, problems = sections(lines)
    if env_gen != ["secpolgenerate: present"]:
        problems.append("the env section has not one 'secpolgenerate: present' line (not the learning image?)")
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
    part_a, part_b, part_c, left = [], [], [], []
    for start, sl in stmts:
        kind, subj = subject(sl)
        code = [l.split("#", 1)[0] for l in sl]
        named = any(WORD.search(l) for l in code)
        named_ctl = any(CTL_WORD.search(l) for l in code)
        if normal(sl) in DECLARED:
            left.append((start, sl, "declared already by e3/e3-type-a.txt"))
        elif subj == TYPE:
            part_a.append((start, sl))
        elif named:
            part_b.append((start, sl, subj))
        elif named_ctl:
            part_c.append((start, sl, subj))
        else:
            left.append((start, sl, "subject %s" % subj))
    for start, sl in part_a:
        out("keep A (subject %s), policy line %d: %s" % (TYPE, start, " | ".join(x.strip() for x in sl)))
    for start, sl, subj in part_b:
        out("keep B (subject %s, names %s; for the lead), policy line %d: %s" % (subj, TYPE, start,
                                                                              " | ".join(x.strip() for x in sl)))
    for start, sl, subj in part_c:
        out("list C (subject %s, names %s; never taken, R334), policy line %d: %s" % (
            subj, CTL, start, " | ".join(x.strip() for x in sl)))
    for start, sl, why in left:
        out("left out (%s), policy line %d: %s" % (why, start, sl[0].strip()[:120]))
    for i, l in comments:
        out("comment, policy line %d: %s" % (i, l.strip()[:120]))
    body = secs["errors"][0]
    out("data: secpol_generated_errors, %d lines" % len(body))
    for l in body:
        flag = "   <- names %s" % TYPE if WORD.search(l) else "   <- names %s" % CTL if CTL_WORD.search(l) else ""
        out("  errors: %s%s" % (l[:200], flag))
    drv = [l for l in lines if DATA.match(l)]
    out("data: driver and launcher lines, %d" % len(drv))
    for l in drv:
        out("  line: %s" % l[:400])
    hl = section_lines(lines, "e3_ham_log")
    out("data: e3_ham_log, %d lines" % len(hl))
    for l in hl:
        out("  ham_log: %s" % l[:400])
    if a.out:
        txt = ["# Candidate only (learned.py): the statements about %s from block A's" % TYPE,
               "# secpol_generated_policy section, verbatim. Parts B and C are for the lead's ruling (R332 Q-L2, R334)."]
        txt += ["# %s" % h for h in head]
        txt += ["", "# ---- part A: subject %s" % TYPE]
        for _, sl in part_a:
            txt += sl
        txt += ["", "# ---- part B: other subjects naming %s (NOT taken without the lead's ruling)" % TYPE]
        for _, sl, _s in part_b:
            txt += ["# " + x for x in sl]
        txt += ["", "# ---- part C: statements naming %s (never taken: R334)" % CTL]
        for _, sl, _s in part_c:
            txt += ["# " + x for x in sl]
        with open(a.out, "w") as f:
            f.write("\n".join(txt) + "\n")
        out("learned: wrote %s sha256=%s" % (os.path.basename(a.out), sha(read(a.out))))
    v = "EMPTY" if not part_a and not part_b and not part_c else "OK"
    out("learned=%s kept_a=%d kept_b=%d listed_c=%d left_out=%d comments=%d" % (
        v, len(part_a), len(part_b), len(part_c), len(left), len(comments)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
