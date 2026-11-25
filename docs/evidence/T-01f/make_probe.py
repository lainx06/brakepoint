#!/usr/bin/env python3
"""T-01f plan, scope 1 (A1): what GNU make 4.3 (/usr/bin/make) and the SDP's GNU make 4.4.1 show in MAKEFLAGS while
they read a makefile, for each way a caller can give a flag, and whether a parse-time $(error) makes them exit
non-zero under the flags make-caller refuses. Two small probe makefiles in build/t01f/probe1/, never the
repository's Makefile. Every make runs with an environment built here (PATH=/usr/bin:/bin, HOME = a scratch folder,
LC_ALL=C, and the form's own variable), never the caller's, stdin from /dev/null. The scratch folder's path is
written as <probe> and the SDP's QNX_HOST as <QNX_HOST> (str.replace, as data). Prints one line per run.

Run from the repository root:  python3 -I -B docs/evidence/T-01f/make_probe.py > build/t01f/make-probe.txt
(QNX_HOST is not read from the environment: the SDP's make is taken at ~/qnx800/host/linux/x86_64/usr/bin/make.)
"""

import os
import shutil
import subprocess
import sys

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
TOP = os.path.join(ROOT, "build", "t01f", "probe1")
QNX_HOST = os.path.join(os.path.expanduser("~"), "qnx800", "host", "linux", "x86_64")
MAKES = [("4.3", "/usr/bin/make"), ("4.4.1", os.path.join(QNX_HOST, "usr", "bin", "make"))]

FORMS_MK = """\
$(info PARSE[$(MAKELEVEL)] MAKEFLAGS=[$(MAKEFLAGS)] first=[$(firstword -$(MAKEFLAGS))] origin=[$(origin MAKEFLAGS)] GNUMAKEFLAGS=[$(GNUMAKEFLAGS)])
.PHONY: all sub
all:
\t@echo "RECIPE[$(MAKELEVEL)] MAKEFLAGS=[$$MAKEFLAGS] PROBE_EVAL=[$(PROBE_EVAL)]"
\t@false
\t@echo "AFTER-FALSE[$(MAKELEVEL)]"
sub:
\t@echo "RECIPE[$(MAKELEVEL)] MAKEFLAGS=[$$MAKEFLAGS]"
\t$(MAKE) -f forms.mk all
"""

# The refusal at the top (before anything else) and at the end (after a variable and a rule): with -p, does make
# still print its database, and does it hold the makefile's variables?
CHECK = """\
override PROBE_LETTERS := $(firstword -$(MAKEFLAGS))
$(foreach c,e i n q t p,$(if $(findstring $(c),$(PROBE_LETTERS)),$(error probe: refusing the make flag -$(c))))
"""
TOP_MK = CHECK + "PROBE_VAR := probe-db-marker\n.PHONY: all\nall:\n\t@echo RAN-ALL\n"
END_MK = "PROBE_VAR := probe-db-marker\n.PHONY: all\nall:\n\t@echo RAN-ALL\n" + CHECK

FLAGS = ["-e", "-i", "-n", "-q", "-t", "-p", "-k", "-s", "-B", "-r", "-R", "-L", "-w", "-S", "-j2", "-l3", "-O",
         "--trace", "--no-silent", "--warn-undefined-variables", "--debug=b", "-I/tmp", "--eval=PROBE_EVAL:=1",
         "-E PROBE_EVAL:=1", "--shuffle", "-ki", "-is"]

# Section 3: command-line variables (escaped spaces, $, a leading -), options make does not know given through the
# environment, and what a sub-make sees at parse time after its parent's own `override MAKEFLAGS += ...` (the
# repository Makefile's line 47 form), with -j2 -s.
PARENT_MK = """\
$(info PARSE[$(MAKELEVEL)] MAKEFLAGS=[$(value MAKEFLAGS)])
override MAKEFLAGS += --no-builtin-rules --no-print-directory
$(info PARSE-AFTER-PLUS[$(MAKELEVEL)] MAKEFLAGS=[$(value MAKEFLAGS)])
.PHONY: all sub
all:
\t@echo "RECIPE[$(MAKELEVEL)] MAKEFLAGS=[$$MAKEFLAGS]"
sub:
\t@echo "RECIPE[$(MAKELEVEL)] MAKEFLAGS=[$$MAKEFLAGS]"
\t$(MAKE) -f parent.mk all
"""
VAR_FORMS = [("cmdline vars", ["PROFILE=none", "MUTANT="], {}),
             ("cmdline var with escaped space and -i", ["CTRL=a -i b"], {}),
             ("cmdline var with $", ["CTRL=a$$(x)b"], {}),
             ("cmdline var whose value starts with -", ["NAME=-i"], {}),
             ("env MAKEFLAGS unknown long option", [], {"MAKEFLAGS": "--bogus-option"}),
             ("env MAKEFLAGS unknown letter", [], {"MAKEFLAGS": "x"}),
             ("env MAKEFLAGS letters and words", [], {"MAKEFLAGS": "ks --trace -j2"}),
             ("env MAKEFLAGS with -- and a var", [], {"MAKEFLAGS": "s -- PROFILE=none"}),
             ("env MAKEFLAGS -f other.mk (T-01d K4's form)", [], {"MAKEFLAGS": "-f other.mk"})]
OTHER_MK = "$(info OTHER-MK-READ)\nall: ; @echo OTHER-ALL\n"


def scrub(text):
    return text.replace(TOP, "<probe>").replace(QNX_HOST, "<QNX_HOST>")


def run(make, args, extra_env, mk):
    env = {"PATH": "/usr/bin:/bin", "HOME": os.path.join(TOP, "home"), "LC_ALL": "C"}
    env.update(extra_env)
    p = subprocess.run([make, "-f", mk] + args, cwd=TOP, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, timeout=60, errors="replace")
    return p.returncode, p.stdout, p.stderr


def keep(out):
    """the probe's own lines and make's error lines, not -p's database"""
    return [l for l in out.split("\n") if l.startswith(("PARSE", "RECIPE", "AFTER-FALSE", "RAN-ALL", "make", "make:"))
            or "***" in l]


def main():
    if os.path.lexists(TOP):
        shutil.rmtree(TOP)
    os.makedirs(os.path.join(TOP, "home"))
    for name, text in (("forms.mk", FORMS_MK), ("top.mk", TOP_MK), ("end.mk", END_MK)):
        with open(os.path.join(TOP, name), "w", encoding="utf-8") as f:
            f.write(text)
    print("# make_probe.py: GNU make 4.3 = /usr/bin/make, 4.4.1 = <QNX_HOST>/usr/bin/make")
    for ver, make in MAKES:
        print("## make %s: forms.mk (target all: echo, false, echo; target sub: a $(MAKE) child)" % ver)
        for flag in FLAGS:
            words = flag.split(" ")
            forms = [("cmdline", words, {}, "all"),
                     ("env MAKEFLAGS", [], {"MAKEFLAGS": flag}, "all"),
                     ("env GNUMAKEFLAGS", [], {"GNUMAKEFLAGS": flag}, "all"),
                     ("cmdline MAKEFLAGS=", ["MAKEFLAGS=" + flag], {}, "all"),
                     ("child of cmdline", words, {}, "sub")]
            if flag.startswith("-") and not flag.startswith("--") and len(flag) <= 3 and flag[1:].isalpha():
                forms.insert(2, ("env MAKEFLAGS no dash", [], {"MAKEFLAGS": flag[1:]}, "all"))
            for form, args, extra, target in forms:
                rc, out, err = run(make, args + [target], extra, "forms.mk")
                lines = keep(out) + ["stderr: " + l for l in keep(err)]
                print("make=%s flag=%r form=%s rc=%d | %s" % (ver, flag, form, rc, scrub(" | ".join(lines))))
        print("## make %s: the parse-time refusal (top.mk: before anything; end.mk: after a variable and a rule)" % ver)
        for flag in ["-e", "-i", "-n", "-q", "-t", "-p", "-k", "-ki", "-pn"]:
            for mk in ("top.mk", "end.mk"):
                for form, args, extra in (("cmdline", [flag], {}), ("env MAKEFLAGS", [], {"MAKEFLAGS": flag})):
                    rc, out, err = run(make, args + ["all"], extra, mk)
                    db = "probe-db-marker" in out
                    printed_db = "# Make data base" in out
                    # the recipe ran only if its echo printed a line of its own; -p's database holds the recipe's text
                    ran = "RAN-ALL" in out.split("\n")
                    print("make=%s mk=%s flag=%s form=%s rc=%d ran_all=%s database_printed=%s database_has_var=%s"
                          " | %s" % (ver, mk, flag, form, rc, ran, printed_db, db,
                                     scrub(" | ".join(l for l in (out + err).split("\n") if "probe:" in l))))
        print("## make %s: section 3 (parent.mk: info before and after `override MAKEFLAGS += ...`; sub = a child)" % ver)
        for name, text in (("parent.mk", PARENT_MK), ("other.mk", OTHER_MK)):
            with open(os.path.join(TOP, name), "w", encoding="utf-8") as f:
                f.write(text)
        for form, args, extra in VAR_FORMS + [("child with -j2 -s", ["-j2", "-s"], {})]:
            target = "sub" if form.startswith("child") else "all"
            rc, out, err = run(make, args + [target], extra, "parent.mk")
            # section 3 keeps every stderr line: make names itself by its full path there
            lines = keep(out) + [l for l in out.split("\n") if l.startswith("OTHER")] + \
                ["stderr: " + l for l in err.split("\n") if l]
            print("make=%s form=%s rc=%d | %s" % (ver, form, rc, scrub(" | ".join(lines))))
        print("## make %s: section 4 (raw.mk: $(value MAKEFLAGS) next to $(MAKEFLAGS), --eval given two ways)" % ver)
        with open(os.path.join(TOP, "raw.mk"), "w", encoding="utf-8") as f:
            f.write("$(info RAW=[$(value MAKEFLAGS)] EXPANDED=[$(MAKEFLAGS)])\nall: ; @:\n")
        for form, args, extra in (("cmdline --eval", ["--eval=X:=1"], {}), ("env MAKEFLAGS --eval", [],
                                                                            {"MAKEFLAGS": "--eval=X:=1"}),
                                  ("cmdline -ks", ["-ks"], {})):
            rc, out, err = run(make, args + ["all"], extra, "raw.mk")
            print("make=%s form=%s rc=%d | %s" % (ver, form, rc, scrub(" | ".join(l for l in out.split("\n")
                                                                                  if l.startswith("RAW")))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
