#!/usr/bin/env python3
"""throwaway, not product code (SP-02 acceptance A2's seed tries; plan.md section 6: "seed tries on planted copies: a
paragraph removed, a rule name removed, a record path that does not exist; each must give FAIL").

Plants copies of docs/spec-v1.md (git's blob at --rev, default HEAD) under build/sp02/a2-seed/, one change per case,
and runs docs/evidence/SP-02/a2_check.py --rev <rev> --spec <copy> on each. Each case needs its exit status and its
last line exactly (the failing rows named in order). Cases: s0 the copy unchanged (PASS); s1 E4's paragraph removed;
s2 the rule name "D10.1 (a)" removed from E3's paragraph (each place it is written); s3 one record path of E3's
paragraph made one that does not exist; s4 E6's "Change:" made "Change -"; s5 E2's paragraph given twice; s6 a "("
put before E8's opening line, so the section still holds E8's text but no line opens its paragraph.
These are tries of the check, never a record of the spec. Writes only under build/sp02/a2-seed/ (a fixed path; it
refuses to run if that folder exists). Stdlib only; no QEMU, no network, no AI.
Usage (repository root): python3 -I -B docs/evidence/SP-02/a2_seed.py [--rev REV]
"""

import argparse
import hashlib
import os
import subprocess
import sys

OUT = "build/sp02/a2-seed"
CHECK = "docs/evidence/SP-02/a2_check.py"
GIT = "/usr/bin/git"
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "HOME": "/nonexistent"}
MARK = " (TRY: --spec, not a record)"


def para(lines, exp):
    """The line range [s, e) of the paragraph opening `**<exp> (` up to the next `**E`/`**UNVERIFIED` line."""
    s = [i for i, l in enumerate(lines) if l.startswith("**%s (" % exp)]
    assert len(s) == 1, exp
    e = next(i for i in range(s[0] + 1, len(lines)) if lines[i].startswith("**E") or lines[i].startswith("**UNVERI"))
    return s[0], e


def once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def cases(spec):
    lines = spec.split("\n")
    out = [("s0", spec, 0, "a2=PASS (6 rows: E2 E3 E4 E5 E6 E8)")]
    s, e = para(lines, "E4")
    out.append(("s1", "\n".join(lines[:s] + lines[e:]), 1, "a2=FAIL (E4: 0 paragraphs)"))
    s, e = para(lines, "E3")
    body = "\n".join(lines[s:e])
    assert "D10.1 (a)" in body
    gone = body.replace("D10.1 (a)", "the rule")
    out.append(("s2", "\n".join(lines[:s]) + "\n" + gone + "\n" + "\n".join(lines[e:]), 1, "a2=FAIL (E3)"))
    out.append(("s3", "\n".join(lines[:s]) + "\n" + once(body, "`docs/evidence/S-02/e3/ham-close.txt`",
                                                         "`docs/evidence/S-02/e3/ham-gone.txt`") + "\n" +
                "\n".join(lines[e:]), 1, "a2=FAIL (E3)"))
    s, e = para(lines, "E6")
    body = "\n".join(lines[s:e])
    out.append(("s4", "\n".join(lines[:s]) + "\n" + once(body, "Change:", "Change -") + "\n" + "\n".join(lines[e:]), 1,
                "a2=FAIL (E6)"))
    s, e = para(lines, "E2")
    out.append(("s5", "\n".join(lines[:e] + lines[s:e] + lines[e:]), 1, "a2=FAIL (E2: 2 paragraphs)"))
    s, e = para(lines, "E8")
    moved = lines[:s] + ["(" + lines[s]] + lines[s + 1:]
    out.append(("s6", "\n".join(moved), 1, "a2=FAIL (E8: 0 paragraphs)"))
    return out


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", default="HEAD")
    a = ap.parse_args(argv)
    me = open(__file__, "rb").read()
    print("a2_seed: script sha256=%s; %s sha256=%s; rev %s" % (
        hashlib.sha256(me).hexdigest(), CHECK, hashlib.sha256(open(CHECK, "rb").read()).hexdigest(), a.rev))
    if os.path.lexists(OUT):
        print("a2_seed: STOPPED: %s exists" % OUT)
        return 2
    p = subprocess.run([GIT, "--no-replace-objects", "cat-file", "blob", "%s:docs/spec-v1.md" % a.rev],
                       stdin=subprocess.DEVNULL, capture_output=True, env=ENV, timeout=60)
    if p.returncode != 0 or not p.stdout:
        print("a2_seed: STOPPED: no docs/spec-v1.md at %s" % a.rev)
        return 2
    spec = p.stdout.decode("utf-8")
    os.makedirs(OUT)
    bad = 0
    for name, text, want_rc, want_last in cases(spec):
        path = os.path.join(OUT, "%s.md" % name)
        with open(path, "x", encoding="utf-8") as f:
            f.write(text)
        r = subprocess.run([sys.executable, "-I", "-B", CHECK, "--rev", a.rev, "--spec", path],
                           stdin=subprocess.DEVNULL, capture_output=True, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                           timeout=300)
        lines = r.stdout.decode("utf-8", "replace").rstrip("\n").split("\n")
        last = lines[-1] if lines else ""
        ok = r.returncode == want_rc and last == want_last + MARK
        bad += 0 if ok else 1
        print("a2_seed.%s=%s exit %d (want %d); last line %r (want %r); copy sha256=%s" % (
            name, "PASS" if ok else "FAIL", r.returncode, want_rc, last, want_last + MARK,
            hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]))
        for l in lines:
            if l.startswith("a2.check") and ("FAIL" in l.rsplit(":", 1)[-1] or name == "s0"):
                print("  " + l)
    print("a2_seed=%s (%d cases)" % ("PASS" if bad == 0 else "FAIL", 7))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
