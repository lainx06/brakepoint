#!/bin/bash
# T-04e plan, Q8's fact: are the checker's verdict files made here (checker/check.py matrix, as verify.sh step 2 runs
# it) byte-equal to each listed run's committed verdict folder? For each run of docs/verify-runs.txt: the checker's
# output into build/T-04e/here/<run>/, then every file in both compared byte for byte, and the files on one side
# only named (run 1 stopped at the names: the committed folders also hold console.txt, the checker's console
# output that T-04c saved, which the checker itself does not write).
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
  only_c=$(comm -23 <(echo "$a") <(echo "$b") | sed 's#^\./##' | tr '\n' ' ')
  only_h=$(comm -13 <(echo "$a") <(echo "$b") | sed 's#^\./##' | tr '\n' ' ')
  common=$(comm -12 <(echo "$a") <(echo "$b"))
  d=()
  while read -r f; do
    [ -n "$f" ] || continue
    cmp -s -- "$vdir/$f" "$H/$id/$f" || d+=("${f#./}")
  done <<< "$common"
  nc=$(echo "$common" | grep -c .)
  echo "$id: check.py exit $rc; $nc files in both, ${#d[@]} DIFFERENT${d:+: ${d[*]}}; committed only: ${only_c:-none}; here only: ${only_h:-none}"
  [ ${#d[@]} -ne 0 ] || [ -n "$only_h" ] || same=$((same + 1))
done < docs/verify-runs.txt
left=$(ls -A -- "$B/tmp" | wc -l)
echo "summary: $same of $n verdict folders: every file the checker wrote here is SAME as the committed one, and no file is here only; tmp files left: $left"
[ "$same" -eq "$n" ] && [ "$left" -eq 0 ]
