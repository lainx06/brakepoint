#!/bin/bash --norc
# throwaway, not product code (T-07b stop 2, NEXT 77 steps 3-4): makes stop 2's records in docs/evidence/T-07b/stop2/
# from the committed scripts beside it, each record holding its command line first and its exit status last:
#   a3-check.txt          a3_check.py --spec docs/spec-v1.md (the working tree's file, before the commit)
#   a3-seed.txt           a3_seed.py (planted copies under build/t07b/stop2/a3-seed/, refused if that folder exists)
#   quote-check.txt       quote_check.py --spec docs/spec-v1.md
#   quote-seed.txt        quote_check.py --spec docs/spec-v1.md --seed
#   spec-check-stop2.txt  spec_check_stop2.sh (SP-01's spec check as data; scratch build/t07b/stop2/sc/)
# It refuses to run when a record already exists or when its scratch folders exist, and it changes no tracked file.
# git, python3 and the tools by their absolute paths; no QEMU, no network, no AI.
# Usage (repository root): bash --norc docs/evidence/T-07b/stop2/records.sh
set -u
[ -f docs/tasks/T-07b.md ] && [ -d .git ] || { echo "records: run it from the repository root"; exit 2; }
d=docs/evidence/T-07b/stop2
for f in a3-check.txt a3-seed.txt quote-check.txt quote-seed.txt spec-check-stop2.txt; do
    [ -e "$d/$f" ] && { echo "records: $d/$f exists"; exit 2; }
done
for s in build/t07b/stop2/a3-seed build/t07b/stop2/sc; do
    [ -e "$s" ] && { echo "records: $s exists"; exit 2; }
done
run() {   # run <record> <command words...>: the command line, its output (stdout and stderr), its exit status
    local out=$1; shift
    { printf '$'; printf ' %s' "$@"; printf '\n'; } > "$d/$out"
    "$@" >> "$d/$out" 2>&1 < /dev/null
    local rc=$?
    echo "(exit $rc)" >> "$d/$out"
    echo "records: $out exit $rc"
}
P=/usr/bin/python3
run a3-check.txt "$P" -I -B "$d/a3_check.py" --spec docs/spec-v1.md
run a3-seed.txt "$P" -I -B "$d/a3_seed.py"
run quote-check.txt "$P" -I -B "$d/quote_check.py" --spec docs/spec-v1.md
run quote-seed.txt "$P" -I -B "$d/quote_check.py" --spec docs/spec-v1.md --seed
run spec-check-stop2.txt /bin/bash --norc "$d/spec_check_stop2.sh"
/usr/bin/sha256sum docs/spec-v1.md "$d"/*.py "$d"/*.sh "$d"/*.txt
