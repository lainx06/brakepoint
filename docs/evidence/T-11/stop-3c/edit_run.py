#!/usr/bin/env python3
"""T-11 stop 3c: puts a trial form of R367's RUN field into runner.c's RUN line, in the trial clone only (the path
must lie under build/t11/trial3c/). FORM: ctl (R367's words: the folder of SIM_CTL_PATH, computed where RUN is
printed) or literal (the text /dev/sim, a form test_t07b_runner_report's harness can build).
    python3 -I -B edit_run.py FORM PATH"""
import os
import sys

OLD = '    printf(" args=%d\\n", nargs);\n'
NEW = {"ctl": ('    printf(" args=%d prefix=%.*s\\n", nargs, (int)(strrchr(SIM_CTL_PATH, \'/\') - SIM_CTL_PATH),\n'
               '           SIM_CTL_PATH);   /* trial: the folder of SIM_CTL_PATH */\n'),
       "literal": ('    printf(" args=%d prefix=%s\\n", nargs, "/dev/sim");   /* trial: a literal the harness can '
                   'build */\n')}
if len(sys.argv) != 3 or sys.argv[1] not in NEW or "/build/t11/trial3c/" not in os.path.abspath(sys.argv[2]):
    sys.exit("edit_run: give FORM (ctl or literal) and a runner.c under build/t11/trial3c/")
with open(sys.argv[2], encoding="utf-8") as f:
    s = f.read()
if s.count(OLD) != 1:
    sys.exit("edit_run: %d copies of RUN's args printf" % s.count(OLD))
with open(sys.argv[2], "w", encoding="utf-8") as f:
    f.write(s.replace(OLD, NEW[sys.argv[1]]))
print("edit_run: %s" % sys.argv[1])
