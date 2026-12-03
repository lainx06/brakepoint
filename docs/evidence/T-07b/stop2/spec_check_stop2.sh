#!/bin/bash --norc
# throwaway, not product code (T-07b stop 2; NEXT 77 step 3: "SP-01's spec check as data"; SP-02's
# docs/evidence/SP-02/spec_check_close.sh, its form). Runs docs/evidence/SP-01/spec_check.py (unchanged) twice, both
# against git's tree at HEAD: (1) on docs/spec-v1.md as the file stands (before stop 2's commit: the working tree's
# file with the new section; spec_at_rev=differs, so no --final); (2) on docs/spec-v1.md as committed at HEAD, before
# the section (git's blob, written to build/t07b/stop2/sc/spec-before.md, a fixed scratch path). It prints run (1) in
# full and run (2)'s CHECK and summary lines, then the CHECK lines that differ between the two runs, then every
# PATH-STALE failure line (the indented lines under that check) that (1) has and (2) has not, their count last:
# path_stale_new=<n>. PATH-STALE compares each cited line range at the spec's "Line references read at" commit with
# HEAD; its failures before the section are older than this card. Data, no verdict. Read only but for its scratch
# folder, which it refuses to reuse; no QEMU, no network, no AI.
# Usage (repository root): bash --norc docs/evidence/T-07b/stop2/spec_check_stop2.sh
set -u
[ -f docs/tasks/T-07b.md ] && [ -d .git ] || { echo "spec_check_stop2: run it from the repository root"; exit 2; }
sc=build/t07b/stop2/sc
[ -e "$sc" ] && { echo "spec_check_stop2: $sc exists"; exit 2; }
/usr/bin/mkdir -p -- "$sc" || exit 2
echo "spec_check_stop2: script sha256 $(/usr/bin/sha256sum "$0" | /usr/bin/cut -d' ' -f1); HEAD $(/usr/bin/git rev-parse HEAD)"
echo "spec_check_stop2: docs/evidence/SP-01/spec_check.py sha256 $(/usr/bin/sha256sum docs/evidence/SP-01/spec_check.py | /usr/bin/cut -d' ' -f1); at HEAD $(/usr/bin/git cat-file blob HEAD:docs/evidence/SP-01/spec_check.py | /usr/bin/sha256sum | /usr/bin/cut -d' ' -f1)"
echo "spec_check_stop2: docs/spec-v1.md sha256 $(/usr/bin/sha256sum docs/spec-v1.md | /usr/bin/cut -d' ' -f1); at HEAD $(/usr/bin/git cat-file blob HEAD:docs/spec-v1.md | /usr/bin/sha256sum | /usr/bin/cut -d' ' -f1)"
echo '$ python3 -I -B docs/evidence/SP-01/spec_check.py docs/spec-v1.md --rev HEAD'
/usr/bin/python3 -I -B docs/evidence/SP-01/spec_check.py docs/spec-v1.md --rev HEAD > "$sc/after.txt" 2>&1 < /dev/null
rc_after=$?
/usr/bin/cat "$sc/after.txt"
echo "(exit $rc_after)"
/usr/bin/git cat-file blob HEAD:docs/spec-v1.md > "$sc/spec-before.md"
echo "\$ git cat-file blob HEAD:docs/spec-v1.md > $sc/spec-before.md (sha256 $(/usr/bin/sha256sum "$sc/spec-before.md" | /usr/bin/cut -d' ' -f1))"
echo "\$ python3 -I -B docs/evidence/SP-01/spec_check.py $sc/spec-before.md --rev HEAD"
/usr/bin/python3 -I -B docs/evidence/SP-01/spec_check.py "$sc/spec-before.md" --rev HEAD > "$sc/before.txt" 2>&1 < /dev/null
rc_before=$?
/usr/bin/grep -E '^(CHECK|spec_check)' "$sc/before.txt"
echo "(exit $rc_before; only its CHECK and summary lines are printed here)"
/usr/bin/grep '^CHECK ' "$sc/after.txt" > "$sc/check-after.txt"
/usr/bin/grep '^CHECK ' "$sc/before.txt" > "$sc/check-before.txt"
echo "CHECK lines that differ (< before the section, > with it):"
/usr/bin/diff "$sc/check-before.txt" "$sc/check-after.txt" | /usr/bin/grep '^[<>]'
stale() { /usr/bin/sed -n '/^CHECK PATH-STALE /,/^CHECK /p' "$1" | /usr/bin/grep '^  ' | /usr/bin/sort; }
stale "$sc/after.txt" > "$sc/stale-after.txt"
stale "$sc/before.txt" > "$sc/stale-before.txt"
echo "PATH-STALE failure lines: with the section $(/usr/bin/wc -l < "$sc/stale-after.txt"), before it $(/usr/bin/wc -l < "$sc/stale-before.txt")"
new=$(/usr/bin/comm -23 "$sc/stale-after.txt" "$sc/stale-before.txt")
[ -n "$new" ] && printf '%s\n' "$new" | /usr/bin/sed 's/^/new: /'
echo "path_stale_new=$(printf '%s' "$new" | /usr/bin/grep -c .)"
