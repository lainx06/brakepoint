#!/bin/bash
# step1b_u32_search.sh: throwaway (T-12b step 1b; R393 item 3, R395 item 3): the search for the fields the plant prints
# from a uint32_t (or wider) and the patterns checker8/, host/evidence8.py and host/a6_forms8.py read them with.
#   bash --norc docs/evidence/T-12b/step1b_u32_search.sh > docs/evidence/T-12b/step1b/u32-search.txt
# Read-only: grep over tracked files. Section 4 of docs/evidence/T-12b/stop-1b.md (accepted by R395 item 3) names
# the fields that change; this listing is the search behind it, after the fixes.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step1b_u32_search: run it from the repository root" >&2; exit 1; }
echo "# T-12b step 1b: uint32_t search at HEAD $(git rev-parse HEAD) (working tree with step 1b's fixes)"
echo "# script docs/evidence/T-12b/step1b_u32_search.sh sha256 $(sha256sum docs/evidence/T-12b/step1b_u32_search.sh |
  cut -c1-64)"
echo
echo "## 1. the plant's printf formats that print an unsigned field (%u, %llu) in a trace line"
echo "# grep -n -E 'fprintf\\(f, \"(TRACE|ACCEPT|REJECT|SUMMARY|CONTACT|CYCLE|FAULT|CLIENT|WRITER|DENIED|LOG)' target/include/sim_core.h"
grep -n -E 'fprintf\(f, "(TRACE|ACCEPT|REJECT|SUMMARY|CONTACT|CYCLE|FAULT|CLIENT|WRITER|DENIED|LOG)' \
  target/include/sim_core.h
echo
echo "## 2. the types behind them"
echo "# grep -n -E 'uint32_t (seq|heading);' target/include/sim_motor.h"
grep -n -E 'uint32_t (seq|heading);' target/include/sim_motor.h
echo "# grep -n -E '(uint32_t|uint64_t|unsigned) +(bytes|reject_total|tick)\\b' target/include/sim_core.h"
grep -n -E '(uint32_t|uint64_t|unsigned) +(bytes|reject_total|tick)\b' target/include/sim_core.h
echo
echo "## 3. how checker8 and the run gate read them"
echo "# grep -n -E 'NUMBER_RE|U32_RE|is_u32|4294967295' checker8/evidence_in.py host/evidence8.py host/a6_forms8.py"
grep -n -E 'NUMBER_RE|U32_RE|is_u32|4294967295' checker8/evidence_in.py host/evidence8.py host/a6_forms8.py
echo "# grep -n -E 'REJECT_RE|ACCEPT' host/a6_forms8.py"
grep -n -E 'REJECT_RE|ACCEPT' host/a6_forms8.py
