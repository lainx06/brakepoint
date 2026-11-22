#!/bin/bash
# tools/loop/hooks/compact-stop.sh (P-01 item 8, R218): a Claude Code PreCompact hook. A new session, not compaction.
#
# Claude Code 2.1.330's hook help text (read from the installed binary, quoted in docs/evidence/P-01/):
#   "Before conversation compaction ... Input to command is JSON with compaction details.
#    Exit code 0 - stdout appended as custom compact instructions
#    Exit code 2 - block compaction"
# On an automatic compaction (input "trigger": "auto"; unreadable input counts as auto) it writes the stop marker
# ~/.crashlab-loop-stop and exits 0. Its stdout tells the summary to say so. From then on time-guard.sh blocks every
# tool call except tools/loop/handoff.sh, so the builder leaves its handoff and a fresh session continues from it.
# A manual /compact (the owner's own choice) writes nothing. The owner clears the marker: rm -f ~/.crashlab-loop-stop
# It never blocks the compaction itself: blocking it would leave a full context with no way to write the handoff.
python3 -I -c '
import json, os, sys, time
try:
    trigger = json.loads(sys.stdin.read()).get("trigger")
except Exception:
    trigger = None
if trigger == "manual":
    sys.exit(0)
path = os.path.join(os.path.expanduser("~"), ".crashlab-loop-stop")
with open(path, "a", encoding="utf-8") as f:
    f.write("stop %s compaction trigger=%s (compact-stop.sh, R218)\n"
            % (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), trigger))
print("P-01 R218: the context filled and this is an automatic compaction. The stop marker ~/.crashlab-loop-stop is "
      "set. After the compaction, write the handoff with tools/loop/handoff.sh and stop; do not continue the card. "
      "A fresh session continues from the handoff.")
'
rc=$?
[ "$rc" = 0 ] || echo "compact-stop.sh: could not write the stop marker (exit $rc)" >&2
exit 0
