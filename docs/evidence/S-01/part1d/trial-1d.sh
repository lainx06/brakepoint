#!/bin/bash
# docs/evidence/S-01/part1d/trial-1d.sh (P-01 item 5): the sandbox trial of s01-rr-1d.sh. Dry runs only (S01_DRYRUN=1
# prints the QEMU, qemu-img and gdb lines and creates nothing); no QEMU starts. From the repository root:
#   bash docs/evidence/S-01/part1d/trial-1d.sh > build/p01/trial-1d.txt
# Sections: 1 hashes; 2 dry runs of the new steps and two refusals; 3 the new QEMU lines word by word against part 1c's
# committed Snautoq, Qnautoq and G-Snautoq lines (folder names mapped); 4 the run-block check of the owner block.
set -uo pipefail
cd "$(git rev-parse --show-toplevel)" || exit 1
P1D=docs/evidence/S-01/part1d
P1C=docs/evidence/S-01/part1c
B=build/p01/trial-1d-bin            # the dry run's BIN: the two scripts, as they would sit in ~/s01-scratch/bin
mkdir -p "$B"
cp -- "$P1D/s01-rr-1d.sh" docs/evidence/S-01/scratch-copies/s01-1b.py "$B/"
scrub() { sed -e "s#${HOME}#~#g"; }
nogit() { env $(compgen -e | grep '^GIT_' | sed 's/^/-u /') "$@"; }   # the script refuses GIT_* (R43)
dry() { nogit S01_DRYRUN=1 S01_BIN="$B" timeout 600 bash "$B/s01-rr-1d.sh" "$@" </dev/null 2>&1 | scrub; }
words() { sed 's/^qemu: *//' | tr ' ' '\n'; }

echo "## 1. hashes"
sha256sum "$P1D/s01-rr-1d.sh" docs/evidence/S-01/scratch-copies/s01-rr-1c.sh docs/evidence/S-01/scratch-copies/s01-1b.py
echo
echo "## 2. dry runs"
for st in "Sn2q" "Qn2q" "G Sn2q" "compare Sn2q Qn2q" "decode Sn2q" "health Sn2q" "G Snautoq" "Snautoq"; do
  echo "### $st"
  # shellcheck disable=SC2086
  dry $st; echo "[exit ${PIPESTATUS[0]}]"
done
echo
echo "## 3. the QEMU lines against part 1c's (Snautoq -> Sn2q, Qnautoq -> Qn2q; only the shift may differ)"
for pair in "Sn2q Snautoq" "Qn2q Qnautoq" "G Sn2q:G-Snautoq"; do
  new=${pair%% *}; old=${pair##* }
  case $pair in
    "G Sn2q:G-Snautoq") new="G Sn2q"; old=G-Snautoq; oldline=$(sed -n 's/^target remote | exec env TMPDIR=[^ ]* //p' "$P1C/$old/cmds.gdb.txt") ;;
    *) oldline=$(head -n 1 "$P1C/$old/command.txt") ;;
  esac
  [ -n "$oldline" ] || { echo "$pair: INCONCLUSIVE (no committed line found)"; continue; }
  newline=$(dry $new | grep '^qemu:')
  [ -n "$newline" ] || { echo "$pair: INCONCLUSIVE (the dry run printed no qemu line)"; continue; }
  echo "### $new against $old"
  diff <(printf '%s\n' "$newline" | words) \
       <(printf '%s\n' "$oldline" | sed -e 's/Snautoq/Sn2q/g' -e 's/Qnautoq/Qn2q/g' | words)
  echo "[diff exit $?: 1 with only the shift line differing is the expected result]"
done
echo
echo "## 4. run-block's check of the owner block (a scratch APPROVED.txt listing it; --check-only runs nothing)"
M=build/p01/trial-1d-mirror
mkdir -p "$M/_lead"
[ -e "$M/MIRROR_COMMIT.txt" ] || echo "trial" > "$M/MIRROR_COMMIT.txt"
for blk in "$P1D/block-1d.sh" "$P1D/refuse-1b-block.sh"; do
  [ -f "$blk" ] || continue
  sha256sum "$blk" | sed "s#  .*#  $(basename "$blk")#" > "$M/_lead/APPROVED.txt"
  echo "### $(basename "$blk") (listed)"
  bash tools/loop/run-block.sh --mirror "$PWD/$M" --check-only "$blk" 2>&1 | scrub
  echo "[exit ${PIPESTATUS[0]}]"
done
