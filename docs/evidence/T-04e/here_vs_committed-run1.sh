#!/bin/bash
# T-04e plan, Q8's fact: are the checker's verdict files made here (checker/check.py matrix, as verify.sh step 2 runs
# it) byte-equal to each listed run's committed verdict folder? For each run of docs/verify-runs.txt: the checker's
# output into build/T-04e/here/<run>/, then every file name and every file's bytes compared with the committed folder.
# Python runs through a wrapper that adds -B (verify.sh's own, R152), so no bytecode is written into the checkout.
# Writes only under build/T-04e/ (its TMPDIR too, empty at the end). Prints no absolute path.
set -u
export LC_ALL=C
for v in $(compgen -e); do case $v in GIT_*) unset "$v" ;; esac; done   # digits included (R43)
ROOT=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel) || exit 2
cd -- "$ROOT" || exit 2
B=build/T-04e
H=$B/here
[ ! -e "$H" ] || rm -rf -- "${H:?}"
mkdir -p -- "$H/bin" "$B/tmp" || exit 2
[ -z "$(ls -A -- "$B/tmp")" ] || { echo "here: $B/tmp is not empty"; exit 2; }
export TMPDIR="$ROOT/$B/tmp"
printf '#!/bin/bash\nexec -a "$0" %s -B "$@"\n' "$(command -v python3)" > "$H/bin/python3" || exit 2
chmod +x -- "$H/bin/python3" || exit 2
echo "T-04e: the checker's verdict files made here vs the committed verdict folders"
echo "date_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ) head=$(git rev-parse HEAD) $(python3 --version 2>&1)"
n=0; same=0
while read -r run rows vdir rdir extra; do
  case $run in ''|'#'*) continue ;; esac
  id=${run##*/}; n=$((n + 1))
  "$ROOT/$H/bin/python3" -I -B checker/check.py matrix "$run" --rows "$rows" --out "$H/$id" > "$H/$id.check.txt" 2>&1 </dev/null
  rc=$?
  a=$(cd -- "$vdir" && find . -type f | sort)
  b=$( [ -d "$H/$id" ] && cd -- "$H/$id" && find . -type f | sort)
  if [ "$a" != "$b" ]; then
    echo "$id: check.py exit $rc; file names DIFFER: committed $(echo "$a" | wc -l), here $(echo "$b" | wc -l)"
    continue
  fi
  d=()
  while read -r f; do
    cmp -s -- "$vdir/$f" "$H/$id/$f" || d+=("${f#./}")
  done <<< "$a"
  if [ ${#d[@]} -eq 0 ]; then
    same=$((same + 1)); echo "$id: check.py exit $rc; $(echo "$a" | wc -l) files, every file SAME"
  else
    echo "$id: check.py exit $rc; $(echo "$a" | wc -l) files, ${#d[@]} DIFFERENT: ${d[*]}"
  fi
done < docs/verify-runs.txt
left=$(ls -A -- "$B/tmp" | wc -l)
echo "summary: $same of $n verdict folders SAME, every file; tmp files left: $left"
[ "$same" -eq "$n" ] && [ "$left" -eq 0 ]
