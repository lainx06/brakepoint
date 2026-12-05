#!/bin/bash --norc
# T-11 stop 4 trial (NEXT 98 item 3; R368's lesson: before changing a pinned file, list every test that pins it): the
# plan's step-4 changes to files other tests read, made in throwaway clones under build/t11/trial4/ (the working tree is
# not changed), then the host suite there. Usage (repository root, a shell without the SDP):
#   env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" bash --norc docs/evidence/T-11/stop-4/trial.sh
# The changes (each committed in its clone, so the build-chain tests' scratch trees, which copy committed files,
# see it):
#   C1  target/tests/fixtures2d/d-long.scn (plan Q-P6, R366 item 4): d-aisle.scn with its name line `name=d-long` and
#       `ticks_total=60000`; d-aisle has no fault key.
#   C2  the plan's T-11 policy part appended to target/secpol/lab-policy.txt (plan Q-P4, R366 item 11): a blank line,
#       a comment line, `allow_attach default { /dev/sim/scan };`.
#   C3  target/tests/steer_probe.c, mono_ns.c and contract_probe.c (plan Q-P6, Q-P7, R366 item 7), each a placeholder
#       main returning 0 in place of the program the plan describes (their names and folder are what the tests see).
#   C4  the plan's doc changes, made by docs/evidence/T-11/stop-4/patch_4_docs.py from patch_4_docs.txt
#       (scenario-format.md, trace-format.md, isolation.md).
# Clone "all" has C1-C4 and runs the host suite as make host-test runs it (tests/host, then each
# docs/evidence/*/tools folder, each by `python3 -I tests/host/run.py`, every folder run even after a failure). Each
# module with a FAIL or ERROR there is then run by itself in clone "none" (HEAD with an empty commit: the control) and
# in clones "c1" .. "c4" (one change each). Environment: PATH, HOME and TMPDIR only. Writes build/t11/stop4-trial.txt
# (the repository's path written <repo>, TMPDIR's value <tmpdir>, replaced as data by Python) and its .raw; refuses to
# run if either or build/t11/trial4 exists.
set -u
[ -f docs/tasks/T-11.md ] && [ -d .git ] || { echo "trial: run it from the repository root" >&2; exit 2; }
[ -n "${TMPDIR:-}" ] && [ -d "$TMPDIR" ] || { echo "trial: TMPDIR is not a folder" >&2; exit 2; }
S=docs/evidence/T-11/stop-4
OUT=build/t11/stop4-trial.txt
W=build/t11/trial4
for x in "$OUT" "$OUT.raw" "$W"; do
  [ -e "$x" ] && { echo "trial: exists already: $x" >&2; exit 2; }
done
for x in patch_4_docs.py patch_4_docs.txt; do
  [ -s "$S/$x" ] || { echo "trial: missing $S/$x" >&2; exit 2; }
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
      c1) sed -e 's/^name=d-aisle$/name=d-long/' -e 's/^ticks_total=3000$/ticks_total=60000/' \
            "$W/$c/target/tests/fixtures2d/d-aisle.scn" > "$W/$c/target/tests/fixtures2d/d-long.scn" ;;
      c2) printf '%s\n' "" "# T-11 (R365 item 6, R366 item 11): simd attaches /dev/sim/scan in a contract-5 2D run." \
            "allow_attach default { /dev/sim/scan };" >> "$W/$c/target/secpol/lab-policy.txt" ;;
      c3) for p in steer_probe mono_ns contract_probe; do
            printf '%s\n' "/* T-11 stop 4 trial: a placeholder for the plan's $p */" "int main(void)" "{" \
              "    return 0;" "}" > "$W/$c/target/tests/$p.c"
          done ;;
      c4) python3 -I -B "$S/patch_4_docs.py" "$W/$c" || return 1 ;;
    esac
  done
  ci "$c" "trial: $*"
}
{
  echo "T-11 stop 4 trial, $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "HEAD $(git rev-parse HEAD) branch $(git branch --show-current)"
  echo "\$ sha256sum $S/trial.sh $S/patch_4_docs.py $S/patch_4_docs.txt"
  sha256sum "$S/trial.sh" "$S/patch_4_docs.py" "$S/patch_4_docs.txt"
  echo "python3: $(python3 --version 2>&1); make: $(make --version | head -1); gcc: $(gcc --version | head -1)"
  mkdir -p "$W"
  echo
  echo "=== clone all (C1 C2 C3 C4)"
  make_clone all c1 c2 c3 c4
  echo "exit=$?"
  echo "\$ git -C $W/all diff --stat HEAD~1 HEAD"
  git -C "$W/all" diff --stat HEAD~1 HEAD
  echo "\$ tail -n 3 target/secpol/lab-policy.txt; diff d-aisle.scn d-long.scn"
  tail -n 3 "$W/all/target/secpol/lab-policy.txt"
  diff "$W/all/target/tests/fixtures2d/d-aisle.scn" "$W/all/target/tests/fixtures2d/d-long.scn"
  echo
  for d in tests/host docs/evidence/*/tools; do
    [ -d "$W/all/$d" ] || continue
    lab=host-test
    [ "$d" = tests/host ] || lab="host-test ($d)"
    o="$W/all-$(echo "$d" | tr / _).txt"
    ( cd "$W/all" && timeout 3000 python3 -I tests/host/run.py "$d" "$lab" > "$REPO/$o" 2>&1 )
    echo "folder $d exit=$? $(tail -n 1 "$o")"
  done
  echo
  echo "=== the FAIL and ERROR lines of clone all"
  grep -hE '^(FAIL|ERROR): ' "$W"/all-*.txt
  echo
  echo "=== each failing module by itself: none (control), c1, c2, c3, c4"
  mods=$(grep -hE '^(FAIL|ERROR): ' "$W"/all-*.txt | sed -E 's/^[A-Z]+: \S+ \(([^.)]+)[.)].*/\1/' | sort -u)
  echo "modules: $(echo $mods)"
  if [ -n "$mods" ]; then
    for c in none c1 c2 c3 c4; do
      if [ "$c" = none ]; then make_clone none; else make_clone "$c" "$c"; fi
      echo "clone $c exit=$?"
    done
    for m in $mods; do
      f=$(cd "$W/all" && ls tests/host/"$m".py docs/evidence/*/tools/"$m".py 2>/dev/null | head -1)
      [ -n "$f" ] || { echo "module $m: its file was not found"; continue; }
      dir=$(dirname "$f")
      for c in none c1 c2 c3 c4; do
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
echo "trial: done; see $OUT"
