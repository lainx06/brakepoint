#!/bin/bash --norc
# T-11 stop 4 trial b: the placements stop-4.md proposes in place of the planned ones that trial.sh found failing or
# moving cited lines, made in one throwaway clone under build/t11/trial4b/ (the working tree is not changed), then the
# host suite there. Usage (repository root, a shell without the SDP), after trial.sh:
#   env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" bash --norc docs/evidence/T-11/stop-4/trial-b.sh
# The changes (committed in the clone, so the build-chain tests' scratch trees, which copy committed files, see them):
#   C1b target/tests/fixtures2d-long/d-long.scn (a folder of its own in place of fixtures2d/): d-aisle.scn with its name
#       line `name=d-long` and `ticks_total=60000`.
#   C3  target/tests/steer_probe.c, mono_ns.c and contract_probe.c, each a placeholder main returning 0 (as trial.sh).
#   C4b the doc changes of patch_4b_docs.txt: patch_4_docs.txt's, except the 16384-byte sentence after the opening
#       paragraph of scenario-format.md's "Keys new in v5" (not after line 15), isolation.md's guarded-devices bullet
#       changed on its one line, and the policy's T-11 part described in a short section at isolation.md's end. Made
#       by patch_4_docs.py (the committed file, copied unchanged with patch_4b_docs.txt as its patch_4_docs.txt into
#       build/t11/trial4b/tool/, since the script reads the data file beside it).
#   The policy is not changed (C2's placement waits for the lead's ruling: stop-4.md Q-S4-2).
# Clone "alt" runs the host suite as make host-test runs it (tests/host, then each docs/evidence/*/tools folder, each by
# `python3 -I tests/host/run.py`, every folder run even after a failure); each module with a FAIL or ERROR is then run
# by itself in clone "none" (HEAD with an empty commit: the control). Environment: PATH, HOME and TMPDIR only. Writes
# build/t11/stop4-trial-b.txt (the repository's path written <repo>, TMPDIR's value <tmpdir>, replaced as data by
# Python) and its .raw; refuses to run if either or build/t11/trial4b exists.
set -u
[ -f docs/tasks/T-11.md ] && [ -d .git ] || { echo "trial-b: run it from the repository root" >&2; exit 2; }
[ -n "${TMPDIR:-}" ] && [ -d "$TMPDIR" ] || { echo "trial-b: TMPDIR is not a folder" >&2; exit 2; }
S=docs/evidence/T-11/stop-4
OUT=build/t11/stop4-trial-b.txt
W=build/t11/trial4b
for x in "$OUT" "$OUT.raw" "$W"; do
  [ -e "$x" ] && { echo "trial-b: exists already: $x" >&2; exit 2; }
done
for x in patch_4_docs.py patch_4b_docs.txt; do
  [ -s "$S/$x" ] || { echo "trial-b: missing $S/$x" >&2; exit 2; }
done
REPO=$(pwd)
UT="python3 -I -B -W ignore::ResourceWarning -m unittest discover -v"
ci() {   # commit everything in clone $1 with message $2 (a throwaway clone; never pushed)
  git -C "$W/$1" add -A && git -C "$W/$1" -c user.name=trial -c user.email=trial@invalid commit -q --allow-empty -m "$2"
}
make_clone() {   # clone $1 at HEAD, then the changes named in $2.. ; commit
  local c=$1
  shift
  git clone -q --no-hardlinks "$REPO" "$W/$c" || return 1
  for ch in "$@"; do
    case "$ch" in
      c1b) mkdir "$W/$c/target/tests/fixtures2d-long" &&
           sed -e 's/^name=d-aisle$/name=d-long/' -e 's/^ticks_total=3000$/ticks_total=60000/' \
             "$W/$c/target/tests/fixtures2d/d-aisle.scn" > "$W/$c/target/tests/fixtures2d-long/d-long.scn" ;;
      c3) for p in steer_probe mono_ns contract_probe; do
            printf '%s\n' "/* T-11 stop 4 trial: a placeholder for the plan's $p */" "int main(void)" "{" \
              "    return 0;" "}" > "$W/$c/target/tests/$p.c"
          done ;;
      c4b) python3 -I -B "$W/tool/patch_4_docs.py" "$W/$c" || return 1 ;;
    esac
  done
  ci "$c" "trial-b: $*"
}
{
  echo "T-11 stop 4 trial b, $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "HEAD $(git rev-parse HEAD) branch $(git branch --show-current)"
  mkdir -p "$W/tool"
  cp "$S/patch_4_docs.py" "$W/tool/patch_4_docs.py"
  cp "$S/patch_4b_docs.txt" "$W/tool/patch_4_docs.txt"
  echo "\$ sha256sum $S/trial-b.sh $S/patch_4_docs.py $S/patch_4b_docs.txt $W/tool/*"
  sha256sum "$S/trial-b.sh" "$S/patch_4_docs.py" "$S/patch_4b_docs.txt" "$W"/tool/*
  echo "python3: $(python3 --version 2>&1); make: $(make --version | head -1); gcc: $(gcc --version | head -1)"
  echo
  echo "=== clone alt (C1b C3 C4b)"
  make_clone alt c1b c3 c4b
  echo "exit=$?"
  echo "\$ git -C $W/alt diff --stat HEAD~1 HEAD"
  git -C "$W/alt" diff --stat HEAD~1 HEAD
  echo "\$ git -C $W/alt diff -U0 HEAD~1 HEAD -- docs/isolation.md docs/scenario-format.md"
  git -C "$W/alt" diff -U0 HEAD~1 HEAD -- docs/isolation.md docs/scenario-format.md
  echo
  for d in tests/host docs/evidence/*/tools; do
    [ -d "$W/alt/$d" ] || continue
    lab=host-test
    [ "$d" = tests/host ] || lab="host-test ($d)"
    o="$W/alt-$(echo "$d" | tr / _).txt"
    ( cd "$W/alt" && timeout 3000 python3 -I tests/host/run.py "$d" "$lab" > "$REPO/$o" 2>&1 )
    echo "folder $d exit=$? $(tail -n 1 "$o")"
  done
  echo
  echo "=== the FAIL and ERROR lines of clone alt"
  grep -hE '^(FAIL|ERROR): ' "$W"/alt-*.txt
  echo
  mods=$(grep -hE '^(FAIL|ERROR): ' "$W"/alt-*.txt | sed -E 's/^[A-Z]+: \S+ \(([^.)]+)[.)].*/\1/' | sort -u)
  echo "modules: $(echo $mods)"
  if [ -n "$mods" ]; then
    make_clone none
    echo "clone none exit=$?"
    for m in $mods; do
      f=$(cd "$W/alt" && ls tests/host/"$m".py docs/evidence/*/tools/"$m".py 2>/dev/null | head -1)
      [ -n "$f" ] || { echo "module $m: its file was not found"; continue; }
      dir=$(dirname "$f")
      for c in none alt; do
        ( cd "$W/$c" && timeout 1200 $UT -s "$dir" -t "$dir" -p "$m.py" > "$REPO/$W/one-$c-$m.txt" 2>&1 )
        rc=$?
        echo "module $m in $c: exit=$rc $(grep -E '^(Ran|OK|FAILED)' "$W/one-$c-$m.txt" | tr '\n' ' ')"
        grep -hE '^AssertionError: |^[A-Za-z]+Error: ' "$W/one-$c-$m.txt" | cut -c1-240 | sed 's/^/    /' | head -6
      done
    done
  fi
} > "$OUT.raw" 2>&1
R='import os, sys; t = open(sys.argv[1], encoding="utf-8").read()
t = t.replace(os.getcwd() + "/", "<repo>/").replace(os.getcwd(), "<repo>").replace(os.environ["TMPDIR"], "<tmpdir>")
open(sys.argv[2], "w", encoding="utf-8").write(t)'
python3 -I -B -c "$R" "$OUT.raw" "$OUT"
echo "trial-b: done; see $OUT"
