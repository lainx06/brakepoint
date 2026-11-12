#!/bin/bash
# T-02 L2 (plan section 6.1): compare every file of two build/target/x86_64 folders by SHA-256.
# Before comparing: both folders exist, are non-empty, list the same file names, and every file is non-empty.
# Exit 0: every file identical; 1: at least one differs; 2: a precondition failed (nothing compared).
set -euo pipefail
a=${1:?usage: compare.sh DIR_A DIR_B}
b=${2:?usage: compare.sh DIR_A DIR_B}
[ -d "$a" ] && [ -d "$b" ] || { echo "missing folder"; exit 2; }
na=$(ls "$a" | wc -l)
nb=$(ls "$b" | wc -l)
[ "$na" -gt 0 ] || { echo "no files in $a"; exit 2; }
diff <(ls "$a") <(ls "$b") >/dev/null || { echo "the folders list different file names ($na vs $nb)"; exit 2; }
same=0
differ=0
printf '%-14s %9s %9s %-16s %-16s %s\n' file size_a size_b sha256_a sha256_b result
for f in $(ls "$a"); do
  sa=$(stat -c %s "$a/$f")
  sb=$(stat -c %s "$b/$f")
  [ "$sa" -gt 0 ] && [ "$sb" -gt 0 ] || { echo "empty file $f"; exit 2; }
  ha=$(sha256sum < "$a/$f" | cut -d' ' -f1)
  hb=$(sha256sum < "$b/$f" | cut -d' ' -f1)
  if [ "$ha" = "$hb" ]; then r=SAME; same=$((same + 1)); else r=DIFFER; differ=$((differ + 1)); fi
  printf '%-14s %9s %9s %-16s %-16s %s\n' "$f" "$sa" "$sb" "${ha:0:16}" "${hb:0:16}" "$r"
done
echo "files=$na same=$same differ=$differ"
[ "$differ" -eq 0 ]
