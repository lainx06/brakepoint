#!/usr/bin/env python3
"""throwaway, not product code (S-02 E5, R186). NEXT 53 step 2: E5 (a)'s records into
docs/evidence/S-02/e5/records-a/, made as e8/records.py (b9fc4497..., 4c3ca27) made E8's; only the runs, the build's
files, the block log and the output folder change.

Copies, byte for byte: each boot's run.txt, qemu-line.txt, ref-qemu.txt and qemu-word-diff.txt (from the twelve run
folders under ~/s02-scratch/q4a/runs/, into records-a/<run folder>/); the build record and the clone's deploy manifest
(~/s02-scratch/q4a/records/); the ten step logs that are not empty (~/s02-scratch/q4a/records/build-q4a-logs/:
make-target, make-matrix-ctl, make-image, mkqnximage-{trial,e5u,e5t} and dumpifs-list-{clone,trial,e5u,e5t}, into
records-a/build-q4a-logs/; the four empty ones are only listed); and the block's log and guard record
(build/run-block/<block sha256>-20261130T180527Z{.log,-guard.txt}). It refuses an empty source, and a source that holds
the home folder's path, but for the make-image and three mkqnximage step logs, where mkqnximage prints its folder:
there the home folder is written as ~ (as data, str.replace), and the record names the source's own SHA-256 and size
and the count replaced. Every file it writes is checked first to hold neither the home folder's path nor the login
name as a whole word (read at run time), and (R312) no text in the form of a shadow field 2 (@S@ and 8 or more base64
characters): a shadow line holds its field 2, so a file without one holds no shadow line. As data: the count of lines
naming a shadow user (rootish, ctl_user) in each serial log. No serial log, image, .kev or binary is copied (card scope
3). Writes records-a/<run folder>/serial-excerpt.txt per boot: the serial log's SHA-256 and size (checked against
run.txt), then every line outside the od dumps of the binaries and the kernel-trace dumps, numbered as in the log, a
trailing CR removed; each dump is one line naming its range. Read only but for docs/evidence/S-02/e5/records-a/; no
QEMU, no network, no AI; stdlib only. Refuses to overwrite.
Usage (repository root): python3 -I -B docs/evidence/S-02/e5/records_a.py
"""

import hashlib
import os
import pwd
import re
import sys

HOME = os.path.expanduser("~").rstrip("/")
LOGIN = pwd.getpwuid(os.getuid()).pw_name
S = os.path.join(HOME, "s02-scratch", "q4a")
RUNS = ["e5u-20261130T180527Z", "e5t-20261130T180641Z", "e5u-20261130T181834Z", "e5t-20261130T181946Z",
        "e5u-20261130T183128Z", "e5t-20261130T183236Z", "e5u-20261130T184420Z", "e5t-20261130T184529Z",
        "e5u-20261130T185717Z", "e5t-20261130T185824Z", "e5u-20261130T191010Z", "e5t-20261130T191116Z"]
BLOCK = "build/run-block/a5a482dc75973b228ecd1e8201076a4b9bc56a84986cf022708b0b8088ca6d92-20261130T180527Z"
OUT = "docs/evidence/S-02/e5/records-a"
STEPS = ["make-target", "make-matrix-ctl", "make-image", "mkqnximage-trial", "mkqnximage-e5u", "mkqnximage-e5t",
         "dumpifs-list-clone", "dumpifs-list-trial", "dumpifs-list-e5u", "dumpifs-list-e5t"]
TILDE_OK = ("make-image.txt", "mkqnximage-trial.txt", "mkqnximage-e5u.txt", "mkqnximage-e5t.txt")
FIELD2 = re.compile(rb"@S@[A-Za-z0-9+/]{8,}")
USERS = re.compile(rb"(?<![A-Za-z0-9_])(rootish|ctl_user)(?![A-Za-z0-9_])")


def t(s):
    return s.replace(HOME, "~") if HOME.startswith("/") else s


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sources():
    out = []
    for run in RUNS:
        for n in ("run.txt", "qemu-line.txt", "ref-qemu.txt", "qemu-word-diff.txt"):
            out.append((os.path.join(S, "runs", run, n), "%s/%s" % (run, n)))
    for n in ("build-q4a.txt", "clone-deploy-manifest.txt"):
        out.append((os.path.join(S, "records", n), n))
    for step in STEPS:
        n = step + ".txt"
        out.append((os.path.join(S, "records", "build-q4a-logs", n), "build-q4a-logs/" + n))
    out += [(BLOCK + ".log", "run-block.log"), (BLOCK + "-guard.txt", "run-block-guard.txt")]
    return out


def excerpt(run, serial, want):
    ex = ["serial-excerpt: ~/s02-scratch/q4a/runs/%s/serial.log sha256=%s bytes=%d (run.txt: %s, %s)" % (
        run, sha(serial), len(serial), want["serial_sha256"], want["serial_bytes"]),
        "every line outside the od dumps of the binaries and the kernel-trace dumps, numbered as in the log, a "
        "trailing CR removed (made by e5/records_a.py)"]
    text = serial.decode("latin-1").split("\n")
    if text and text[-1] == "":
        text.pop()
    dump = None
    for n, raw in enumerate(text, 1):
        line = raw[:-1] if raw.endswith("\r") else raw
        m = re.match(r"^=== CRASHLAB (DUMP|KDUMP) BEGIN (\S+) (\d+)$", line)
        if dump is None and m:
            dump = (m.group(1), m.group(2), n)
            continue
        if dump is not None:
            if line == "=== CRASHLAB %s END %s" % (dump[0], dump[1]):
                ex.append("%6d-%d: [the %s of %s, %d lines, BEGIN and END included: left out]" % (
                    dump[2], n, "od dump" if dump[0] == "DUMP" else "kernel-trace dump", dump[1], n - dump[2] + 1))
                dump = None
            continue
        ex.append("%6d: %s" % (n, line))
    if dump is not None:
        ex.append("[the %s of %s from line %d never ended]" % dump)
    return ("\n".join(ex) + "\n").encode("latin-1")


def main():
    me = open(os.path.realpath(__file__), "rb").read()
    print("records_a: script sha256=%s; HOME written as ~" % sha(me))
    if not os.path.isfile("docs/evidence/S-02/e5/records_a.py"):
        print("records_a: STOPPED: run me from the repository root")
        return 1
    if os.path.exists(OUT):
        print("records_a: STOPPED: %s exists (refusing to overwrite)" % OUT)
        return 1
    home_b = os.fsencode(HOME)
    login_re = re.compile(rb"(?<![A-Za-z0-9_])" + re.escape(os.fsencode(LOGIN)) + rb"(?![A-Za-z0-9_])")
    writes, notes = {}, {}
    for src, name in sources():
        try:
            with open(src, "rb") as f:
                b = f.read()
        except OSError as e:
            print("records_a: STOPPED: %s: %s" % (t(src), e.strerror))
            return 1
        if not b:
            print("records_a: STOPPED: %s is empty" % t(src))
            return 1
        if home_b in b:
            if os.path.basename(name) not in TILDE_OK:
                print("records_a: STOPPED: %s holds the home folder's path" % t(src))
                return 1
            notes[name] = "source sha256=%s bytes=%d; the home folder written as ~ %d time(s)" % (
                sha(b), len(b), b.count(home_b))
            b = b.replace(home_b, b"~")
        writes[name] = (src, b)
    logs = os.path.join(S, "records", "build-q4a-logs")
    print("data: the step logs not copied: %s" % " ".join(
        "%s(%d bytes)" % (f, os.path.getsize(os.path.join(logs, f))) for f in sorted(os.listdir(logs))
        if f[:-len(".txt")] not in STEPS))
    for run in RUNS:
        serial = open(os.path.join(S, "runs", run, "serial.log"), "rb").read()
        runtxt = writes["%s/run.txt" % run][1].decode()
        want = dict(l.split("=", 1) for l in runtxt.split("\n") if re.match(r"^serial_(sha256|bytes)=", l))
        if want.get("serial_sha256") != sha(serial) or want.get("serial_bytes") != str(len(serial)):
            print("records_a: STOPPED: %s's serial.log is not the file run.txt records" % run)
            return 1
        print("data: %s serial.log lines naming a shadow user (rootish, ctl_user, as whole words): %d" % (
            run, len([l for l in serial.split(b"\n") if USERS.search(l)])))
        writes["%s/serial-excerpt.txt" % run] = ("(made from %s/serial.log)" % t(os.path.join(S, "runs", run)),
                                                 excerpt(run, serial, want))
    bad = [n for n, (_, b) in writes.items() if home_b in b or login_re.search(b)]
    if bad:
        print("records_a: STOPPED: would write the home folder's path or the login name in: %s" % " ".join(bad))
        return 1
    f2 = [n for n, (_, b) in writes.items() if FIELD2.search(b)]
    if f2:
        print("records_a: STOPPED: would write text in a shadow field 2's form in: %s" % " ".join(f2))
        return 1
    print("records_a: every file to be written holds neither the home folder's path nor the login name as a whole "
          "word, nor text in a shadow field 2's form (%d files)" % len(writes))
    os.mkdir(OUT)
    for name, (src, b) in writes.items():
        d = os.path.dirname(os.path.join(OUT, name))
        if not os.path.isdir(d):
            os.mkdir(d)
        with open(os.path.join(OUT, name), "xb") as f:
            f.write(b)
        print("%s %s -> %s/%s sha256=%s bytes=%d%s" % (
            "wrote" if name.endswith("serial-excerpt.txt") else "copied", t(src), OUT, name, sha(b), len(b),
            "; lines=%d" % b.count(b"\n") if name.endswith("serial-excerpt.txt") else
            ("; " + notes[name]) if name in notes else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
