#!/bin/bash
# SP-01 acceptance A1-A4 (docs/tasks/SP-01.md, "Acceptance"). A5 (the full suite) is run separately; its record is
# suite-close.txt. Run from the repository root in a plain shell (no sandbox-only variable is used):
#   bash docs/evidence/SP-01/acceptance.sh
# Prints every command with its output, then one verdict line per item, and exits 0 only when A1-A4 all PASS. This is a
# record of the card's close commit: a later card that edits a cited file or the spec may legitimately break it (R201).
set -u
for v in $(compgen -e | grep '^GIT_'); do unset "$v"; done    # the lab's guards refuse GIT_* (R43)
git=/usr/bin/git
spec=docs/spec-v1.md
check=docs/evidence/SP-01/spec_check.py
out=build/sp01/acceptance
mkdir -p -- "${out:?}"
rm -f -- "${out:?}"/*.txt
declare -A verdict

[ -s "$spec" ] && [ -s "$check" ] || { echo "acceptance: $spec or $check is missing or empty"; exit 2; }
echo "acceptance: HEAD=$($git rev-parse HEAD) spec sha256=$(sha256sum < "$spec" | cut -d' ' -f1)"

# A1: spec_check exits 0, and its red/green (a planted missing heading, a planted bad path) behaves
echo; echo "== A1: python3 -I -B $check $spec"
python3 -I -B "$check" "$spec" > "$out/a1.txt" 2>&1; rc=$?
grep -v '^  allowed line' "$out/a1.txt"; echo "== A1: exit=$rc"
echo; echo "== A1: bash docs/evidence/SP-01/redgreen.sh"
bash docs/evidence/SP-01/redgreen.sh > "$out/a1-redgreen.txt" 2>&1; rg=$?
grep -E '^redgreen: |^== ' "$out/a1-redgreen.txt"; echo "== A1 red/green: exit=$rg"
if [ "$rc" = 0 ] && grep -qx 'spec_check: PASS' "$out/a1.txt" && [ "$rg" = 0 ]; then verdict[A1]=PASS; else verdict[A1]=FAIL; fi

# A2: no pending ruling; every Ruling line names an R number; spec_check --final
echo; echo "== A2: grep -c 'Ruling: pending' $spec"
pending=$(grep -c 'Ruling: pending' "$spec"); echo "$pending"
echo "== A2: grep '^Ruling:' $spec | grep -vc '^Ruling: R[0-9][0-9]*: '"
total=$(grep -c '^Ruling:' "$spec")
nor=$(grep '^Ruling:' "$spec" | grep -vc '^Ruling: R[0-9][0-9]*: ')
echo "$nor (of $total Ruling lines)"
echo "== A2: Ruling lines by R number"
grep -o '^Ruling: R[0-9]*' "$spec" | sort | uniq -c
echo "== A2: python3 -I -B $check $spec --final"
python3 -I -B "$check" "$spec" --final > "$out/a2-final.txt" 2>&1; rf=$?
grep -E '^spec_check|^CHECK (BLOCK|FINAL) ' "$out/a2-final.txt"; echo "== A2 --final: exit=$rf"
echo "== A2 red: --final on stop 3's committed spec (4740b3e, 16 rulings pending) must FAIL"
$git show 4740b3e:docs/spec-v1.md > "$out/spec-stop3.md"
python3 -I -B "$check" "$out/spec-stop3.md" --final > "$out/a2-red.txt" 2>&1; rr=$?
grep -E '^CHECK FINAL ' "$out/a2-red.txt"; echo "== A2 red: exit=$rr (expected 1)"
if [ "$pending" = 0 ] && [ "$nor" = 0 ] && [ "$total" -gt 0 ] && [ "$rf" = 0 ] \
   && grep -q '^CHECK FINAL PASS spec_at_rev=same' "$out/a2-final.txt" \
   && [ "$rr" = 1 ] && grep -q '^CHECK FINAL FAIL' "$out/a2-red.txt"; then verdict[A2]=PASS; else verdict[A2]=FAIL; fi

# A3: every allowances.md row appears in section 6 (spec_check's ALLOW counts 21)
echo; echo "== A3: spec_check's ALLOW line (from A1's run)"
grep '^CHECK ALLOW ' "$out/a1.txt"
if grep -q '^CHECK ALLOW PASS allowances=21 mapped=21 ' "$out/a1.txt"; then verdict[A3]=PASS; else verdict[A3]=FAIL; fi

# A4: git status, and every builder commit of this card, list only the spec and paths under docs/evidence/SP-01/
echo; echo "== A4: git status --short"
st=$($git status --short); echo "${st:-(nothing)}"
bad_st=$(printf '%s\n' "$st" | sed '/^$/d' | awk '{print $NF}' | grep -v -e '^docs/spec-v1.md$' -e '^docs/evidence/SP-01/' | wc -l)
first=66e1d33          # the card's first builder commit, the plan (R250 read it at this commit)
echo "== A4: builder commits from $first to HEAD (every commit whose subject does not start with 'lead:')"
bad_c=0; n=0
for c in $($git rev-list --reverse "$first~1..HEAD"); do
  subj=$($git log -1 --format=%s "$c")
  case "$subj" in lead:*) continue ;; esac
  n=$((n + 1))
  echo "-- $($git log -1 --format=%h "$c") $subj"
  files=$($git show --name-only --format= "$c")
  printf '%s\n' "$files" | sed '/^$/d; s/^/   /'
  case "$subj" in SP-01*) ;; *) echo "   NOT an SP-01 commit"; bad_c=$((bad_c + 1)) ;; esac
  out_of=$(printf '%s\n' "$files" | sed '/^$/d' | grep -v -e '^docs/spec-v1.md$' -e '^docs/evidence/SP-01/' | wc -l)
  [ "$out_of" = 0 ] || { echo "   $out_of path(s) outside the spec and docs/evidence/SP-01/"; bad_c=$((bad_c + 1)); }
done
echo "== A4: builder commits=$n, status paths outside=$bad_st, commits with a problem=$bad_c"
echo "== A4 red: the same path filter on the lead's commit a847c96 must find 1 path outside (docs/tasks/SP-01.md)"
red=$($git show --name-only --format= a847c96 | sed '/^$/d' | grep -v -e '^docs/spec-v1.md$' -e '^docs/evidence/SP-01/')
echo "${red:-(none)}"
red_n=$(printf '%s\n' "$red" | sed '/^$/d' | wc -l)
if [ "$bad_st" = 0 ] && [ "$bad_c" = 0 ] && [ "$n" -ge 5 ] && [ "$red_n" = 1 ]; then verdict[A4]=PASS; else verdict[A4]=FAIL; fi

echo
all=PASS
for a in A1 A2 A3 A4; do echo "$a ${verdict[$a]}"; [ "${verdict[$a]}" = PASS ] || all=FAIL; done
echo "acceptance: $all (A1-A4; A5 is the suite record)"
[ "$all" = PASS ]
