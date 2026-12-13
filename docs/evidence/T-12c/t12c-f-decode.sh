#!/bin/bash
# t12c-f-decode.sh: throwaway, not product code (T-12c scope item 2; R407 item 2's rule, R408's form). T-12b's
# docs/evidence/T-12b/t12b-l-decode.sh (3f39a5a0) with T-12c's names; its lines are unchanged. Run by
# docs/evidence/T-12c/t12c-f-run.sh only, in the fresh run's scratch clone (its working folder), with ID (the run id)
# and run (docs/evidence/T-12c/runs/<id>) and the SDP's variables in its environment. Its lines are the Makefile's
# ktrace-decode recipe (the RUN= form: out is build/ktrace/<id>), with make's $$ written $ and the recipe's
# $(BUILD_PY) and $(BUILD_TOOL) written as the commands they stand for (python3 -I host/build_tools.py, the second
# under /usr/bin/env PATH=/usr/bin:/bin); the recipe's checks before it (CALLER_CHECK, CARD_CHECK, GIT_PIN, the run
# id's form) are the run script's, which names the run. The RUN_DIR= form's one added check (git ls-files of each
# .kev) is left out: the run is not committed yet. Its only deletion is the clone's own build/ktrace/<id>.
set -euo pipefail
[ -n "${ID:-}" ] && [ -n "${run:-}" ] || { echo "t12c-f-decode: ID and run must be set"; exit 1; }
id=${run##*/}
[ "$id" = "$ID" ] || { echo "t12c-f-decode: run $run is not run id $ID"; exit 1; }
out=build/ktrace/$id
[ -s "$run/ktrace.txt" ] || { echo "no $run/ktrace.txt (not a traced lab run)"; exit 1; }
grep -qx 'overall=OK' "$run/ktrace.txt" || { echo "$run/ktrace.txt does not say overall=OK"; exit 1; }
grep -qx 'status=COMPLETE' "$run/result.txt" || { echo "$run is not a COMPLETE run"; exit 1; }
tp="$QNX_HOST/usr/bin/traceprinter"
[ -f "$tp" ] && [ -x "$tp" ] || { echo "no traceprinter in the SDP host tree"; exit 1; }
python3 -I host/build_tools.py sdp-tool traceprinter > /dev/null
rows=$(sed -n 's/^row=\([A-Za-z0-9-]*\) .* match=yes .*$/\1/p' "$run/ktrace.txt")
[ -n "$rows" ] || { echo "$run/ktrace.txt has no row with match=yes"; exit 1; }
rm -rf -- "${out:?}"
mkdir -p "$out"
{
  echo "run=$id"
  echo "traceprinter=$tp"
  echo "traceprinter_sha256=$(sha256sum "$tp" | cut -d' ' -f1)"
} > "$out/decode.txt"
for r in $rows; do
  kev="$run/ktrace/$r.kev"
  [ -s "$kev" ] || { echo "missing or empty $kev"; exit 1; }
  want=$(sed -n "s/^row=$r .* dump_bytes=\([0-9]*\) dump_sha256=\([0-9a-f]*\) .*/\1 \2/p" "$run/ktrace.txt")
  got="$(wc -c < "$kev" | tr -d ' ') $(sha256sum "$kev" | cut -d' ' -f1)"
  [ "$got" = "$want" ] || { echo "$kev ($got) is not the file ktrace.txt records ($want)"; exit 1; }
  for pass in 1 2; do
    timeout 300 "$tp" -f "$kev" -o "$out/$r.pass$pass.txt" < /dev/null > "$out/$r.pass$pass.console" 2>&1 \
      || { echo "traceprinter failed on $kev (pass $pass; see $out/$r.pass$pass.console)"; exit 1; }
    [ -s "$out/$r.pass$pass.txt" ] || { echo "traceprinter wrote no text for $kev (pass $pass)"; exit 1; }
  done
  cmp -s "$out/$r.pass1.txt" "$out/$r.pass2.txt" || { echo "two decodes of $kev differ"; exit 1; }
  mv "$out/$r.pass1.txt" "$out/$r.txt"
  rm -f -- "${out:?}/$r.pass2.txt"
  {
    echo "row=$r usable=$(sed -n "s/^row=$r .* usable=\(yes\|no\)$/\1/p" "$run/ktrace.txt")"
    echo "kev=$kev kev_bytes=${got% *} kev_sha256=${got#* }"
    text_sha=$(sha256sum "$out/$r.txt" | cut -d' ' -f1)
    echo "text=$out/$r.txt text_bytes=$(wc -c < "$out/$r.txt" | tr -d ' ') text_sha256=$text_sha second_pass=identical"
    echo "command=timeout 300 $tp -f $kev -o $out/$r.txt"
    echo "text_head=$(head -2 "$out/$r.txt" | tr '\n' '|')"
    echo "console_bytes=$(cat "$out/$r.pass1.console" "$out/$r.pass2.console" | wc -c | tr -d ' ')"
  } >> "$out/decode.txt"
done
# T-01e (R282 Q5): the home folder written as ~ by a step that reads HOME as data, never as program text
/usr/bin/env PATH=/usr/bin:/bin python3 -I host/build_tools.py tilde-file "$out/decode.txt"
cat "$out/decode.txt"
echo "decoded rows: $(echo $rows); record: $out/decode.txt"
