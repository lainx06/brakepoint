#!/usr/bin/env python3
"""T-11 stop 3c: a draft of step 3c's overflow half (R367, Q-S3b-1), applied only in the trial clone by trial.sh; not
applied to the working tree before the lead rules on stop 3c. Edits target/include/run_launch.h and
target/runner/runner.c in the current folder; each edit's old text must occur exactly once, or nothing is written.
    python3 -I -B <this file>   (from the root of the tree to change)"""
import sys

H_OLD = (" * earlier record missing from launch0 can be in it. The runner prints restarted_pid=overflow,"
         " still kills the"
         " pids\n * it kept, and exits 9. RUN_LAUNCH_OVERFLOWED names it for tests/host/run_launch_host.c, which builds"
         " against the\n * header before and after step 3b. */\n")
H_NEW = (" * earlier record missing from launch0 can be in it. The runner prints restarted_pid=overflow,"
         " signals none of"
         " the\n * pids it kept (step 3c, launch_signalled) and exits 9. RUN_LAUNCH_OVERFLOWED names it for\n"
         " * tests/host/run_launch_host.c, which builds against the header before and after step 3b. */\n")
F_OLD = "    return nlaunch0 > LAUNCH_MAX || nlaunch1 > LAUNCH_MAX;\n}\n"
F_NEW = (F_OLD + "\n"
         "/* T-11 step 3c (R367, Q-S3b-1): how many pids of the restarted set the runner signals after the"
         " run (SIGKILL,"
         " then\n * kill(pid, 0) until each is gone): every one, or none in an overflow, where a record the"
         " runner cannot"
         " tie to this\n * row may name a pid that now belongs to another process. reap_user still ends the"
         " controller's"
         " own user's\n * processes. RUN_LAUNCH_SIGNALLED names it for tests/host/run_launch_host.c. */\n"
         "#define RUN_LAUNCH_SIGNALLED 1\n"
         "static inline int launch_signalled(int nrestarted, int overflow)\n"
         "{\n    return overflow ? 0 : nrestarted;\n}\n")
C_OLD = (" *     misses); after reap_user it confirms each gone (kill(pid, 0), ESRCH), and user_gone needs"
         " that too. A HAM"
         " line\n")
C_NEW = (" *     misses); after reap_user it confirms each gone (kill(pid, 0), ESRCH), and user_gone needs that too. In"
         " an\n *     overflow (a listing over LAUNCH_MAX) it signals no pid taken from a record and"
         " confirms none (T-11,"
         " R367;\n *     restarted_pid=overflow, exit 9). A HAM line\n")
O_OLD = "        launch_overflow = launch_overflowed(nlaunch0, nlaunch1);   /* T-11 (R352 E1) */\n"
O_NEW = (O_OLD + "        nrestarted = launch_signalled(nrestarted, launch_overflow);   /* T-11 (R367): none in an"
         " overflow */\n")
G_OLD = "            restarted_gone = restarted_gone && gone;\n        }\n        if (f8.declared) {\n"
G_NEW = ("            restarted_gone = restarted_gone && gone;\n        }\n"
         "        restarted_gone = restarted_gone && !launch_overflow;   /* T-11 (R367): none confirmed in an overflow"
         " */\n        if (f8.declared) {\n")


def edit(path, pairs):
    with open(path, encoding="utf-8") as f:
        s = f.read()
    for a, b in pairs:
        if s.count(a) != 1:
            sys.exit("patch_3c_overflow: %s: %d copies of %r" % (path, s.count(a), a[:60]))
        s = s.replace(a, b)
    return s


new = {"target/include/run_launch.h": edit("target/include/run_launch.h", [(H_OLD, H_NEW), (F_OLD, F_NEW)]),
       "target/runner/runner.c": edit("target/runner/runner.c", [(C_OLD, C_NEW), (O_OLD, O_NEW), (G_OLD, G_NEW)])}
for path, text in new.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
print("patch_3c_overflow: applied")
