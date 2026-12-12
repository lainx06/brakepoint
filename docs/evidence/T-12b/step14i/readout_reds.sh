#!/usr/bin/env bash
# throwaway evidence script, not product code (T-12b step 14i, NEXT 130): the reds of readout_l.py's TIE lines (stricter
# than the plan). Each red copies block L1's committed records into build/t12b/step14i/reds/<name>/ (a fixed path,
# emptied first), plants one change and runs the readout on the committed run folders with those records: the
# planted TIE must say no and A6 must FAIL. run-id: run-l1.txt's run_id line names another run. build-extra: a line
# that is not a later start's STOPPED line follows build_t12b_l1=OK in the build record. Usage (repository root):
#   bash --norc docs/evidence/T-12b/step14i/readout_reds.sh > docs/evidence/T-12b/step14i/readout-reds.txt
set -u
E=docs/evidence/T-12b
B=$E/block-l
R=build/t12b/step14i/reds
echo "# readout_reds.sh sha256 $(sha256sum < "$E/step14i/readout_reds.sh" | cut -c1-64); readout_l.py sha256 $(sha256sum < "$E/readout_l.py" | cut -c1-64)"
fails=0
for name in run-id build-extra; do
  d=$R/$name
  mkdir -p -- "$d"
  rm -f -- "${d:?}"/*
  cp -- "$B"/l1/records/*.txt "$d"/
  case $name in
    run-id) sed -i 's/^run_id=lab-20261212T170149Z$/run_id=lab-20261212T999999Z/' "$d/run-l1.txt" ;;
    build-extra) printf '%s\n' "build_note=planted" >> "$d/build-t12b-l1.txt" ;;
  esac
  env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 python3 -I -B "$E/readout_l.py" \
    --l1 "$B/l1/lab-20261212T170149Z" --l2 "$B/l2/matrix-reference-20261212T171023Z" \
    --records-l1 "$d" --records-l2 "$B/l2/records" > "$d.out" 2>&1
  rc=$?
  want=$([ "$name" = run-id ] && echo run_id || echo build_record)
  tie=$(grep -E "^TIE l1 $want=" "$d.out" | cut -c1-160)
  a6=$(grep -E '^A6=' "$d.out" | cut -c1-240)
  ok=no
  if [ "$rc" = 1 ] && grep -qE "^TIE l1 $want=no " "$d.out" && grep -qE "^TIE l1 all=no \($want\)$" "$d.out" \
     && grep -qE '^A6=FAIL ' "$d.out"; then ok=yes; else fails=$((fails + 1)); fi
  echo "RED $name exit=$rc caught=$ok"
  echo "  $tie"
  echo "  $(grep -E '^TIE l1 all=' "$d.out")"
  echo "  $a6"
done
echo "READOUT_REDS=$([ "$fails" = 0 ] && echo PASS || echo FAIL) (2 planted, $((2 - fails)) caught by their own TIE line)"
