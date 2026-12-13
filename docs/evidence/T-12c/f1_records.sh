#!/bin/bash
# f1_records.sh: throwaway, not product code (T-12c scope item 7; NEXT 137). How the fresh lab run's two record
# folders that numbers.md cites were made, made again under build/t12c/f1-records/ (removed first) and compared:
#   f1/verdicts/  checker-v8's reports: checker/check.py matrix RUN --rows C1,..,I2 --out DIR (as readout_f1.py's);
#                 every file it writes but matrix.json, which is made, hashed here and NOT committed: the per-row
#                 .json files and matrix.md hold the same cells, and tests/host/test_t12_aisle.py (T-12's A5) takes
#                 every committed docs/evidence/*matrix.json as a record whose every row has an f0-f5 section to
#                 pair; this record's rows L1-L3 and D1 have none (plan-137.md's note N-3; the first suite of this
#                 commit, with the file staged, had that test red: step3/numbers-run1-red.txt)
#   f1/timeline/  host/ktrace.py filter (on the decoded kernel-trace text of C6 and C7, which stays in the owner's
#                 scratch folder of the run: 20 MB each, its sha256 the decode record's) and host/ktrace.py check
#                 on the filtered text with the row's verdict record, --out DIR; the check's console text
#   bash --norc docs/evidence/T-12c/f1_records.sh > docs/evidence/T-12c/step3/f1-records.txt
# Where the decoded text is not there (another computer), the filter step is NOT RUN and said so; the check runs on
# the committed filtered text all the same. Last line F1_RECORDS=SAME (...) or F1_RECORDS=DIFFERENT / =FAIL.
set -u
[ -f docs/tasks/T-12c.md ] || { echo "F1_RECORDS=FAIL run it from the repository root"; exit 1; }
E=docs/evidence/T-12c
RID=lab-20261213T210439Z
R=$E/runs/$RID
K=$HOME/t12c-scratch/run-f1/clone/build/ktrace/$RID
W=build/t12c/f1-records
ROWS=C1,C2,C3,C4,C5,C6,C7,C8,C9,L1,L2,L3,D1,I1,I2
X=(env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8)
die() { echo "F1_RECORDS=FAIL $*"; exit 1; }
rm -rf -- "${W:?}"
mkdir -p -- "$W/timeline" || die "mkdir"
echo "# HEAD $(git rev-parse HEAD); checker/ and host/ against 013d2b5: $(git diff --quiet 013d2b5 -- checker host && echo same || echo DIFFERENT)"
"${X[@]}" python3 -I -B checker/check.py matrix "$R" --rows "$ROWS" --out "$W/verdicts" > "$W/matrix-console.txt" 2>&1 < /dev/null
echo "checker/check.py matrix $R --rows $ROWS: exit $?; files $(find "$W/verdicts" -type f | wc -l)"
bad=0
echo "matrix.json (made, not committed): sha256 $(sha256sum < "$W/verdicts/matrix.json" | cut -c1-64) bytes $(wc -c < "$W/verdicts/matrix.json")"
[ ! -e "$E/f1/verdicts/matrix.json" ] || die "f1/verdicts/matrix.json is in the tree"
mv -- "$W/verdicts/matrix.json" "$W/matrix.json" || die "mv"
diff -r -q "$E/f1/verdicts" "$W/verdicts" > /dev/null && echo "f1/verdicts: the second making is the same, every file (matrix.json apart)" || { echo "f1/verdicts: DIFFERENT"; bad=1; }
filter="NOT RUN (no decoded text on this computer)"
for row in C6 C7; do
  want=$(sed -n "s/^text=build\/ktrace\/$RID\/$row\.txt text_bytes=[0-9]* text_sha256=\([0-9a-f]\{64\}\) second_pass=identical$/\1/p" "$E/f1/records/decode-f1.txt")
  [ ${#want} = 64 ] || die "the decode record names no text hash for $row"
  if [ -s "$K/$row.txt" ]; then
    got=$(sha256sum < "$K/$row.txt" | cut -c1-64)
    [ "$got" = "$want" ] || die "$row: the decoded text is not the decode record's ($got)"
    "${X[@]}" python3 -I host/ktrace.py filter "$R" --row "$row" --text "$K/$row.txt" --decode "$E/f1/records/ktrace-decode.txt" \
        --out "$W/timeline/$row.filtered.txt" --record "$W/timeline/$row.filter.txt" > "$W/$row-filter-console.txt" 2>&1 < /dev/null
    echo "host/ktrace.py filter, row $row: exit $?; the decoded text's sha256 $got is the decode record's; $(tail -n 1 "$W/$row-filter-console.txt")"
    filter="run"
  else
    cp -- "$E/f1/timeline/$row.filtered.txt" "$E/f1/timeline/$row.filter.txt" "$W/timeline/" || die "copy"
    echo "host/ktrace.py filter, row $row: NOT RUN (the decoded text is not on this computer); the committed filtered text is used"
  fi
  grep -q "^full_text_sha256=$want " "$E/f1/timeline/$row.filter.txt" || die "$row: the filter record names another full text"
  "${X[@]}" python3 -I host/ktrace.py check "$R" --row "$row" --text "$W/timeline/$row.filtered.txt" \
      --verdict "$W/verdicts/$row.json" --out "$W/timeline" > "$W/timeline/$row.check-console.txt" 2>&1 < /dev/null
  echo "host/ktrace.py check, row $row: exit $?; $(grep -c '' "$W/timeline/$row.check-console.txt") lines; $(grep '^crosscheck: \|^markers: AGREE\|^trace: COMPLETE' "$W/timeline/$row.check-console.txt" | cut -d' ' -f1-2 | paste -sd' ')"
  echo "   filtered text sha256 $(sha256sum < "$E/f1/timeline/$row.filtered.txt" | cut -c1-64) bytes $(wc -c < "$E/f1/timeline/$row.filtered.txt")"
done
diff -r -q "$E/f1/timeline" "$W/timeline" > /dev/null && echo "f1/timeline: the second making is the same, every file" || { echo "f1/timeline: DIFFERENT"; bad=1; }
nv=$(find "$E/f1/verdicts" -type f | wc -l); nt=$(find "$E/f1/timeline" -type f | wc -l)
rm -rf -- "${W:?}"
[ $bad = 0 ] || { echo "F1_RECORDS=DIFFERENT"; exit 1; }
echo "F1_RECORDS=SAME ($nv files of f1/verdicts, $nt of f1/timeline; the filter step: $filter)"
