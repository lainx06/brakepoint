#!/usr/bin/env python3
"""T-01f plan 1.1: a trial of the planned parse-time block (BLOCK below, the text plan 1.1 proposes for the top of the
Makefile) on GNU make 4.3 (/usr/bin/make) and the SDP's GNU make 4.4.1, in build/t01f/block-trial/, never the
repository's Makefile. The trial makefile is BLOCK, then the repository Makefile's line-47 form (`override MAKEFLAGS +=
--no-builtin-rules --no-print-directory`), a target `all` that prints RAN and a target `sub` that runs `$(MAKE) all`.
Every make runs with an environment built here (PATH=/usr/bin:/bin, HOME = a scratch folder, LC_ALL=C, TMPDIR = a
scratch folder, and the case's own variable), stdin from /dev/null. Prints one line per case: exit status, whether
the recipe ran, and make's error line (the scratch path written as <trial>).

Run from the repository root:  python3 -I -B docs/evidence/T-01f/block_trial.py > build/t01f/block-trial.txt
"""

import os
import shutil
import subprocess
import sys

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
TOP = os.path.join(ROOT, "build", "t01f", "block-trial")
QNX_HOST = os.path.join(os.path.expanduser("~"), "qnx800", "host", "linux", "x86_64")
MAKES = [("4.3", "/usr/bin/make"), ("4.4.1", os.path.join(QNX_HOST, "usr", "bin", "make"))]

BLOCK = r"""override CRASHLAB_MK_FLAGS := $(value MAKEFLAGS)
ifeq ($(origin MAKEFLAGS),command line)
  $(error refusing: MAKEFLAGS is set on make's command line; make stopped while reading the Makefile (T-01f scope 1))
endif
override CRASHLAB_MK_WHY_e := lets the environment replace the Makefile's assignments
override CRASHLAB_MK_WHY_i := passes over a refused step and goes on
override CRASHLAB_MK_WHY_n := runs the recipes that hold $$(MAKE) without the build
override CRASHLAB_MK_WHY_q := runs the recipes that hold $$(MAKE) without the build
override CRASHLAB_MK_WHY_t := runs the recipes that hold $$(MAKE) without the build
override CRASHLAB_MK_WHY_p := prints every variable's value, the environment's included
override CRASHLAB_MK_LETTERS := $(patsubst -%,%,$(firstword -$(CRASHLAB_MK_FLAGS)))
override CRASHLAB_MK_REFUSED := $(strip $(foreach c,e i n q t p,$(if $(findstring $(c),$(CRASHLAB_MK_LETTERS)),$(c))))
ifneq ($(CRASHLAB_MK_REFUSED),)
  $(error refusing: $(foreach c,$(CRASHLAB_MK_REFUSED),the make flag -$(c) is refused: it $(CRASHLAB_MK_WHY_$(c));) make stopped while reading the Makefile (T-01f scope 1))
endif
ifneq ($(findstring -*-eval-flags-*-,$(CRASHLAB_MK_FLAGS)),)
  $(error refusing: the make flag --eval is refused: its text is the caller's make code; make stopped while reading the Makefile (T-01f scope 1))
endif
"""
REST = """override MAKEFLAGS += --no-builtin-rules --no-print-directory
.PHONY: all sub
all:
\t@echo RAN
sub:
\t@echo RAN-PARENT
\t$(MAKE) -f trial.mk all
"""

# (case, make arguments, extra environment, target, expected: "pass" or "refuse")
CASES = [("no flag", [], {}, "all", "pass"),
         ("-s -k (allowed letters)", ["-s", "-k"], {}, "all", "pass"),
         ("-B -r -R -L -S -w (allowed letters)", ["-B", "-r", "-R", "-L", "-S", "-w"], {}, "all", "pass"),
         ("-j2 --trace --warn-undefined-variables", ["-j2", "--trace", "--warn-undefined-variables"], {}, "all", "pass"),
         ("command-line variables", ["PROFILE=none", "CTRL=a -i b", "NAME=-n"], {}, "all", "pass"),
         ("env MAKEFLAGS=-I<dir> (qnxsdp-env.sh's form)", [], {"MAKEFLAGS": "-I/usr/include"}, "all", "pass"),
         ("sub-make, parent given -j2 -s", ["-j2", "-s"], {}, "sub", "pass"),
         ("sub-make with a command-line variable", ["PROFILE=none"], {}, "sub", "pass")]
for c in "einqtp":
    CASES += [("-%s on the command line" % c, ["-" + c], {}, "all", "refuse"),
              ("env MAKEFLAGS=-%s" % c, [], {"MAKEFLAGS": "-" + c}, "all", "refuse"),
              ("env MAKEFLAGS=%s" % c, [], {"MAKEFLAGS": c}, "all", "refuse"),
              ("env GNUMAKEFLAGS=-%s" % c, [], {"GNUMAKEFLAGS": "-" + c}, "all", "refuse")]
CASES += [("-ki (k allowed, i refused)", ["-ki"], {}, "all", "refuse"),
          ("-ein (three refused)", ["-e", "-i", "-n"], {}, "all", "refuse"),
          ("MAKEFLAGS=-k on the command line", ["MAKEFLAGS=-k"], {}, "all", "refuse"),
          ("--eval", ["--eval=X:=1"], {}, "all", "refuse"),
          ("-E (4.4's short --eval)", ["-E", "X:=1"], {}, "all", "refuse"),
          ("env MAKEFLAGS=--eval=X:=1", [], {"MAKEFLAGS": "--eval=X:=1"}, "all", "refuse")]


def main():
    if os.path.lexists(TOP):
        shutil.rmtree(TOP)
    os.makedirs(os.path.join(TOP, "home"))
    os.makedirs(os.path.join(TOP, "tmp"))
    with open(os.path.join(TOP, "trial.mk"), "w", encoding="utf-8") as f:
        f.write(BLOCK + REST)
    bad = 0
    for ver, make in MAKES:
        for case, args, extra, target, want in CASES:
            env = {"PATH": "/usr/bin:/bin", "HOME": os.path.join(TOP, "home"), "LC_ALL": "C",
                   "TMPDIR": os.path.join(TOP, "tmp")}
            env.update(extra)
            p = subprocess.run([make, "-f", "trial.mk"] + args + [target], cwd=TOP, env=env, stdin=subprocess.DEVNULL,
                               capture_output=True, text=True, timeout=60)
            out = p.stdout + p.stderr
            ran = "RAN" in out.split("\n")
            errs = [l.replace(TOP, "<trial>") for l in out.split("\n") if "***" in l]
            got = "pass" if p.returncode == 0 and ran else "refuse" if p.returncode == 2 and not ran and errs else "other"
            ok = got == want
            bad += not ok
            print("make=%s case=%s want=%s got=%s rc=%d ran=%s %s | %s" % (ver, case, want, got, p.returncode, ran,
                                                                          "OK" if ok else "WRONG", " | ".join(errs)))
    print("block_trial: %d case(s), %d wrong" % (2 * len(CASES), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
