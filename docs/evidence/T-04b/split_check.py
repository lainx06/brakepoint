#!/usr/bin/env python3
"""T-04b (R135 Q3: "the split, accepted; the calibration matrix shows reference and logblock unchanged"): the split of
target/include/ctrl_core.h into ctrl_rule.h (the rule) and ctrl_core.h (the ring) leaves every program that includes
ctrl_core.h built from the same code. Two checks, each on the old header (OLD's target/include) and the new one (this
tree's), with nothing else different:

  1. the preprocessed code (host gcc, -E -P, whitespace normalised) of every program that includes ctrl_core.h
     (reference, buggy-fast, logblock and tests/host/ctrl_model.c) is identical. (The programs, not the header alone:
     a number such as CTRL_MARGIN_MM is used only in their own code. The first record, split-check.txt, compared
     `#include "ctrl_core.h"` alone, which cannot see such a number change; tests/host/test_plain.py found it with a
     seeded change. Check 2 covered it there too.)
  2. reference, buggy-fast and logblock, each compiled twice with the QNX compiler and the lab's flags (the Makefile's
     QCCFLAGS without qcc's -V), have byte-identical .text, .rodata and .data sections and the same size of each of
     those and .bss (which holds no bytes in the file; readelf -S gives its size) (CLAUDE.md, T-01 M4: compare
     stripped code sections; the debug info names the headers, so whole files differ).

    python3 -I docs/evidence/T-04b/split_check.py OLD [QNX_HOST]   (QNX_HOST: the SDP host folder, default $QNX_HOST)

Builds in a temporary folder, deleted at the end; nothing in the repository is written. A CHECK line per claim; exit 0
only if every CHECK passes. The home folder is printed as ~.
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CONTROLLERS = ("reference", "buggy-fast", "logblock")
SECTIONS = (".text", ".rodata", ".data", ".bss")
FLAGS = ["-std=gnu11", "-O2", "-g", "-Wall", "-Wextra", "-Werror"]
bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        bad = 1


def home(text):
    return text.replace(os.path.expanduser("~"), "~")


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=300, **kw)


def main(argv):
    if len(argv) not in (2, 3):
        print(__doc__)
        return 2
    old = argv[1]
    qnx_host = argv[2] if len(argv) == 3 else os.environ.get("QNX_HOST", "")
    bindir = os.path.join(qnx_host, "usr", "bin")
    cc, objcopy = os.path.join(bindir, "ntox86_64-gcc"), os.path.join(bindir, "ntox86_64-objcopy")
    readelf = os.path.join(bindir, "ntox86_64-readelf")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    base = os.path.dirname(os.path.dirname(os.path.dirname(qnx_host.rstrip("/"))))   # <sdp>/host/linux/x86_64
    env.update(QNX_HOST=qnx_host, QNX_TARGET=os.path.join(base, "target", "qnx"))
    print("old: %s = %s" % (old, run(["git", "-C", REPO, "rev-parse", old], env=env).stdout.strip()))
    print("compiler: %s" % home(cc))
    print("version: %s" % run([cc, "--version"], env=env).stdout.splitlines()[0])
    print("flags: %s (the Makefile's QCCFLAGS without qcc's -Vgcc_ntox86_64)" % " ".join(FLAGS))
    tmp = tempfile.mkdtemp()
    try:
        inc = {"old": os.path.join(tmp, "old"), "new": os.path.join(REPO, "target", "include")}
        os.makedirs(inc["old"])
        for name in os.listdir(inc["new"]):
            shutil.copy(os.path.join(inc["new"], name), inc["old"])
        os.remove(os.path.join(inc["old"], "ctrl_rule.h"))
        with open(os.path.join(inc["old"], "ctrl_core.h"), "w", encoding="utf-8") as f:
            f.write(run(["git", "-C", REPO, "show", "%s:target/include/ctrl_core.h" % old], env=env).stdout)
        for w in ("old", "new"):
            with open(os.path.join(inc[w], "ctrl_core.h"), "rb") as f:
                print("%s ctrl_core.h: sha256 %s" % (w, hashlib.sha256(f.read()).hexdigest()))
        check(not os.path.exists(os.path.join(inc["old"], "ctrl_rule.h")) and
              os.path.exists(os.path.join(inc["new"], "ctrl_rule.h")), "only the new tree has ctrl_rule.h")

        users = ["target/controllers/%s.c" % c for c in CONTROLLERS] + ["tests/host/ctrl_model.c"]
        for rel in users:
            pp = {}
            for w in ("old", "new"):
                p = run(["gcc", "-std=gnu11", "-E", "-P", "-I", inc[w], os.path.join(REPO, rel)], env=env)
                pp[w] = " ".join(p.stdout.split()) if p.returncode == 0 else ""
                print("%s %s: preprocessed %d bytes (normalised), sha256 %s" % (
                    rel, w, len(pp[w]), hashlib.sha256(pp[w].encode()).hexdigest()))
            check(len(pp["old"]) > 1000 and pp["old"] == pp["new"],
                  "%s: the preprocessed code is identical with the old and the new header (and not empty)" % rel)

        for c in CONTROLLERS:
            src = os.path.join(REPO, "target", "controllers", c + ".c")
            secs = {}
            for w in ("old", "new"):
                out = os.path.join(tmp, "%s.%s" % (c, w))
                p = run([cc] + FLAGS + ["-I", inc[w], "-o", out, src], env=env)
                check(p.returncode == 0, "%s builds with the %s header" % (c, w))
                if p.returncode != 0:
                    print(home(p.stderr))
                    return 1
                secs[w] = {}
                heads = run([readelf, "-S", "-W", out], env=env).stdout   # .bss holds no bytes in the file: its size
                for s in SECTIONS:
                    m = re.search(r"\] %s +\S+ +[0-9a-f]+ +[0-9a-f]+ +([0-9a-f]+) " % re.escape(s), heads)
                    secs[w][s + " size"] = int(m.group(1), 16) if m else None
                    dump = out + s.replace(".", "_") + ".bin"
                    run([objcopy, "-O", "binary", "--only-section=" + s, out, dump], env=env)
                    with open(dump, "rb") as f:
                        data = f.read()
                    secs[w][s] = (len(data), hashlib.sha256(data).hexdigest())
            for s in SECTIONS:
                o, n = secs["old"][s], secs["new"][s]
                print("%s %s: old %d B %s, new %d B %s; section size old %s, new %s" % (
                    c, s, o[0], o[1][:16], n[0], n[1][:16], secs["old"][s + " size"], secs["new"][s + " size"]))
            check(all(secs[w][s + " size"] is not None for w in ("old", "new") for s in SECTIONS),
                  "%s: readelf names every section's size" % c)
            check(secs["old"][".text"][0] > 0 and secs["old"] == secs["new"],
                  "%s: .text, .rodata and .data byte-identical, and every section's size equal (.bss's too), with the "
                  "old and the new header" % c)
    finally:
        shutil.rmtree(tmp)
    print("T-04b split check: %s" % ("every CHECK passed" if not bad else "a CHECK failed"))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv))
