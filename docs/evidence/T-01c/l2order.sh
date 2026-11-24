#!/bin/bash
# T-01c R269 (NEXT 19 step 4): test_l2_patch's order check, shown failing once on a scratch Makefile with two of the L2
# patch's added lines swapped, then passing. Usage, from the repository root:
#   bash docs/evidence/T-01c/l2order.sh
# A clean clone of HEAD in build/t01c/l2order/clone (refused if build/t01c/l2order exists). The working copy's
# tests/host/test_l2_patch.py (the R269 form) is copied over the clone's; HEAD's form is kept beside it. Then:
#  1. the clone's Makefile with the adjacent L2 lines `PATHMAP        := ...` and `PATHMAP_RECORD := ...` swapped: the
#     R269 form must fail with "R269: L2 lines not in the patch's order", and HEAD's form passes (its line-set check
#     cannot see a swap), so the order check is what catches it;
#  2. the Makefile restored (git checkout -- Makefile): the R269 form passes.
# Each run: timeout 300 python3 -I -B -m unittest discover -v -s tests/host -t tests/host -p test_l2_patch.py
#   -k test_applies_forward_or_is_applied, in the clone. Nothing outside build/t01c/l2order/ is written.
set -u
self=$(cd "$(dirname "$0")" && pwd)/$(basename "$0")
root=$(cd "$(dirname "$0")/../../.." && pwd)
cd "$root" || exit 2
out=build/t01c/l2order
[ ! -e "$out" ] || { echo "refusing: $out exists"; exit 2; }
U=$(env | sed -n 's/^\(GIT_[A-Za-z0-9_]*\)=.*/-u \1/p' | tr '\n' ' ')
gitc() { env $U GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null /usr/bin/git "$@"; }
home() { sed -e "s#$HOME#~#g"; }
mkdir -p "$out" || exit 2
c=$out/clone
results=''
run() {   # run LABEL EXPECTED_EXIT
  ( cd "$c" && timeout 300 python3 -I -B -m unittest discover -v -s tests/host -t tests/host -p test_l2_patch.py \
      -k test_applies_forward_or_is_applied ) 2>&1 | home > "$out/$1.txt"
  local rc=${PIPESTATUS[0]}
  echo "## $1: exit=$rc (expected $2); $(grep -E '^Ran [0-9]+ tests? in' "$out/$1.txt" | tail -n 1); $(tail -n 1 "$out/$1.txt"); $(grep -o "R269: L2 lines not in the patch's order[^]]*" "$out/$1.txt" | head -n 1)"
  [ "$rc" = "$2" ] || results="$results $1"
}
{
  echo "# T-01c R269: test_l2_patch's order check on a swapped scratch Makefile, $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "## l2order.sh sha256 $(sha256sum "$self" | cut -d' ' -f1); python3: $(python3 --version 2>&1)"
  gitc clone -q --no-local . "$c" || { echo "clone=FAILED"; exit 2; }
  echo "## clone HEAD $(gitc -C "$c" rev-parse HEAD), git status --porcelain lines: $(gitc -C "$c" status --porcelain | wc -l)"
  gitc -C "$c" show HEAD:tests/host/test_l2_patch.py > "$out/test_l2_patch.head.py"
  cp tests/host/test_l2_patch.py "$out/test_l2_patch.r269.py"
  echo "## test_l2_patch.py: HEAD's $(sha256sum "$out/test_l2_patch.head.py" | cut -d' ' -f1), the R269 form $(sha256sum "$out/test_l2_patch.r269.py" | cut -d' ' -f1)"
  python3 -I -B -c '
import sys
p = sys.argv[1]
with open(p, encoding="utf-8") as f:
    lines = f.read().split("\n")
a = [i for i, l in enumerate(lines) if l.startswith("PATHMAP        := ")]
b = [i for i, l in enumerate(lines) if l.startswith("PATHMAP_RECORD := ")]
if not (len(a) == 1 and len(b) == 1 and b[0] == a[0] + 1):
    sys.exit("swap: expected two adjacent lines, found %s %s" % (a, b))
lines[a[0]], lines[b[0]] = lines[b[0]], lines[a[0]]
with open(p, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
' "$c/Makefile" || exit 2
  echo "## the swap (git diff -U0 -- Makefile in the clone):"
  gitc -C "$c" diff -U0 -- Makefile | grep -E '^[-+][^-+]' | sed -e 's/^/##   /'
  cp "$out/test_l2_patch.r269.py" "$c/tests/host/test_l2_patch.py"
  run swapped-r269 1
  cp "$out/test_l2_patch.head.py" "$c/tests/host/test_l2_patch.py"
  run swapped-head 0
  gitc -C "$c" checkout -q -- Makefile
  cp "$out/test_l2_patch.r269.py" "$c/tests/host/test_l2_patch.py"
  echo "## the Makefile restored: git status --porcelain in the clone: $(gitc -C "$c" status --porcelain | tr '\n' ' ')"
  run restored-r269 0
  if [ -z "$results" ]; then echo "l2order: 3 runs, each as expected"; else echo "l2order: NOT as expected:$results"; fi
} 2>&1 | home > "$out/l2order.txt"
cat "$out/l2order.txt"
