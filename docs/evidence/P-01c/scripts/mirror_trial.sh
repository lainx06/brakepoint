#!/bin/bash
# P-01c owner step O2 (A4; scope 5, R246): handoff.sh's link(2) publish on the real mirror's file system. Run from the
# repository root, outside the sandbox, in the Ubuntu terminal app (no GIT_* variables). It makes a sibling folder of
# the mirror on the same drive (<mirror>-p01c-trial; refused if it exists), so the real _lead/ and _handoff/ are never
# touched; runs four checks there with handoff.sh --mirror ... --no-sync on a committed file; removes that folder; and
# prints one line per check. No path is printed (A5: the mirror's path is never written in a committed file).
#   O2-1 a first hand-off publishes (link(2) works there)
#   O2-2 the same name again is refused, the first copy unchanged (SHA-256 before and after)
#   O2-3 two concurrent hand-offs of one name, 5 trials: one wins, one is refused, each time
#   O2-4 a writer that writes into the hand-off's name when its hidden snapshot appears: the hand-off is refused and
#        the name keeps the writer's text (C5's check on the real file system), 5 trials
# Usage: bash docs/evidence/P-01c/scripts/mirror_trial.sh 2>&1 | tee docs/evidence/P-01c/mirror-owner.txt
set -u
H=tools/loop/handoff.sh
SRC=docs/evidence/P-01c/plan.md
[ -f "$H" ] && [ -f "$SRC" ] || { echo "O2: run me from the repository root"; exit 2; }
! env | grep -q '^GIT_' || { echo "O2: a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; exit 2; }
m=$(sed -n 's/^mirror=//p' "$HOME/.crashlab-loop.conf" 2>/dev/null | tail -n 1)
m=${m%/}
[ -n "$m" ] && [ -d "$m" ] || { echo "O2: no mirror folder named in ~/.crashlab-loop.conf"; exit 2; }
t=$m-p01c-trial
[ ! -e "$t" ] || { echo "O2: <mirror>-p01c-trial exists already: refused (look at it, then remove it)"; exit 2; }
mkdir -- "$t" && echo "x y" > "$t/MIRROR_COMMIT.txt" || { echo "O2: cannot make <mirror>-p01c-trial"; exit 1; }
hd=$t/_handoff
show() { sed -e "s#${t}#<trial>#g" -e "s#${HOME}#~#g"; }
echo "O2: $(date -u +%Y-%m-%dT%H:%M:%SZ) HEAD $(git log -1 --format=%h) handoff.sh sha256 $(sha256sum "$H" | cut -d' ' -f1)"
echo "O2: file system of <trial>: $(findmnt -n -o FSTYPE -T "$t"); kernel $(uname -r)"
pass=0; fail=0
verdict() { if [ "$1" = PASS ]; then pass=$((pass + 1)); else fail=$((fail + 1)); fi; echo "$2: $1 ($3)"; }

out=$(bash "$H" --mirror "$t" --no-sync --as o2-first.md "$SRC" 2>&1); rc=$?
echo "$out" | show
if [ "$rc" = 0 ] && [ -f "$hd/P-01c-o2-first.md" ]; then verdict PASS O2-1 "exit 0, the copy is there"
else verdict FAIL O2-1 "exit $rc"; fi
before=$(sha256sum "$hd/P-01c-o2-first.md" 2>/dev/null | cut -d' ' -f1)

out=$(bash "$H" --mirror "$t" --no-sync --as o2-first.md "$SRC" 2>&1); rc=$?
echo "$out" | show
after=$(sha256sum "$hd/P-01c-o2-first.md" 2>/dev/null | cut -d' ' -f1)
if [ "$rc" = 2 ] && [ -n "$before" ] && [ "$before" = "$after" ]; then
  verdict PASS O2-2 "exit 2, sha256 before $before after $after"
else verdict FAIL O2-2 "exit $rc, sha256 before ${before:-none} after ${after:-none}"; fi

bad=0
for k in 1 2 3 4 5; do
  bash "$H" --mirror "$t" --no-sync --as "o2-race-$k.md" "$SRC" > /dev/null 2>&1 & p1=$!
  bash "$H" --mirror "$t" --no-sync --as "o2-race-$k.md" "$SRC" > /dev/null 2>&1 & p2=$!
  wait "$p1"; r1=$?; wait "$p2"; r2=$?
  codes=$(printf '%s\n%s\n' "$r1" "$r2" | sort | tr '\n' ' ')
  echo "O2-3 trial $k: exit codes $codes"
  [ "$codes" = "0 2 " ] || bad=$((bad + 1))
done
if [ "$bad" = 0 ]; then verdict PASS O2-3 "5 of 5 trials: one copy, one refusal"; else verdict FAIL O2-3 "$bad of 5 trials wrong"; fi

kept=0; late=0; bad=0
for k in 1 2 3 4 5; do
  name=P-01c-o2-writer-$k.md
  timeout 60 python3 -I -c '
import os, sys, time
d, name = sys.argv[1], sys.argv[2]
end = time.monotonic() + 30
while time.monotonic() < end:
    try:
        names = os.listdir(d)
    except FileNotFoundError:
        names = []
    if any(n.startswith("." + name + ".") for n in names):
        with open(os.path.join(d, name), "wb") as f:
            f.write(b"EXISTING_CONTENT\n")
        print("wrote")
        sys.exit(0)
    time.sleep(0.001)
print("never saw a hidden file")
sys.exit(1)' "$hd" "$name" > "$t/writer-$k.txt" 2>&1 & wp=$!
  bash "$H" --mirror "$t" --no-sync --as "o2-writer-$k.md" "$SRC" > "$t/handoff-$k.txt" 2>&1; rc=$?
  wait "$wp"
  w=$(cat "$t/writer-$k.txt")
  if [ "$(cat "$hd/$name" 2>/dev/null)" = EXISTING_CONTENT ]; then has=yes; else has=no; fi
  echo "O2-4 trial $k: writer: $w; hand-off exit $rc; the name holds the writer's text: $has"
  if [ "$w" = wrote ] && [ "$has" = no ]; then bad=$((bad + 1))
  elif [ "$w" = wrote ] && [ "$rc" = 2 ]; then kept=$((kept + 1))
  else late=$((late + 1)); fi
done
if [ "$bad" = 0 ] && [ "$kept" -ge 1 ]; then
  verdict PASS O2-4 "$kept refused with the writer's text kept, $late inconclusive, 0 replaced"
else verdict FAIL O2-4 "$bad replaced, $kept refused and kept, $late inconclusive"; fi

rm -rf -- "${t:?}"
[ ! -e "$t" ] && echo "O2: <mirror>-p01c-trial removed" || echo "O2: <mirror>-p01c-trial could NOT be removed"
echo "O2: $pass PASS, $fail FAIL"
[ "$fail" = 0 ]
