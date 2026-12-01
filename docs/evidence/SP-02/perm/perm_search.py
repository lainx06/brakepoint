#!/usr/bin/env python3
"""throwaway, not product code (SP-02 stop 1, NEXT 59; plan.md section 3; R323 Q-E8-2).

The `PERM_TEST` search of the owner's existing decode (2026-11-27) of T-04d's traced run lab-20261119T173829Z, rows
C6 and C7. Read only; no QEMU, no network, no AI; stdlib only; git by its absolute path with an environment built for
it, stdin from /dev/null. Prints data and no verdict.

1. Inputs. build/ktrace/lab-20261119T173829Z/decode.txt exists and names run=lab-20261119T173829Z; for each row it has
   exactly one `row=C<n>` line with usable=yes, then a `kev=` line naming docs/evidence/T-04d/runs/
   lab-20261119T173829Z/ktrace/C<n>.kev and a `text=` line naming build/ktrace/lab-20261119T173829Z/C<n>.txt with
   second_pass=identical. Each text exists as a regular file, is non-empty, and has decode.txt's text_bytes and
   text_sha256; HEAD's blob of the .kev has decode.txt's kev_bytes and kev_sha256. Each text has exactly one
   `TRACE_TRACELOGGER_ARGS::` line, and that line holds the word `crashlab_row=C<n>` of its own row. HEAD's blob of
   the run's deploy-manifest.txt has exactly one `git_commit=<40 hex>` line naming a commit, and that commit's
   target/include/lab_ktrace.h has exactly one `#define KT_ARGS` line. A failed input ends the search: the last line
   is `perm_search=STOPPED <check> <why>` and no count is printed.
2. The capture's arguments: each text's TRACE_TRACELOGGER_ARGS line, whether `-a` is one of its whitespace-split
   words, and the words that start with one `-` and hold a lowercase `a` (so a combined short-option word would show
   as data); KT_ARGS read from lab_ktrace.h at the manifest's git_commit, whether `-a` is one of its words, and
   whether the args line's words after `tracelogger` start with KT_ARGS's words.
3. Counts per row, over the text's lines (a trailing \\r stripped before matching, counted as data): lines; event
   lines (lines starting `t:`); event lines read by the form `t:0x<hex> CPU:<n> <CLASS> :<EVENT>` and the count of
   those that are not (first 5 shown); every class name in the class column with its count; event lines whose label
   is exactly PERM_TEST; lines holding PERM_TEST anywhere (header and continuation lines included); lines holding
   `perm` in any case (first 5 shown, as data).
4. Last line: `perm_test=FOUND <n>`, n the lines holding PERM_TEST anywhere over both rows (the exact-label lines
   are among them), or `perm_test=NONE_FOUND security_class_enabled_by_args=<yes|no>` (yes when either row's args
   line has the word `-a`).

--root DIR (tries only, never a record): reads decode.txt and the texts under DIR (a folder under the repository's
build/) in place of the repository root; git reads stay on the repository. The output says when it was used.
Usage (any folder): python3 -I -B docs/evidence/SP-02/perm/perm_search.py [--root DIR]
"""

import collections
import hashlib
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.realpath(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE)))))
SELF = "docs/evidence/SP-02/perm/perm_search.py"
RUN = "lab-20261119T173829Z"
DECODE = "build/ktrace/%s/decode.txt" % RUN
RUNDIR = "docs/evidence/T-04d/runs/%s" % RUN
MANIFEST = RUNDIR + "/deploy-manifest.txt"
KTRACE_H = "target/include/lab_ktrace.h"
ROWS = ("C6", "C7")
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
EVENT_RE = re.compile(r"t:0x[0-9a-fA-F]+ CPU:[0-9]+ (\S+)\s+:(\S+)")
HEX64 = re.compile(r"[0-9a-f]{64}")


class Stop(Exception):
    pass


def git(*args):
    p = subprocess.run(["/usr/bin/git", "-C", REPO] + list(args), stdin=subprocess.DEVNULL, capture_output=True,
                       env=ENV, timeout=120)
    return p.returncode, p.stdout


def sha(b):
    return hashlib.sha256(b).hexdigest()


def need(ok, check, why):
    if not ok:
        raise Stop("%s %s" % (check, why))


def kv(line):
    out = {}
    for w in line.split():
        if "=" in w:
            k, v = w.split("=", 1)
            out[k] = v
    return out


def parse_decode(text):
    lines = text.split("\n")
    need(lines and lines[0] == "run=" + RUN, "decode.run", "first line is not run=" + RUN)
    rows = {}
    for r in ROWS:
        idx = [i for i, l in enumerate(lines) if l.split(" ", 1)[0] == "row=" + r]
        need(len(idx) == 1, "decode.%s.row" % r, "%d row=%s lines (want 1)" % (len(idx), r))
        head = kv(lines[idx[0]])
        need(head.get("usable") == "yes", "decode.%s.usable" % r, "usable is not yes")
        block = []
        for l in lines[idx[0] + 1:]:
            if l.startswith("row="):
                break
            block.append(l)
        kevl = [l for l in block if l.startswith("kev=")]
        txtl = [l for l in block if l.startswith("text=")]
        need(len(kevl) == 1 and len(txtl) == 1, "decode.%s.lines" % r, "not exactly one kev= and one text= line")
        d = kv(kevl[0])
        d.update(kv(txtl[0]))
        need(d.get("kev") == "%s/ktrace/%s.kev" % (RUNDIR, r), "decode.%s.kev_path" % r, "kev= names another file")
        need(d.get("text") == "build/ktrace/%s/%s.txt" % (RUN, r), "decode.%s.text_path" % r,
             "text= names another file")
        need(d.get("second_pass") == "identical", "decode.%s.second_pass" % r, "second_pass is not identical")
        for k in ("kev_bytes", "text_bytes"):
            need(re.fullmatch(r"[0-9]+", d.get(k, "")) is not None, "decode.%s.%s" % (r, k), "not a number")
        for k in ("kev_sha256", "text_sha256"):
            need(HEX64.fullmatch(d.get(k, "")) is not None, "decode.%s.%s" % (r, k), "not 64 hex digits")
        rows[r] = d
    return rows


def args_line(lines, r):
    al = [l for l in lines if l.startswith("TRACE_TRACELOGGER_ARGS::")]
    need(len(al) == 1, "%s.args_line" % r, "%d TRACE_TRACELOGGER_ARGS lines (want 1)" % len(al))
    words = al[0].split("::", 1)[1].split()
    need("crashlab_row=" + r in words, "%s.args_row" % r, "the args line does not name crashlab_row=" + r)
    return al[0], words


def kt_args(blob):
    dl = [l for l in blob.split("\n") if re.match(r"\s*#\s*define\s+KT_ARGS\b", l)]
    need(len(dl) == 1, "kt_args.define", "%d #define KT_ARGS lines (want 1)" % len(dl))
    return dl[0].strip(), re.findall(r'"([^"]*)"', dl[0])


def main(argv):
    root, label = REPO, "repository"
    if argv:
        if len(argv) != 2 or argv[0] != "--root":
            print("usage: perm_search.py [--root DIR]", file=sys.stderr)
            return 2
        root = os.path.realpath(argv[1])
        build = os.path.realpath(os.path.join(REPO, "build"))
        if not root.startswith(build + os.sep) or not os.path.isdir(root):
            print("perm_search: --root must be a folder under the repository's build/", file=sys.stderr)
            return 2
        label = os.path.relpath(root, REPO) + " (--root: a try, not a record)"
    out = []
    p = out.append
    with open(os.path.join(HERE, os.path.basename(SELF)), "rb") as fh:
        p("# perm_search (SP-02 stop 1, plan.md section 3): data, no verdict")
        p("command=python3 -I -B %s%s" % (SELF, (" --root " + os.path.relpath(root, REPO)) if argv else ""))
        p("script=%s sha256=%s" % (SELF, sha(fh.read())))
    rc, head = git("rev-parse", "--verify", "HEAD^{commit}")
    p("head=%s" % (head.decode().strip() if rc == 0 else "UNREADABLE"))
    p("root=%s" % label)
    texts = {}
    try:
        need(rc == 0, "head", "git rev-parse HEAD failed")
        dpath = os.path.join(root, DECODE)
        need(os.path.isfile(dpath) and not os.path.islink(dpath), "decode", "no regular file " + DECODE)
        with open(dpath, "rb") as fh:
            db = fh.read()
        p("input %s bytes=%d sha256=%s" % (DECODE, len(db), sha(db)))
        rows = parse_decode(db.decode("utf-8", "replace"))
        for r in ROWS:
            d = rows[r]
            tp = os.path.join(root, d["text"])
            need(os.path.isfile(tp) and not os.path.islink(tp), "%s.text" % r, "no regular file " + d["text"])
            with open(tp, "rb") as fh:
                tb = fh.read()
            p("input %s bytes=%d sha256=%s (decode.txt: bytes=%s sha256=%s)" % (
                d["text"], len(tb), sha(tb), d["text_bytes"], d["text_sha256"]))
            need(len(tb) > 0, "%s.text_nonempty" % r, "the text is empty")
            need(len(tb) == int(d["text_bytes"]), "%s.text_bytes" % r, "size is not decode.txt's text_bytes")
            need(sha(tb) == d["text_sha256"], "%s.text_sha256" % r, "SHA-256 is not decode.txt's text_sha256")
            krc, kb = git("cat-file", "blob", "HEAD:" + d["kev"])
            need(krc == 0, "%s.kev_blob" % r, "HEAD has no blob " + d["kev"])
            p("input HEAD:%s bytes=%d sha256=%s (decode.txt: bytes=%s sha256=%s)" % (
                d["kev"], len(kb), sha(kb), d["kev_bytes"], d["kev_sha256"]))
            need(len(kb) == int(d["kev_bytes"]), "%s.kev_bytes" % r, "HEAD blob size is not decode.txt's kev_bytes")
            need(sha(kb) == d["kev_sha256"], "%s.kev_sha256" % r, "HEAD blob SHA-256 is not decode.txt's kev_sha256")
            texts[r] = tb
        mrc, mb = git("cat-file", "blob", "HEAD:" + MANIFEST)
        need(mrc == 0, "manifest", "HEAD has no blob " + MANIFEST)
        p("input HEAD:%s bytes=%d sha256=%s" % (MANIFEST, len(mb), sha(mb)))
        ml = mb.decode("utf-8", "replace").split("\n")
        gc = [l[len("git_commit="):] for l in ml if l.startswith("git_commit=")]
        need(len(gc) == 1 and re.fullmatch(r"[0-9a-f]{40}", gc[0]) is not None, "manifest.git_commit",
             "not exactly one git_commit=<40 hex> line")
        need(git("cat-file", "-e", gc[0] + "^{commit}")[0] == 0, "manifest.commit", "git_commit names no commit")
        mut = [l for l in ml if l.startswith("mutant=")]
        hrc, hb = git("cat-file", "blob", "%s:%s" % (gc[0], KTRACE_H))
        need(hrc == 0, "kt_args.file", "no %s at %s" % (KTRACE_H, gc[0]))
        p("input %s:%s bytes=%d sha256=%s" % (gc[0], KTRACE_H, len(hb), sha(hb)))
        p("manifest git_commit=%s %s" % (gc[0], " ".join(mut) if mut else "mutant=(no line)"))
        kline, kwords = kt_args(hb.decode("utf-8", "replace"))
        lines = {}
        for r in ROWS:
            ls = texts[r].decode("latin-1").split("\n")
            if ls and ls[-1] == "":
                ls.pop()
            lines[r] = ls
        cr = {r: sum(1 for l in lines[r] if l.endswith("\r")) for r in ROWS}
        for r in ROWS:
            lines[r] = [l[:-1] if l.endswith("\r") else l for l in lines[r]]
        args = {r: args_line(lines[r], r) for r in ROWS}
    except Stop as e:
        out.append("perm_search=STOPPED %s" % e)
        print("\n".join(out))
        return 0

    p("")
    p("## 2. the capture's arguments")
    p("kt_args_source=%s:%s" % (gc[0], KTRACE_H))
    p("kt_args_line=%s" % kline)
    p("kt_args_words=%s" % " ".join(kwords))
    p("kt_args_has_a=%s" % ("yes" if "-a" in kwords else "no"))
    has_a = {}
    for r in ROWS:
        line, words = args[r]
        has_a[r] = "-a" in words
        tail = words[1:] if words and words[0] == "tracelogger" else words
        dash_a = [w for w in words if w.startswith("-") and not w.startswith("--") and "a" in w[1:]]
        p("%s args_line=%s" % (r, line))
        p("%s args_has_a=%s" % (r, "yes" if has_a[r] else "no"))
        p("%s args_dash_words_with_a=%s" % (r, " ".join(dash_a) if dash_a else "none"))
        p("%s args_start_with_kt_args=%s" % (r, "yes" if tail[:len(kwords)] == kwords else "no"))

    p("")
    p("## 3. counts per row")
    total_any, total_label = 0, 0
    for r in ROWS:
        ls = lines[r]
        ev = [l for l in ls if l.startswith("t:")]
        classes = collections.Counter()
        unread, label = [], 0
        for l in ev:
            m = EVENT_RE.match(l)
            if not m:
                unread.append(l)
                continue
            classes[m.group(1)] += 1
            if m.group(2) == "PERM_TEST":
                label += 1
        anyw = sum(1 for l in ls if "PERM_TEST" in l)
        permi = [(i, l) for i, l in enumerate(ls, 1) if "perm" in l.lower()]
        total_any += anyw
        total_label += label
        p("%s lines=%d cr_lines=%d event_lines=%d event_lines_read=%d event_lines_not_read=%d" % (
            r, len(ls), cr[r], len(ev), len(ev) - len(unread), len(unread)))
        for l in unread[:5]:
            p("%s not_read: %s" % (r, l[:200]))
        p("%s classes=%d" % (r, len(classes)))
        for c in sorted(classes):
            p("%s class %s=%d" % (r, c, classes[c]))
        p("%s perm_test_label_lines=%d" % (r, label))
        p("%s perm_test_anywhere_lines=%d" % (r, anyw))
        p("%s perm_any_case_lines=%d" % (r, len(permi)))
        for i, l in permi[:5]:
            p("%s perm_line %d: %s" % (r, i, l[:200]))
    p("")
    p("perm_test_label_lines_total=%d perm_test_anywhere_lines_total=%d" % (total_label, total_any))
    if total_any:
        p("perm_test=FOUND %d" % total_any)
    else:
        p("perm_test=NONE_FOUND security_class_enabled_by_args=%s" % ("yes" if any(has_a.values()) else "no"))
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
