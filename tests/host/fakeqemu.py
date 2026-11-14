#!/usr/bin/env python3
"""Test stand-in for qemu-system-x86_64 (used by test_qemu_run.py; never part of a real run).

It reads the -serial file:<path> and -pidfile <path> options that host/qemu-run.sh passes, writes its pid, prints a
fake boot to the serial file and behaves according to FAKE_MODE:
  clean     dump + end marker, exit 0 after 1 s     (guest shuts QEMU down)
  fastexit  dump + end marker, exit 0 at once       (regression: bug 1 in qemu-run-shim-check.md)
  crash     dump + end marker, exit 1
  hang      dump + end marker, then never exits     (regression: bug 2, and the kill fallback)
  nomarker  dump, no end marker, never exits
  baddump   dump of changed bytes + end marker, exit 0 after 1 s
  nodump    end marker only, exit 0 after 1 s
  twodone   dump + end marker twice, exit 0 after 1 s (T-01b scope 3: a program printing its own DONE)
  mutateself  as clean, but appends to its own file first (T-01b scope 4: the QEMU binary changes during a run)
  mutatekernel  as clean, but appends to its -kernel file while running (T-01b scope 5)
FAKE_EXEC_LOG, if set, gets one line per execution (its arguments), so tests can tell whether it ran at all.
FAKE_SEEN_LOG, if set, gets "kernel <path> <sha256>" and "drive <path> <sha256>" for the files it was given.
  noserial  writes nothing to the serial file, exit 1 at once (like QEMU failing to start KVM; fix c)
FAKE_DUMP_NAME / FAKE_DUMP_FILE name the binary to dump (od -An -tx1 -v format).
FAKE_SERIAL_EXTRA, if set, names a file whose bytes are written to the serial file after the binary dump and before
the end marker (T-05: a lab_test section with KTRACE lines, KDUMP sections).
It never creates the monitor socket, so qemu-run.sh's monitor `quit` fails and the kill fallback is exercised.
"""

import hashlib
import os
import sys
import time

args = sys.argv[1:]
if os.environ.get("FAKE_EXEC_LOG"):
    with open(os.environ["FAKE_EXEC_LOG"], "a") as log:
        log.write(" ".join(args) + "\n")
if args and args[0] == "--version":
    print("QEMU emulator version FAKE (test stand-in)")
    sys.exit(0)


def opt(name):
    return args[args.index(name) + 1]


with open(opt("-pidfile"), "w") as f:
    f.write(str(os.getpid()))
mode = os.environ["FAKE_MODE"]
if os.environ.get("FAKE_SEEN_LOG"):
    drive = opt("-drive").split("file=", 1)[1].split(",", 1)[0]
    with open(os.environ["FAKE_SEEN_LOG"], "w") as seen:
        for kind, path in (("kernel", opt("-kernel")), ("drive", drive)):
            with open(path, "rb") as f:
                seen.write("%s %s %s\n" % (kind, path, hashlib.sha256(f.read()).hexdigest()))
if mode == "mutateself":
    with open(os.path.abspath(__file__), "a") as me:
        me.write("\n# changed while running\n")
if mode == "noserial":
    print("qemu-system-x86_64: failed to initialize kvm: No such device (fake)", file=sys.stderr)
    sys.exit(1)
name = os.environ.get("FAKE_DUMP_NAME", "hello")
data = open(os.environ["FAKE_DUMP_FILE"], "rb").read() if os.environ.get("FAKE_DUMP_FILE") else b""
if mode == "baddump":
    data = data[:-1] + bytes([data[-1] ^ 0xFF]) if data else b"\x00"

with open(opt("-serial").split("file:", 1)[1], "w", newline="") as f:
    f.write("fake boot\r\n=== CRASHLAB BEGIN env\r\nQNX localhost 8.0.0 fake x86_64\r\n=== CRASHLAB END env rc=0\r\n")
    if mode != "nodump":
        f.write("=== CRASHLAB DUMP BEGIN %s %d\r\n" % (name, len(data)))
        for i in range(0, len(data), 16):
            f.write(" " + " ".join("%02x" % b for b in data[i:i + 16]) + "\r\n")
        f.write("=== CRASHLAB DUMP END %s\r\n" % name)
    if os.environ.get("FAKE_SERIAL_EXTRA"):
        with open(os.environ["FAKE_SERIAL_EXTRA"], "r", newline="", encoding="latin-1") as extra:
            f.write(extra.read())
    if mode != "nomarker":
        f.write("=== CRASHLAB DONE rc=0\r\n")
    if mode == "twodone":
        f.write("=== CRASHLAB DONE rc=0\r\n")
    f.flush()
if mode == "mutatekernel":
    with open(opt("-kernel"), "ab") as k:
        k.write(b"x")

if mode in ("clean", "baddump", "nodump", "twodone", "mutateself", "mutatekernel"):
    time.sleep(1)
    sys.exit(0)
if mode == "fastexit":
    sys.exit(0)
if mode == "crash":
    sys.exit(1)
time.sleep(1000)   # hang / nomarker: only qemu-run.sh's kill or timeout ends this
