#!/bin/bash --norc
# T-11b step 4: run the named tests/host modules one after another, each with
#   python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p <module>
# and print each module's exit code. Run from the repository root, under record.py (environment PATH and HOME only):
#   bash --norc docs/evidence/T-11b/step4/run_modules.sh test_t07_form.py test_t11_simd_source.py ...
# The tests build their C drivers with gcc into fresh temporary folders: every run is a clean build.
# Last line: MODULES exit=<the largest exit code> failed=<modules that did not exit 0>; that exit code (2 on a fault).
set -u
[ -f docs/tasks/T-11b.md ] && [ -d tests/host ] || { echo "run_modules: run it from the repository root" >&2; exit 2; }
[ "$#" -ge 1 ] || { echo "run_modules: name at least one module" >&2; exit 2; }
worst=0
failed=""
for m in "$@"; do
  case "$m" in
    test_*.py) ;;
    *) echo "run_modules: not a test module name: $m" >&2; exit 2 ;;
  esac
  [ -f "tests/host/$m" ] || { echo "run_modules: no tests/host/$m" >&2; exit 2; }
  echo "=== $m"
  python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p "$m" 2>&1
  rc=$?
  echo "=== $m exit=$rc"
  [ "$rc" -gt "$worst" ] && worst=$rc
  [ "$rc" -ne 0 ] && failed="$failed $m"
done
echo "MODULES exit=$worst failed=${failed# }"
exit "$worst"
