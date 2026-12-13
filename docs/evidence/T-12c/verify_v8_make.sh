#!/bin/bash
# verify_v8_make.sh: throwaway, not product code (T-12c scope item 5; NEXT 137; R419 item 3's order). It makes
# docs/verify-v8/<run folder's name>/ for every run of docs/verify-runs.txt: checker-v8's record of the run, the
# record ./verify.sh compares its own making with once the owner's tag checker-v8 exists (host/verify_compare.py:
# the cells, the checker files' hashes, which must be the tag's blobs, and the thresholds' hash).
#   bash --norc docs/evidence/T-12c/verify_v8_make.sh            makes the records (docs/verify-v8 must not exist)
#   bash --norc docs/evidence/T-12c/verify_v8_make.sh --check    makes them again under build/t12c/verify-v8-check/
#                                                                (removed first) and compares every file
# Both refuse unless every file under checker/ and host/ is the tag commit's (the last commit that changes
# checker/): the records must be made by the checker the tag will name. Each run's command, as verify.sh's own:
#   env -i PATH=/usr/bin:/bin HOME=$HOME LANG=C.UTF-8 python3 -I -B checker/check.py matrix RUN --rows ROWS --out DIR
# exit 0 or 3 (3: the run is judged and some cell is not PASS). Per run it prints the exit, the files and, from
# matrix.json, the rows, the cells by verdict, whether the run gate accepted the run, and the rows K8 applies to.
# Last line VERIFY_V8=MADE (<n> runs) or VERIFY_V8=SAME (<n> runs, <m> files), or a line that starts VERIFY_V8=FAIL.
set -u
[ -f docs/tasks/T-12c.md ] || { echo "VERIFY_V8=FAIL run it from the repository root"; exit 1; }
die() { echo "VERIFY_V8=FAIL $*"; exit 1; }
MODE=${1:-make}
case $MODE in make) OUT=docs/verify-v8 ;; --check) OUT=build/t12c/verify-v8-check ;; *) die "usage" ;; esac
TAGAT=$(git log -1 --format=%H -- checker) || die "git log"
git diff --quiet "$TAGAT" -- checker host || die "a file under checker/ or host/ differs from $TAGAT's"
git diff --quiet "$TAGAT" HEAD -- checker host || die "HEAD's checker/ or host/ is not $TAGAT's"
echo "# the tag's commit (the last that changes checker/): $TAGAT; HEAD $(git rev-parse HEAD)"
echo "# checker/ and host/ in this tree and at HEAD: that commit's (git diff --quiet, both)"
echo "# docs/verify-runs.txt sha256 $(sha256sum docs/verify-runs.txt | cut -c1-64)"
if [ "$MODE" = make ]; then
  [ ! -e "$OUT" ] || die "docs/verify-v8 exists"
else
  rm -rf -- "${OUT:?}"
fi
mkdir -p -- "$OUT" build/t12c || die "mkdir"
n=0; files=0
while read -r run rows rest; do
  case $run in ''|'#'*) continue ;; esac
  name=${run##*/}
  [ -s "$run/serial.log" ] || die "$run has no serial.log"
  env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 python3 -I -B checker/check.py matrix "$run" --rows "$rows" \
      --out "$OUT/$name" > "build/t12c/verify-v8-$name.txt" 2>&1 < /dev/null
  rc=$?
  [ $rc -eq 0 ] || [ $rc -eq 3 ] || die "check.py matrix on $run: exit $rc"
  [ -s "$OUT/$name/matrix.json" ] || die "no matrix.json for $run"
  if [ "$MODE" = --check ]; then
    diff -r -q "docs/verify-v8/$name" "$OUT/$name" > /dev/null || die "$name: the second making differs from the record"
  fi
  f=$(find "$OUT/$name" -type f | wc -l)
  files=$((files + f))
  python3 -I -B - "$OUT/$name/matrix.json" "$run" "$rows" "$rc" "$f" <<'PY' || die "$name: matrix.json"
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
rows = [r["row"] for r in m["rows"]]
assert ",".join(rows) == sys.argv[3], (rows, sys.argv[3])
count = {}
k8 = []
for r in m["rows"]:
    assert sorted(r["rules"]) == ["K%d" % i for i in range(1, 9)], r["row"]
    for k, c in sorted(r["rules"].items()):
        v = c.get("verdict") or "does not apply"
        count[v] = count.get(v, 0) + 1
    if r["rules"]["K8"].get("applies"):
        k8.append(r["row"])
gate = m.get("evidence", {}).get("run_gate")
print("%s rows=%s exit=%s files=%s cells=%d %s run_gate=%s K8_applies_to=%s" % (
    sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sum(count.values()),
    " ".join("%s=%d" % (k.replace(" ", "_"), count[k]) for k in sorted(count)),
    "accepted" if gate == [] else "refused(%d)" % len(gate or [0]), ",".join(k8) or "none"))
PY
  n=$((n + 1))
done < docs/verify-runs.txt
[ "$n" = 8 ] || die "$n runs in docs/verify-runs.txt, wanted 8"
# no record may name this machine's folders (the two roots are spelled in parts: this file is scanned for them too)
H=/ho; H=${H}me/; T=/tm; T=${T}p/
if grep -r -l -F -e "$HOME" -e "$H" -e "$T" -- "$OUT" > /dev/null; then die "a record names a home or tmp path"; fi
echo "# records naming this machine's home folder, or a path under the home or tmp root: 0 of $files files"
if [ "$MODE" = make ]; then
  echo "VERIFY_V8=MADE ($n runs, $files files)"
else
  [ "$(find docs/verify-v8 -type f | wc -l)" = "$files" ] || die "docs/verify-v8 holds other files than the $files made"
  rm -rf -- "${OUT:?}"
  echo "VERIFY_V8=SAME ($n runs, $files files: a second making gave every file of docs/verify-v8 byte for byte)"
fi
