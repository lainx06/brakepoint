#!/bin/bash
# T-04f QF2 (R294): red, green and one mutant of the package check change, each from a fresh clone of HEAD.
# Usage, from the repository's top folder, with the change in the working tree: bash qf2-redgreen.sh SCRATCH
#   red    HEAD's package_check.py, with the new test and the docs' edits (C1-C11, D1) copied in
#   green  the working tree's package_check.py, test and docs copied in
#   mutant green with the byte comparison made always true: P2 must fail
set -u
exec < /dev/null
s=$1
[ ! -e "$s" ] || { echo "SCRATCH exists"; exit 2; }
mkdir -p -- "$s" || exit 2
TOOL=docs/evidence/T-04b/tools/package_check.py
TEST=docs/evidence/T-04f/tools/test_t04f_package_check.py
DOCS="docs/controller-guide.md docs/device-contract.md"
echo "# HEAD $(git rev-parse HEAD)"
for f in "$TOOL" $TEST $DOCS; do
  echo "# working tree: $(sha256sum -- "$f")"
done
echo "# HEAD's $TOOL: $(git show "HEAD:$TOOL" | sha256sum | cut -d' ' -f1)"
fresh() {   # name: a fresh clone of HEAD with the test and the docs copied in
  git clone -q . "$s/$1" || exit 2
  mkdir -p "$s/$1/docs/evidence/T-04f/tools"
  cp -- "$TEST" "$s/$1/$TEST"
  for f in $DOCS; do cp -- "$f" "$s/$1/$f"; done
}
tests() {   # name folder
  ( cd "$s/$1" && python3 -I tests/host/run.py "$2" "host-test ($2)" 2>&1 \
      | grep -a -E '\.\.\. (ok|FAIL|ERROR)$|^(FAIL|ERROR):|^CHECK FAIL|^Ran |^OK|^FAILED|^host-test'
    echo "run.py $2 exit=${PIPESTATUS[0]}" )
}
check() {   # name kind
  ( cd "$s/$1" && python3 -I -B "$TOOL" "$2" 2>&1 | grep -a -E '^(CHECK FAIL|package)'
    echo "package_check.py $2 exit=${PIPESTATUS[0]}" )
}

echo "## red: HEAD's tool; the new test and the edited docs copied in"
fresh red
echo "# red tool: $(sha256sum -- "$s/red/$TOOL" | cut -d' ' -f1)"
tests red docs/evidence/T-04f/tools
check red contract-only

echo "## green: the working tree's tool, test and docs"
fresh green
cp -- "$TOOL" "$s/green/$TOOL"
echo "# green tool: $(sha256sum -- "$s/green/$TOOL" | cut -d' ' -f1)"
tests green docs/evidence/T-04f/tools
tests green docs/evidence/T-04b/tools
check green ai-scene
check green contract-only

echo "## mutant: green with the byte comparison always true"
fresh mutant
python3 -I - "$TOOL" "$s/mutant/$TOOL" <<'EOF'
import sys
src = open(sys.argv[1], encoding="utf-8").read()
a = "        same = os.path.isfile(path) and want is not None and read_bytes(path) == want\n"
print("# mutant: the comparison line found %d time(s)" % src.count(a))
open(sys.argv[2], "w", encoding="utf-8").write(src.replace(a, "        same = True\n"))
EOF
tests mutant docs/evidence/T-04f/tools
