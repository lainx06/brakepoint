#!/bin/bash
# T-01c R265 (P01c-W1 diagnosis, plan 5): run one.py N times on a clean clone of COMMIT. Usage, from the repository
# root, in a shell without the SDP environment:
#   bash docs/evidence/T-01c/w1/loop.sh --runs N --label LABEL --base DIR --commit COMMIT
# DIR (absolute, new) holds the clone (DIR/repo, branch t01c-w1 at COMMIT) and one folder per iteration (DIR/iter-NN),
# removed after a pass and kept otherwise; the loop stops after 3 kept iterations. The log (loop.txt), each
# iteration's output and each failure.txt go to build/t01c/w1/LABEL/ in this repository (refused if it exists). Paths
# there are written as <base> and ~. Needs no sandbox-only variable. Exit: 0 every iteration passed; 1 any did not;
# 2 the loop could not start.
set -u
runs='' label='' base='' commit=''
while [ $# -gt 0 ]; do
  case "$1" in
    --runs) runs=${2:-}; shift 2 || exit 2 ;;
    --label) label=${2:-}; shift 2 || exit 2 ;;
    --base) base=${2:-}; shift 2 || exit 2 ;;
    --commit) commit=${2:-}; shift 2 || exit 2 ;;
    *) echo "loop: unknown argument $1"; exit 2 ;;
  esac
done
if ! [[ "$runs" =~ ^[1-9][0-9]*$ && "$label" =~ ^[a-z0-9-]+$ && "$base" == /* && -n "$commit" ]]; then
  echo "loop: usage: loop.sh --runs N --label LABEL --base /absolute/new/folder --commit COMMIT"
  exit 2
fi
[ -z "${QNX_HOST:-}" ] || { echo "loop: refusing: QNX_HOST is set; run the loop in a shell without the SDP environment"; exit 2; }
w1=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$w1/../../../.." && pwd)
cd "$root" || exit 2
out=build/t01c/w1/$label
[ ! -e "$out" ] || { echo "loop: refusing: $out exists (an earlier loop's record)"; exit 2; }
[ ! -e "$base" ] || { echo "loop: refusing: --base exists; give a new folder"; exit 2; }
U=$(env | sed -n 's/^\(GIT_[A-Za-z0-9_]*\)=.*/-u \1/p' | tr '\n' ' ')
gitc() { env $U GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null /usr/bin/git "$@"; }
full=$(gitc rev-parse --verify "$commit^{commit}") || { echo "loop: no commit $commit"; exit 2; }
mkdir -p "$out" "$base" || exit 2
log=$out/loop.txt
paths() { sed -e "s#$base#<base>#g" -e "s#$HOME#~#g"; }
limits() {
  printf 'mem_avail_mb=%s file_nr=%s visible_procs=%s nofile=%s nproc=%s disk_avail_mb=%s' \
    "$(awk '/^MemAvailable:/ {print int($2 / 1024)}' /proc/meminfo)" "$(cut -f1 /proc/sys/fs/file-nr)" \
    "$(ls -d /proc/[0-9]* 2>/dev/null | wc -l)" "$(ulimit -n)" "$(ulimit -u)" \
    "$(df -Pk "$base" | awk 'NR == 2 {print int($4 / 1024)}')"
}
hashes() { (cd "$w1" && sha256sum one.py gate_keep.py loop.sh | awk '{printf "%s %s  ", $2, $1}'); }
{
  echo "# T-01c W1 loop (R265, plan 5): label $label, commit $full, $runs runs, started $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "## scripts (sha256): $(hashes)"
  echo "## git: /usr/bin/git $(/usr/bin/git --version); git on PATH: $(command -v git); python3: $(command -v python3), $(python3 --version 2>&1)"
  echo "## host: $(uname -srm); nproc $(nproc); GIT_* names in this environment (removed for the loop's own git): ${U:-none}"
} | paths > "$log"
if ! gitc clone -q --no-local . "$base/repo" || ! gitc -C "$base/repo" checkout -q -B t01c-w1 "$full"; then
  echo "loop: the clone failed" | tee -a "$log"; exit 2
fi
if [ "$(gitc -C "$base/repo" rev-parse HEAD)" != "$full" ] || [ -n "$(gitc -C "$base/repo" status --porcelain)" ]; then
  echo "loop: the clone is not a clean checkout of $full" | tee -a "$log"; exit 2
fi
echo "## clone <base>/repo: HEAD $(gitc -C "$base/repo" rev-parse HEAD), tree $(gitc -C "$base/repo" rev-parse HEAD^{tree}), status lines 0, $(du -sk "$base/repo" | cut -f1) KiB" >> "$log"
passed=0 failed=0 other=0 kept=0
for i in $(seq 1 "$runs"); do
  n=$(printf '%02d' "$i")
  dir=$base/iter-$n
  before=$(limits)
  start=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  t0=$(date +%s)
  timeout 1200 python3 -I -B "$w1/one.py" --repo "$base/repo" --base "$dir" 2>&1 | paths > "$out/iter-$n.txt"
  rc=${PIPESTATUS[0]}
  secs=$(( $(date +%s) - t0 ))
  case "$rc" in
    0) result=PASS; passed=$((passed + 1)) ;;
    1) result=FAIL; failed=$((failed + 1)) ;;
    *) result=OTHER; other=$((other + 1)) ;;
  esac
  echo "iter=$n start=$start seconds=$secs result=$result exit=$rc before: $before" >> "$log"
  if [ "$rc" = 0 ]; then
    rm -rf -- "${dir:?}"
  else
    kept=$((kept + 1))
    [ -e "$dir/failure.txt" ] && cp "$dir/failure.txt" "$out/failure-$n.txt"
    echo "  kept <base>/iter-$n: $(du -sk "$dir" | cut -f1) KiB" >> "$log"
    if [ "$kept" -ge 3 ]; then echo "## stopped after 3 kept iterations" >> "$log"; break; fi
  fi
done
{
  echo "## after the loop: $(limits)"
  echo "## scripts at the end (sha256): $(hashes)"
  echo "w1 label=$label commit=$full runs=$((passed + failed + other)) passed=$passed failed=$failed other=$other kept=$kept"
} | paths >> "$log"
tail -n 1 "$log"
[ "$passed" = "$runs" ]
