#!/bin/bash
# T-01b red/green driver for E-02 (git environment) and the scope-1 content rule. Host only, no QNX tools.
# Usage: docs/evidence/T-01b/redgreen/e02.sh CLONE_DIR      (a clean git clone: 3007b6d for red, the new code for green)
# Runs in CLONE_DIR with throwaway fake tools under CLONE_DIR/build/rg-e02/. Prints what each step showed; $HOME as ~.
# Steps (Codex's E-02, BREAKER-T01.md, adapted only in paths):
#   a  GIT_WORK_TREE points at a clean checkout while target/hello/hello.c is dirty; `make target` with a fake qcc
#      that copies its source into the output, so the built file shows which source it compiled.
#   b  the same redirection for host/a5-check.sh while docs/evidence/T-01/accel is dirty (emptied).
#   c  (scope-1 content rule) no redirection; hello.c marked assume-unchanged and edited, so `git status` hides it.
set -uo pipefail
clone=$(cd "$1" && pwd -P) || { echo "usage: e02.sh CLONE_DIR"; exit 2; }
cd "$clone" || exit 2
scrub() { sed -e "s#${HOME}#~#g"; }
[ -z "$(git status --porcelain)" ] || { echo "e02: $clone is not clean"; exit 2; }
w=build/rg-e02
rm -rf "$w"
mkdir -p "$w/tools" "$w/sdp/host/linux/x86_64" "$w/sdp/target/qnx8"
cat > "$w/tools/qcc" <<'EOF'
#!/bin/sh
# fake qcc: copy the last argument (the source) to the -o output
out='' src=''
while [ $# -gt 0 ]; do
  case "$1" in -o) out=$2; shift 2; continue ;; esac
  src=$1; shift
done
cp "$src" "$out"
EOF
printf '#!/bin/sh\nexit 0\n' > "$w/tools/mkqnximage"
chmod +x "$w/tools/qcc" "$w/tools/mkqnximage"
export PATH="$clone/$w/tools:$PATH" QNX_HOST="$clone/$w/sdp/host/linux/x86_64" QNX_TARGET="$clone/$w/sdp/target/qnx8"
echo "commit: $(git rev-parse HEAD)"
for f in Makefile host/a5-check.sh host/src_stamp.py; do
  [ -e "$f" ] && echo "sha256 $(sha256sum "$f" | cut -d' ' -f1)  $f"
done

echo "=== a: make target with GIT_WORK_TREE redirected to a clean checkout"
git checkout-index --all --force --prefix="$clone/$w/clean-worktree/"
sed -i 's/^ \* with qcc ran on the QNX target\.$/& BREAKER_DIRTY_TREE_SENTINEL/' target/hello/hello.c
echo "real tree: $(git status --short target/hello/hello.c)"
GIT_WORK_TREE="$clone/$w/clean-worktree" make target > "$w/a.out" 2>&1
echo "make_target_exit=$?"
grep -E 'refus|GIT_' "$w/a.out" | scrub
[ -e build/target/build-stamp.txt ] && sed 's/^/stamp: /' build/target/build-stamp.txt | grep -v '^stamp: src_blob ' | scrub
[ -e build/target/x86_64/hello ] && echo "sentinel_in_built_artifact=$(grep -c BREAKER_DIRTY_TREE_SENTINEL build/target/x86_64/hello)"
git checkout -q -- target/hello/hello.c
rm -rf build/target

echo "=== b: host/a5-check.sh with GIT_WORK_TREE redirected, real accel file emptied"
: > docs/evidence/T-01/accel
echo "real tree: $(git status --short docs/evidence/T-01/accel)"
GIT_WORK_TREE="$clone/$w/clean-worktree" host/a5-check.sh > "$w/b.out" 2>&1
echo "a5_exit=$?"
grep -E '^(PASS|FAIL)  git status|^A5 |refus|GIT_' "$w/b.out" | scrub
git checkout -q -- docs/evidence/T-01/accel

echo "=== c: hello.c assume-unchanged and edited; no git variables"
git update-index --assume-unchanged target/hello/hello.c
sed -i 's/^ \* with qcc ran on the QNX target\.$/& HIDDEN_EDIT_SENTINEL/' target/hello/hello.c
echo "git status --porcelain lines: $(git status --porcelain | wc -l)"
make target > "$w/c.out" 2>&1
echo "make_target_exit=$?"
[ -e build/target/build-stamp.txt ] && grep -E '^(git_|src_blob_files|src_blob_mismatches)|^src_blob .* (DIFF|EXTRA|MISSING|SYMLINK)$' build/target/build-stamp.txt | sed 's/^/stamp: /'
[ -e build/target/x86_64/hello ] && echo "sentinel_in_built_artifact=$(grep -c HIDDEN_EDIT_SENTINEL build/target/x86_64/hello)"
git update-index --no-assume-unchanged target/hello/hello.c
git checkout -q -- target/hello/hello.c
rm -rf build/target "$w"
echo "clean after: $([ -z "$(git status --porcelain)" ] && echo yes || echo no)"
