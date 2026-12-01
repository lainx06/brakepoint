#!/usr/bin/env python3
"""throwaway, not product code (SP-02 stop 1, NEXT 59; plan.md section 3: the seed try of perm_search.py).

TRIES, never a record: plants copies of the owner's decode (build/ktrace/lab-20261119T173829Z/: decode.txt, C6.txt,
C7.txt) under the fixed scratch folder build/sp02/perm-try/<case>/, one change per case (with decode.txt's
text_bytes and text_sha256 rewritten to the planted text's where the case is not about them), runs
`python3 -I -B docs/evidence/SP-02/perm/perm_search.py --root build/sp02/perm-try/<case>` and compares its last line
with the case's expected one (exact, or the STOPPED check's name). Each case's folder is removed after its case.
Case d (a clean copy) also needs the same count and argument lines as the real search (run here without --root).
Prints one line per case with expected, got and ok or WRONG; the last line is perm_try=PASS <n> cases only if all
are ok, else perm_try=FAIL. Read only on the repository (writes only under build/sp02/perm-try/); no QEMU, no
network, no AI; stdlib only; children run with an environment built for them, stdin from /dev/null.
Usage (any folder): python3 -I -B docs/evidence/SP-02/perm/perm_try.py
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.realpath(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE)))))
SELF = "docs/evidence/SP-02/perm/perm_try.py"
SEARCH = "docs/evidence/SP-02/perm/perm_search.py"
RUN = "lab-20261119T173829Z"
SRC = os.path.join(REPO, "build", "ktrace", RUN)
TRY_REL = "build/sp02/perm-try"
TRY = os.path.join(REPO, "build", "sp02", "perm-try")
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def search(root_rel=None):
    argv = ["/usr/bin/python3", "-I", "-B", os.path.join(REPO, SEARCH)]
    if root_rel is not None:
        argv += ["--root", root_rel]
    p = subprocess.run(argv, cwd=REPO, stdin=subprocess.DEVNULL, capture_output=True, env=ENV, timeout=300)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


def has(o, a):
    """An expected item `C<n> <text>` is a whole output line, or (one word) a whole word of a line of that row;
    any other item is looked for as text."""
    m = re.match(r"(C6|C7) (.*)$", a)
    if not m:
        return a in o
    r, rest = m.groups()
    return any(l == a or (l.startswith(r + " ") and " " not in rest and rest in l.split()[1:])
               for l in o.split("\n"))


def redecode(dec, r, tb):
    pat = re.compile(r"^(text=build/ktrace/%s/%s\.txt .*)$" % (RUN, r), re.M)
    m = pat.search(dec)
    assert m, "try fault: no text= line for " + r
    line = re.sub(r"text_bytes=[0-9]+", "text_bytes=%d" % len(tb), m.group(1))
    line = re.sub(r"text_sha256=[0-9a-f]{64}", "text_sha256=" + sha(tb), line)
    return dec[:m.start()] + line + dec[m.end():]


def sub_once(text, old, new, what):
    assert text.count(old) == 1, "try fault: %s found %d times" % (what, text.count(old))
    return text.replace(old, new)


def insert_after_first_event(tb, line):
    i = tb.index(b"\nt:")
    j = tb.index(b"\n", i + 1)
    return tb[:j + 1] + line + b"\n" + tb[j + 1:]


def args_bytes(r):
    return b"TRACE_TRACELOGGER_ARGS:: tracelogger -d1 -E -w -c -k 64 -b 256 -F 2 -A crashlab_row=%s -f " \
           b"/dev/shmem/crashlab.%s.kev\n" % (r.encode(), r.encode())


def main():
    out = []
    p = out.append
    with open(os.path.join(HERE, os.path.basename(SELF)), "rb") as fh:
        me = sha(fh.read())
    with open(os.path.join(REPO, SEARCH), "rb") as fh:
        se = sha(fh.read())
    p("# perm_try (SP-02 stop 1, plan.md section 3): TRIES of perm_search.py on planted texts, not a record")
    p("command=python3 -I -B %s > docs/evidence/SP-02/perm/perm-try.txt" % SELF)
    p("script=%s sha256=%s" % (SELF, me))
    p("search=%s sha256=%s" % (SEARCH, se))
    p("planted under %s/<case>/, copies of build/ktrace/%s/ with one change each; each folder removed after its case"
      % (TRY_REL, RUN))
    p("note: the planted Security-class line's form (class SEC, label PERM_TEST) is made up for the try; the class "
      "name traceprinter prints for the Security class is UNVERIFIED (no traced row with -a exists)")
    p("not reachable with --root (git reads stay on the repository), so not tried here: HEAD has no .kev blob, the "
      "manifest's git_commit line, lab_ktrace.h's KT_ARGS line, git rev-parse HEAD")

    with open(os.path.join(SRC, "decode.txt"), "rb") as fh:
        dec0 = fh.read().decode("utf-8")
    t0 = {}
    for r in ("C6", "C7"):
        with open(os.path.join(SRC, r + ".txt"), "rb") as fh:
            t0[r] = fh.read()
        assert t0[r].count(args_bytes(r)) == 1, "try fault: the real args line form changed in " + r

    rrc, real, rerr = search()
    real_last = real.rstrip("\n").split("\n")[-1]
    p("real search (no --root): rc=%d last line: %s" % (rrc, real_last))

    def counts(text):
        return [l for l in text.split("\n") if re.match(r"(C6|C7) |kt_args|perm_test_", l)]

    cases = []

    def case(cid, what, want, also=(), change=None, missing=(), root=None, want_rc=0):
        cases.append((cid, what, want, also, change, missing, root, want_rc))

    def c_a(dec, t):
        t["C7"] = insert_after_first_event(
            t["C7"], b"t:0x6a918f8e80 CPU:00 SEC             :PERM_TEST          pid:1 tid:1 (planted)")
        return redecode(dec, "C7", t["C7"]), t
    case("a", "C7: one Security-class PERM_TEST event line planted", "perm_test=FOUND 1",
         ("C7 perm_test_label_lines=1", "C7 class SEC=1", "C6 perm_test_anywhere_lines=0"), c_a)

    def c_a2(dec, t):
        t["C6"] = insert_after_first_event(t["C6"], b"                      PERM_TEST")
        return redecode(dec, "C6", t["C6"]), t
    case("a2", "C6: PERM_TEST in a continuation line, not an event line", "perm_test=FOUND 1",
         ("C6 perm_test_label_lines=0", "C6 perm_test_anywhere_lines=1"), c_a2)

    def c_a3(dec, t):
        t["C7"] = insert_after_first_event(t["C7"], b"t:PERM_TEST")
        return redecode(dec, "C7", t["C7"]), t
    case("a3", "C7: a t: line the event form cannot read, holding PERM_TEST", "perm_test=FOUND 1",
         ("C7 event_lines_not_read=1", "C7 not_read: t:PERM_TEST", "C7 perm_test_label_lines=0"), c_a3)

    def c_b(dec, t):
        t["C6"] = t["C6"] + b"\n"
        return dec, t
    case("b", "C6: one byte added, decode.txt unchanged (size is not text_bytes)", "STOPPED C6.text_bytes", (), c_b)

    def c_b2(dec, t):
        t["C6"] = b"X" + t["C6"][1:]
        return dec, t
    case("b2", "C6: first byte changed, same size (SHA-256 is not text_sha256)", "STOPPED C6.text_sha256", (), c_b2)

    def c_c(dec, t):
        for r in ("C6", "C7"):
            t[r] = sub_once(t[r], b"-F 2 -A crashlab_row=", b"-F 2 -a -A crashlab_row=", "args " + r)
            dec = redecode(dec, r, t[r])
        return dec, t
    case("c", "C6 and C7: `-a` added to the args line", "perm_test=NONE_FOUND security_class_enabled_by_args=yes",
         ("C6 args_has_a=yes", "C7 args_has_a=yes", "C6 args_dash_words_with_a=-a"), c_c)

    def c_c2(dec, t):
        t["C7"] = sub_once(t["C7"], b"-F 2 -A crashlab_row=", b"-F 2 -a -A crashlab_row=", "args C7")
        return redecode(dec, "C7", t["C7"]), t
    case("c2", "C7 only: `-a` added to the args line", "perm_test=NONE_FOUND security_class_enabled_by_args=yes",
         ("C6 args_has_a=no", "C7 args_has_a=yes"), c_c2)

    def c_c3(dec, t):
        t["C6"] = sub_once(t["C6"], b" -w -c ", b" -wa -c ", "args C6")
        return redecode(dec, "C6", t["C6"]), t
    case("c3", "C6: `-w` written as `-wa` (a combined word: the word rule says no, the data line shows it)",
         "perm_test=NONE_FOUND security_class_enabled_by_args=no",
         ("C6 args_has_a=no", "C6 args_dash_words_with_a=-wa", "C6 args_start_with_kt_args=no"), c_c3)

    case("d", "a clean copy of the real inputs", "perm_test=NONE_FOUND security_class_enabled_by_args=no",
         ("C6 perm_test_anywhere_lines=0", "C7 perm_test_anywhere_lines=0"), lambda dec, t: (dec, t))

    def c_e(dec, t):
        h = re.search(r"kev_sha256=(d0e9[0-9a-f]{60})", dec).group(1)
        return sub_once(dec, h, h[:-1] + ("0" if h[-1] != "0" else "1"), "C7 kev_sha256"), t
    case("e", "decode.txt: C7's kev_sha256 one digit changed", "STOPPED C7.kev_sha256", (), c_e)

    def c_e2(dec, t):
        return sub_once(dec, "kev_bytes=6096519", "kev_bytes=6096518", "C6 kev_bytes"), t
    case("e2", "decode.txt: C6's kev_bytes one less", "STOPPED C6.kev_bytes", (), c_e2)

    def c_f(dec, t):
        return sub_once(dec, "ktrace/C7.kev kev_bytes", "ktrace/C6.kev kev_bytes", "C7 kev path"), t
    case("f", "decode.txt: C7's kev= names C6.kev", "STOPPED decode.C7.kev_path", (), c_f)

    case("g", "C7.txt missing", "STOPPED C7.text", (), lambda dec, t: (dec, t), ("C7.txt",))

    def c_h(dec, t):
        t["C6"] = b""
        return redecode(dec, "C6", t["C6"]), t
    case("h", "C6.txt empty, decode.txt saying 0 bytes and the empty file's SHA-256", "STOPPED C6.text_nonempty",
         (), c_h)

    def c_i(dec, t):
        t["C6"] = sub_once(t["C6"], args_bytes("C6"), b"", "args line C6")
        return redecode(dec, "C6", t["C6"]), t
    case("i", "C6: args line removed", "STOPPED C6.args_line", (), c_i)

    def c_i2(dec, t):
        t["C7"] = sub_once(t["C7"], args_bytes("C7"), args_bytes("C7") * 2, "args line C7")
        return redecode(dec, "C7", t["C7"]), t
    case("i2", "C7: args line twice", "STOPPED C7.args_line", (), c_i2)

    def c_j(dec, t):
        t["C6"] = sub_once(t["C6"], b"crashlab_row=C6 -f", b"crashlab_row=C7 -f", "row word C6")
        return redecode(dec, "C6", t["C6"]), t
    case("j", "C6: args line names crashlab_row=C7", "STOPPED C6.args_row", (), c_j)

    def c_k(dec, t):
        h = re.search(r"(C6\.txt text_bytes=.* second_pass=)identical", dec)
        return dec[:h.end(1)] + "differs" + dec[h.end():], t
    case("k", "decode.txt: C6's second_pass=differs", "STOPPED decode.C6.second_pass", (), c_k)

    def c_k2(dec, t):
        return sub_once(dec, "row=C7 usable=yes", "row=C7 usable=no", "C7 usable"), t
    case("k2", "decode.txt: C7 usable=no", "STOPPED decode.C7.usable", (), c_k2)

    def c_k3(dec, t):
        return sub_once(dec, "row=C7 usable=yes", "row=C6 usable=yes", "C7 row"), t
    case("k3", "decode.txt: C7's row line says C6 (two C6 rows, no C7)", "STOPPED decode.C6.row", (), c_k3)

    case("l", "decode.txt missing", "STOPPED decode", (), lambda dec, t: (dec, t), ("decode.txt",))

    def c_m(dec, t):
        return sub_once(dec, "run=" + RUN, "run=lab-20261119T173830Z", "run"), t
    case("m", "decode.txt: another run name", "STOPPED decode.run", (), c_m)

    def c_n(dec, t):
        t["C6"] = insert_after_first_event(t["C6"], b"                      permission:planted")
        return redecode(dec, "C6", t["C6"]), t
    case("n", "C6: a `permission` line with no PERM_TEST (the wider net is data only)",
         "perm_test=NONE_FOUND security_class_enabled_by_args=no",
         ("C6 perm_any_case_lines=1", "permission:planted"), c_n)

    def c_o(dec, t):
        t["C7"] = t["C7"].replace(b"\n", b"\r\n")
        return redecode(dec, "C7", t["C7"]), t
    case("o", "C7 with CRLF line ends (stripped before matching)",
         "perm_test=NONE_FOUND security_class_enabled_by_args=no",
         ("C7 cr_lines=344279", "C7 event_lines_not_read=0", "C7 class THREAD=86246"), c_o)

    case("z", "--root outside build/ (docs): refused with exit 2 and no output", "", (), None, (), "docs", 2)

    if os.path.lexists(TRY):
        assert not os.path.islink(TRY) and os.path.realpath(TRY) == TRY, "try fault: " + TRY_REL + " is not plain"
    os.makedirs(TRY, exist_ok=True)
    good = 0
    for cid, what, want, also, change, missing, root, want_rc in cases:
        d = os.path.join(TRY, cid)
        if change is not None:
            if os.path.lexists(d):
                assert not os.path.islink(d) and os.path.realpath(d) == d
                shutil.rmtree(d)
            dec, t = change(dec0, dict(t0))
            k = os.path.join(d, "build", "ktrace", RUN)
            os.makedirs(k)
            files = {"decode.txt": dec.encode("utf-8"), "C6.txt": t["C6"], "C7.txt": t["C7"]}
            for name, b in files.items():
                if name not in missing:
                    with open(os.path.join(k, name), "wb") as fh:
                        fh.write(b)
            root = TRY_REL + "/" + cid
        rc, o, e = search(root)
        last = o.rstrip("\n").split("\n")[-1] if o else ""
        if want.startswith("STOPPED "):
            ok = last.split()[:2] == ["perm_search=STOPPED", want.split()[1]]
            want_s = "perm_search=" + want + " ..."
        else:
            ok = last == want
            want_s = want
        lacking = [a for a in also if not has(o, a)]
        ok = ok and rc == want_rc and not lacking
        if want_rc == 2:
            ok = ok and o == "" and "--root must be a folder under the repository's build/" in e
        if cid == "d":
            ok = ok and counts(o) == counts(real) and len(counts(o)) > 20
        if change is not None:
            assert os.path.realpath(d) == d and not os.path.islink(d)
            shutil.rmtree(d)
        good += ok
        p("case %s: %s | want rc=%d %s%s | got rc=%d %s | %s" % (
            cid, what, want_rc, want_s or "(no output)", (" + " + "; ".join(also)) if also else "", rc,
            last or "(no output)", "ok" if ok else "WRONG"))
        if lacking:
            p("case %s: output lacks: %s" % (cid, "; ".join(lacking)))
    if good == len(cases):
        p("perm_try=PASS %d cases" % len(cases))
    else:
        p("perm_try=FAIL %d of %d cases ok" % (good, len(cases)))
    print("\n".join(out))
    return 0 if good == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
