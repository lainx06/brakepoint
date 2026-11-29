#!/usr/bin/env python3
"""throwaway, not product code (S-02 E1, R186). NEXT 47 step 2: E1's run-2 records into docs/evidence/S-02/e1/run2/records/,
made as e1/records.py (84aab8f6...) made the first run's; only the run, the block log and the output folder change.

Copies, byte for byte, the run's records (run.txt, qemu-line.txt, ref-qemu.txt, qemu-word-diff.txt from
~/s02-scratch/runs/e1-20261129T171737Z), the build record (~/s02-scratch/records/build-q1.txt) and the block's log and
guard record (build/run-block/<block sha256>-20261129T171737Z{.log,-guard.txt}); it refuses a source that holds the
home folder's path (none should: the scripts that wrote them write it as ~). No serial log, image or binary is copied
(card scope 3). Writes records/serial-excerpt.txt: the serial log's SHA-256 and size (checked against run.txt), then
every line outside the two od dumps, numbered, with a trailing CR removed; each dump is one line naming its range.
Read only but for docs/evidence/S-02/e1/run2/records/; no QEMU, no network, no AI; stdlib only. Refuses to overwrite.
Usage (repository root): python3 -I -B docs/evidence/S-02/e1/run2/records.py
"""

import hashlib
import os
import re
import sys

HOME = os.path.expanduser("~").rstrip("/")
RUN = os.path.join(HOME, "s02-scratch", "runs", "e1-20261129T171737Z")
BLOCK = "build/run-block/6c0cedc9f9754da31637271eef89ac91b4fbd69600ce91f50d82882dc7e9ed3f-20261129T171737Z"
OUT = "docs/evidence/S-02/e1/run2/records"
SOURCES = [(os.path.join(RUN, n), n) for n in ("run.txt", "qemu-line.txt", "ref-qemu.txt", "qemu-word-diff.txt")] + [
    (os.path.join(HOME, "s02-scratch", "records", "build-q1.txt"), "build-q1.txt"),
    (BLOCK + ".log", "run-block.log"), (BLOCK + "-guard.txt", "run-block-guard.txt")]


def t(s):
    return s.replace(HOME, "~") if HOME.startswith("/") else s


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    me = open(os.path.realpath(__file__), "rb").read()
    print("records: script sha256=%s; HOME written as ~" % sha(me))
    if not os.path.isfile("docs/evidence/S-02/e1/run2/records.py"):
        print("records: STOPPED: run me from the repository root")
        return 1
    if os.path.exists(OUT):
        print("records: STOPPED: %s exists (refusing to overwrite)" % OUT)
        return 1
    data = {}
    for src, name in SOURCES:
        try:
            with open(src, "rb") as f:
                b = f.read()
        except OSError as e:
            print("records: STOPPED: %s: %s" % (t(src), e.strerror))
            return 1
        if not b or os.fsencode(HOME) in b:
            print("records: STOPPED: %s is empty or holds the home folder's path" % t(src))
            return 1
        data[name] = (src, b)
    serial = open(os.path.join(RUN, "serial.log"), "rb").read()
    runtxt = data["run.txt"][1].decode()
    want = dict(l.split("=", 1) for l in runtxt.split("\n") if re.match(r"^serial_(sha256|bytes)=", l))
    if want.get("serial_sha256") != sha(serial) or want.get("serial_bytes") != str(len(serial)):
        print("records: STOPPED: serial.log is not the file run.txt records")
        return 1
    os.mkdir(OUT)
    for name, (src, b) in data.items():
        with open(os.path.join(OUT, name), "xb") as f:
            f.write(b)
        print("copied %s -> %s/%s sha256=%s bytes=%d" % (t(src), OUT, name, sha(b), len(b)))
    ex = ["serial-excerpt: ~/s02-scratch/runs/e1-20261129T171737Z/serial.log sha256=%s bytes=%d (run.txt: %s, %s)" % (
        sha(serial), len(serial), want["serial_sha256"], want["serial_bytes"]),
        "every line outside the od dumps, numbered as in the log, a trailing CR removed (made by e1/run2/records.py)"]
    text = serial.decode("latin-1").split("\n")
    if text and text[-1] == "":
        text.pop()
    dump = None
    for n, raw in enumerate(text, 1):
        line = raw[:-1] if raw.endswith("\r") else raw
        m = re.match(r"^=== CRASHLAB DUMP BEGIN (\S+) (\d+)$", line)
        if dump is None and m:
            dump = (m.group(1), n)
            continue
        if dump is not None:
            if line == "=== CRASHLAB DUMP END %s" % dump[0]:
                ex.append("%5d-%d: [the od dump of %s, %d lines, BEGIN and END included: left out]" % (
                    dump[1], n, dump[0], n - dump[1] + 1))
                dump = None
            continue
        ex.append("%5d: %s" % (n, line))
    if dump is not None:
        ex.append("[the dump of %s from line %d never ended]" % dump)
    body = ("\n".join(ex) + "\n").encode("latin-1")
    with open(os.path.join(OUT, "serial-excerpt.txt"), "xb") as f:
        f.write(body)
    print("wrote %s/serial-excerpt.txt sha256=%s bytes=%d lines=%d" % (OUT, sha(body), len(body), len(ex)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
