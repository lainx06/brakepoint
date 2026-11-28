#!/bin/bash
# docs/evidence/S-02/q1c/run4-pre.sh: S-02 NEXT 44 (R306), the checks before the full suite's run 4 for the stop note
# (docs/evidence/S-02/stop-q1c.md section 6), after the owner turned EXPO off. Run from the repository root:
#   bash docs/evidence/S-02/q1c/run4-pre.sh > docs/evidence/S-02/q1c/run4-pre.txt
# It reads WSL's boot time, free disk and memory, git's HEAD and status, the untracked S-02 files, their hash list from
# before run 3 (build/s02/q1c2r3-files.sha256), run 3's command lines (suite-q1c2-run3.txt) and run 4's
# (build/s02/suite-run4.sh). It writes its standard output and two scratch files under build/s02/q1c/ (cmd-run3.txt,
# cmd-run4.txt), nothing else. Every git call runs with an environment built for it (env -i, R282); the home folder
# is never printed.
set -uo pipefail
[ -f docs/tasks/S-02.md ] && [ -d .git ] || { echo "run4-pre: run it from the repository root" >&2; exit 1; }
root=$(pwd -P)
E=docs/evidence/S-02
L3=build/s02/q1c2r3-files.sha256
R3=$E/suite-q1c2-run3.txt
R4=build/s02/suite-run4.sh
Q=build/s02/q1c
SELF=$E/q1c/run4-pre.txt
for f in "$L3" "$R3" "$R4"; do
  [ -s "$f" ] || { echo "run4-pre: missing or empty: $f" >&2; exit 1; }
done
g() { env -i PATH=/usr/bin:/bin LC_ALL=C git -C "$root" "$@" < /dev/null; }
sha() { sha256sum < "$1" | cut -c1-64; }

echo "# S-02 NEXT 44 (R306): checks before the full suite's run 4 for $E/stop-q1c.md, written by $E/q1c/run4-pre.sh" \
     "(sha256 $(sha "$E/q1c/run4-pre.sh")) at $(date -u +%Y-%m-%dT%H:%M:%SZ); every command read-only but its two" \
     "scratch files under $Q/"

echo "## 1. WSL's boot, free disk and memory"
echo "\$ uptime -s; cut -d' ' -f1 /proc/uptime; date -u -d \"@\$(( \$(date +%s) - <uptime seconds> ))\""
echo "  $(uptime -s) (local time, $(date +%Z))"
up=$(cut -d' ' -f1 /proc/uptime)
echo "  $up s since boot"
echo "  boot at $(date -u -d "@$(( $(date +%s) - ${up%.*} ))" +%Y-%m-%dT%H:%M:%SZ) (UTC, to the second)"
echo "\$ df -h --output=size,used,avail,pcent .; free -g"
df -h --output=size,used,avail,pcent . | sed 's/^/  /'
free -g | sed 's/^/  /'

echo "## 2. git"
echo "\$ git log -1 --format='%h %s'"
g log -1 --format='%h %s' | sed 's/^/  /'
echo "\$ git status --porcelain=v1 --untracked-files=all (this record itself, $SELF, is being written)"
st=$(g status --porcelain=v1 --untracked-files=all)
printf '%s\n' "$st" | sed 's/^/  /'
nt=$(printf '%s\n' "$st" | grep -c -v -E '^\?\? ' || true)
nu=$(printf '%s\n' "$st" | grep -c -E "^\?\? $E/" || true)
echo "  $nt lines for tracked files (changed, staged or deleted); $nu untracked files under $E/"

echo "## 3. Run 3's hash list ($L3, made before run 3) checked now"
echo "\$ sha256sum -c $L3"
chk=$(sha256sum -c "$L3" 2>&1)
rc=$?
printf '%s\n' "$chk" | sed 's/^/  /'
echo "  rc=$rc"
nok=$(printf '%s\n' "$chk" | grep -c -E ': OK$' || true)
nbad=$(printf '%s\n' "$chk" | grep -E ': FAILED' | grep -c -v -x -F "$E/stop-q1c.md: FAILED" || true)
nlist=$(wc -l < "$L3")
echo "  $nlist files listed; $nok OK; $nbad files FAILED other than $E/stop-q1c.md (which run 3 and its ruling were" \
     "added to after run 3, and R306 and run 4 now)"
if [ "$nok" = $((nlist - 1)) ] && [ "$nbad" = 0 ]; then
  echo "  run3-list-others=UNCHANGED"
else
  echo "  run3-list-others=CHANGED"
fi

echo "## 4. SHA-256 of every untracked file under $E/ but this record (run 4's hash list adds this record)"
echo "\$ git ls-files --others --exclude-standard -- $E | (all but $SELF) | sha256sum each"
n=0
while IFS= read -r f; do
  [ "$f" = "$SELF" ] && continue
  sha256sum -- "$f" | sed 's/^/  /'
  n=$((n + 1))
done < <(g ls-files --others --exclude-standard -- "$E" | LC_ALL=C sort)
echo "  $n files"

echo "## 5. Run 3's and run 4's command lines (R223: a repeat run with one variable changed, here EXPO)"
sed -n 's/^# commands: \(.*\) (renamed .*$/\1/p' "$R3" > "$Q/cmd-run3.txt"
awk '/^timeout /{printf "%s%s", sep, $0; sep="; "} END{print ""}' "$R4" > "$Q/cmd-run4.txt"
echo "\$ sed -n 's/^# commands: \\(.*\\) (renamed .*\$/\\1/p' $R3 > $Q/cmd-run3.txt"
echo "\$ awk '/^timeout /{printf \"%s%s\", sep, \$0; sep=\"; \"} END{print \"\"}' $R4 > $Q/cmd-run4.txt"
for f in "$Q/cmd-run3.txt" "$Q/cmd-run4.txt"; do
  echo "  $f: $(wc -l < "$f") line, $(wc -c < "$f") bytes: $(cat -- "$f")"
done
if [ "$(wc -l < "$Q/cmd-run3.txt")" != 1 ] || [ "$(wc -c < "$Q/cmd-run3.txt")" -lt 100 ] \
   || [ "$(wc -l < "$Q/cmd-run4.txt")" != 1 ] || [ "$(wc -c < "$Q/cmd-run4.txt")" -lt 100 ]; then
  echo "  cmd-lines=NOT-READ (a file is not one line of 100 bytes or more)"
else
  echo "\$ git diff --no-index --word-diff -- $Q/cmd-run3.txt $Q/cmd-run4.txt"
  d=$(g diff --no-index --word-diff -- "$Q/cmd-run3.txt" "$Q/cmd-run4.txt")
  rc=$?
  printf '%s\n' "$d" | sed '/^$/d; s/^/  /'
  echo "  diff exit=$rc"
  if [ "$rc" = 0 ] && [ -z "$d" ]; then echo "  cmd-lines=SAME"; else echo "  cmd-lines=DIFFER"; fi
fi
