#!/bin/bash
# tools/loop/hooks/time-guard.sh (P-01 item 7, R218): a Claude Code PreToolUse hook, the owner's hard stop.
#
# Claude Code 2.1.330's hook help text (read from the installed binary, quoted in docs/evidence/P-01/):
#   "Before tool execution ... Input to command is JSON of tool call arguments.
#    Exit code 0 - stdout/stderr not shown
#    Exit code 2 - show stderr to model and block tool call
#    Other exit codes - show stderr to user only but continue with tool call"
# So: from 23:50 to 06:00 America/New_York (R336, P-03; 23:40 before it), and whenever the stop marker
# ~/.crashlab-loop-stop exists (written by compact-stop.sh), every tool call is blocked (exit 2, the reason on stderr).
# One exception: a Bash call whose whole command is `tools/loop/handoff.sh ...` (optionally
# `bash tools/loop/handoff.sh ...`), with no shell operator in it, so the builder can leave its handoff. From 23:40 to
# 23:50 each call gets the warning, naming 23:50, as JSON on stdout (`systemMessage`, "Warning message shown to the
# user", and hookSpecificOutput.additionalContext for the model).
# Any other failure of this script exits 2 as well inside the stop window (fail closed) and 0 outside it.
#
# Test-only clock: CRASHLAB_LOOP_NOW=<seconds since the epoch> is used only when CRASHLAB_LOOP_TEST=1 is also set.
# Install (owner, one command): see docs/evidence/P-01/install.md.
python3 -I -c '
import json, os, re, sys, time
from datetime import datetime
from zoneinfo import ZoneInfo

STOP_MSG = "Hard stop 23:50 ET (owner rule)"
WARN_MSG = "Hard stop at 23:50 ET (owner rule), less than 10 minutes away: finish the step, write the handoff"
MARK_MSG = ("Stop marker ~/.crashlab-loop-stop is set (a context compaction, R218): write the handoff with "
            "tools/loop/handoff.sh and stop; a fresh session continues from it")
HANDOFF = re.compile(r"^\s*(bash\s+)?(\./)?tools/loop/handoff\.sh(\s+[A-Za-z0-9_./=+:@%,-]+)*\s*$")

now = time.time()
if os.environ.get("CRASHLAB_LOOP_TEST") == "1" and os.environ.get("CRASHLAB_LOOP_NOW"):
    now = float(os.environ["CRASHLAB_LOOP_NOW"])
ny = datetime.fromtimestamp(now, ZoneInfo("America/New_York"))
minutes = ny.hour * 60 + ny.minute
in_stop = minutes >= 23 * 60 + 50 or minutes < 6 * 60
in_warn = 23 * 60 + 40 <= minutes < 23 * 60 + 50
marker = os.path.exists(os.path.join(os.path.expanduser("~"), ".crashlab-loop-stop"))

if not (in_stop or marker):
    if in_warn:
        print(json.dumps({"systemMessage": WARN_MSG,
                          "hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": WARN_MSG}}))
    sys.exit(0)

reason = STOP_MSG if in_stop else MARK_MSG
try:
    data = json.loads(sys.stdin.read())
    cmd = data.get("tool_input", {}).get("command", "") if data.get("tool_name") == "Bash" else None
except Exception:
    cmd = None
if isinstance(cmd, str) and "\n" not in cmd and HANDOFF.match(cmd):
    sys.exit(0)
sys.stderr.write("%s (New York time %s). Only tools/loop/handoff.sh may run now.\n" % (reason, ny.strftime("%H:%M")))
sys.exit(2)
'
rc=$?
[ "$rc" = 0 ] || [ "$rc" = 2 ] || {
  # the Python part failed (exit 1 would let the call through): judge by the clock alone, failing closed in the window
  hm=$(TZ=America/New_York date +%H%M)
  if [ "${hm:-0000}" -ge 2350 ] || [ "${hm:-0000}" -lt 0600 ] || [ -e "$HOME/.crashlab-loop-stop" ]; then
    echo "Hard stop 23:50 ET (owner rule) (time-guard.sh: its check failed with exit $rc, so the call is blocked)" >&2
    exit 2
  fi
  exit 0
}
exit "$rc"
