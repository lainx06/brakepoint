#!/bin/bash --norc
# throwaway, not product code (SP-02 close; plan section 7 item 4: "SP-01's spec_check.py run on it as data (its
# citations and banned words ...)"). Runs docs/evidence/SP-01/spec_check.py (unchanged) twice, both against git's tree
# at HEAD: (1) on docs/spec-v1.md as committed at HEAD, with --final (the file read must be HEAD's blob); (2) on the
# spec as it was before SP-02's section (the blob at 5b31e28, written to build/sp02/spec-before-sp02.md, a fixed scratch
# path). Then it compares the two runs' PATH-STALE failure lines (the indented lines under that check): every one that
# (1) has and (2) has not is printed, and their count is the last line, path_stale_new=<n>. PATH-STALE compares each
# cited line range at the spec's "Line references read at" commit (19158a18) with HEAD; its failures before the section
# are older than this card. Data, no verdict. Read only but for that one scratch file; no QEMU, no network, no AI.
# Usage (repository root): bash --norc docs/evidence/SP-02/spec_check_close.sh
set -u
[ -f docs/tasks/SP-02.md ] && [ -d .git ] || { echo "spec_check_close: run it from the repository root"; exit 2; }
before=build/sp02/spec-before-sp02.md
[ -e "$before" ] && { echo "spec_check_close: $before exists"; exit 2; }
echo "spec_check_close: script sha256 $(/usr/bin/sha256sum "$0" | /usr/bin/cut -d' ' -f1); HEAD $(/usr/bin/git rev-parse HEAD)"
echo "spec_check_close: docs/spec-v1.md sha256 $(/usr/bin/sha256sum docs/spec-v1.md | /usr/bin/cut -d' ' -f1); at HEAD $(/usr/bin/git cat-file blob HEAD:docs/spec-v1.md | /usr/bin/sha256sum | /usr/bin/cut -d' ' -f1)"
echo '$ python3 -I -B docs/evidence/SP-01/spec_check.py docs/spec-v1.md --rev HEAD --final'
/usr/bin/python3 -I -B docs/evidence/SP-01/spec_check.py docs/spec-v1.md --rev HEAD --final > build/sp02/spec-check-after.txt 2>&1 < /dev/null
rc_after=$?
/usr/bin/cat build/sp02/spec-check-after.txt
echo "(exit $rc_after)"
/usr/bin/git cat-file blob 5b31e28:docs/spec-v1.md > "$before"
echo "\$ git cat-file blob 5b31e28:docs/spec-v1.md > $before (sha256 $(/usr/bin/sha256sum "$before" | /usr/bin/cut -d' ' -f1))"
echo "\$ python3 -I -B docs/evidence/SP-01/spec_check.py $before --rev HEAD"
/usr/bin/python3 -I -B docs/evidence/SP-01/spec_check.py "$before" --rev HEAD > build/sp02/spec-check-before.txt 2>&1 < /dev/null
rc_before=$?
/usr/bin/grep -E '^(CHECK|spec_check)' build/sp02/spec-check-before.txt
echo "(exit $rc_before; only its CHECK and summary lines are printed here)"
stale() { /usr/bin/sed -n '/^CHECK PATH-STALE /,/^CHECK /p' "$1" | /usr/bin/grep '^  ' | /usr/bin/sort; }
stale build/sp02/spec-check-after.txt > build/sp02/spec-stale-after.txt
stale build/sp02/spec-check-before.txt > build/sp02/spec-stale-before.txt
echo "PATH-STALE failure lines: with the section $(/usr/bin/wc -l < build/sp02/spec-stale-after.txt), before it $(/usr/bin/wc -l < build/sp02/spec-stale-before.txt)"
new=$(/usr/bin/comm -23 build/sp02/spec-stale-after.txt build/sp02/spec-stale-before.txt)
[ -n "$new" ] && printf '%s\n' "$new" | /usr/bin/sed 's/^/new: /'
echo "path_stale_new=$(printf '%s' "$new" | /usr/bin/grep -c .)"
