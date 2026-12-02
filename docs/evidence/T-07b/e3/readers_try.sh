#!/bin/bash --norc
# readers_try.sh (T-07b NEXT 71 step 2): throwaway, not product code. A host try of E3's scratch readers on every
# committed input they read in the image, before a block (block A run 1's lesson: a scratch reader is tried on its
# committed inputs, not only compiled). It cuts e3_rows.c's and e3_launch.c's readers from the files themselves (the
# cut ranges below; each start and anchor must match exactly once, or the try refuses), compiles them with the host cc
# inside docs/evidence/T-07b/e3/readers_harness.c, and runs them:
#   - e3_rows' read_rows on rows-e3l.txt (block A) and rows-e3.txt (block B), and its read_conf on e3-ham.conf:
#     accepted, and every row and value read back equal to the file's own line;
#   - e3_launch's read_restart_line on e3-ham.conf, then its argument check with the arguments HAM gives it
#     (`<launcher> <restart line>`: e3_launch.c's header, QNX 8.0 HAM guide hamover_SECURELAUNCH.html): accepted;
#   - seeds: rows the scenario check must refuse (NEXT 71 step 3: ../f0.scn, f0.scn.x, .scn, f0, a 64-byte name; also
#     f0..scn, a/f0.scn, f0.SCN), the 63-byte name at the bound (accepted), a label with a dot and N=0 (refused, as at
#     aba501d: nothing else is loosened), and the launcher's argument check refusing no argument, two, another path;
#   - data, no try: word_ok(f0.scn, 63, 0), read_rows' scenario check at aba501d; a row whose scenario token is 64
#     bytes long, with no N field after it.
# Modes: red reads the five files from git at aba501d (the code block A ran); green reads them from the working tree
# (each file's sha256 printed, and whether it equals HEAD's blob). The harness is the working tree's in both. Both
# modes make the same tries with the same wanted results (the fixed behaviour). red's predicted not-met set, written
# here before the first run: rows_e3l rows_e3 seed_f0 seed_63 (word_ok's mode 0 refuses the '.' of every name that
# ends .scn, and takes f0).
# Every program runs under env -i with PATH=/usr/bin:/bin and LC_ALL=C, stdin /dev/null, but the filters that read
# this script's own pipes (cut, head, grep, sed, tr, wc; sort with LC_ALL=C). Writes only under build/t07b/readers (a
# fixed path, removed and made again first, so each run is a clean build).
# Usage (repository root): bash --norc docs/evidence/T-07b/e3/readers_try.sh red|green
# Exit: 0 when red's not-met set is the predicted one, or every green try is met; 1 otherwise; 2 on a refusal.
set -u
[ -f docs/tasks/T-07b.md ] && [ -d .git ] || { echo "readers_try: run it from the repository root"; exit 2; }
case "$#:${1:-}" in
  1:red | 1:green) ;;
  *) echo "readers_try: usage: readers_try.sh red|green"; exit 2 ;;
esac
MODE=$1
RED_REV=aba501d
PREDICTED="rows_e3l rows_e3 seed_f0 seed_63"
E=docs/evidence/T-07b/e3
H=$E/readers_harness.c
T=build/t07b/readers
X=(env -i PATH=/usr/bin:/bin LC_ALL=C)
FILES=(e3_rows.c e3_launch.c e3-ham.conf rows-e3l.txt rows-e3.txt)
x() { "${X[@]}" "$@" < /dev/null; }

echo "\$ bash --norc $E/readers_try.sh $MODE"
rm -rf -- "${T:?}"
mkdir -p -- "$T/src" "$T/cut" "$T/seeds" || exit 2
[ -s "$H" ] || { echo "readers_try: no $H"; exit 2; }
echo "readers_try: script $E/readers_try.sh sha256=$(x /usr/bin/sha256sum -- "$E/readers_try.sh" | cut -d' ' -f1)"
echo "readers_try: harness $H sha256=$(x /usr/bin/sha256sum -- "$H" | cut -d' ' -f1)"
if [ "$MODE" = red ]; then
  full=$(x /usr/bin/git rev-parse --verify "$RED_REV^{commit}") || { echo "readers_try: no commit $RED_REV"; exit 2; }
  echo "readers_try: red: the five files from git at $full"
fi
for f in "${FILES[@]}"; do
  if [ "$MODE" = red ]; then
    x /usr/bin/git show "$RED_REV:$E/$f" > "$T/src/$f" || { echo "readers_try: no $E/$f at $RED_REV"; exit 2; }
    from="git $RED_REV"
  else
    x /usr/bin/cp -- "$E/$f" "$T/src/$f" || { echo "readers_try: no $E/$f"; exit 2; }
    same=differs
    x /usr/bin/git show "HEAD:$E/$f" > "$T/head.blob" 2> /dev/null && x /usr/bin/cmp -s -- "$T/head.blob" "$T/src/$f" &&
      same=same
    from="working tree; HEAD's blob: $same"
  fi
  [ -s "$T/src/$f" ] || { echo "readers_try: $f is empty"; exit 2; }
  echo "readers_try: src $f sha256=$(x /usr/bin/sha256sum -- "$T/src/$f" | cut -d' ' -f1)" \
    "bytes=$(x /usr/bin/stat -c %s -- "$T/src/$f") ($from)"
done

# cut_range NAME FILE START ANCHOR END: FILE's lines from the one line matching START to the first line at or after
# the one line matching ANCHOR that matches END (POSIX extended regular expressions, passed to awk by the environment
# so that awk does not read their backslashes as string escapes).
cut_range() {
  local name=$1 f=$T/src/$2 r
  r=$(x S="$3" A="$4" N="$5" /usr/bin/awk '
    $0 ~ ENVIRON["S"] { ns++; if (ns == 1) sl = NR }
    $0 ~ ENVIRON["A"] { na++; if (na == 1) al = NR }
    al && !el && $0 ~ ENVIRON["N"] { el = NR }
    END { if (ns == 1 && na == 1 && sl <= al && el) print sl, el; else print "bad", ns + 0, na + 0, el + 0 }' "$f")
  set -- $r
  [ "$1" != bad ] || { echo "readers_try: cut $name refused (start matches $2, anchor $3, end line $4)"; exit 2; }
  x /usr/bin/sed -n "$1,$2p" "$f" > "$T/cut/$name.inc"
  echo "readers_try: cut $name.inc = ${f##*/} lines $1-$2 ($(x /usr/bin/grep -c '' "$T/cut/$name.inc") lines," \
    "sha256=$(x /usr/bin/sha256sum -- "$T/cut/$name.inc" | cut -d' ' -f1))"
}
cut_range rows_head e3_rows.c '^#define D "/data/crashlab"$' '^static int nrows;$' '^static int nrows;$'
cut_range rows_readers e3_rows.c '^static int word_ok\(' '^static int read_rows\(' '^}$'
cut_range launch_reader e3_launch.c '^static int read_restart_line\(' '^static int read_restart_line\(' '^}$'
cut_range launch_decl e3_launch.c '^    char restart\[[0-9]+\] = "";$' '^    char restart\[[0-9]+\] = "";$' '.'
cut_range launch_args e3_launch.c '^ +if \(.*argv\[1\].*restart.*\) \{$' '^ +if \(.*argv\[1\].*restart.*\) \{$' '.'

echo "readers_try: cc $(x /usr/bin/cc --version | head -n 1)"
CCARGS=(-std=gnu11 -O2 -Wall -Wextra -Werror -I "$T/cut" "-DE3_CONF=\"$T/src/e3-ham.conf\"" -o "$T/readers" "$H")
x /usr/bin/cc "${CCARGS[@]}" > "$T/cc.txt" 2>&1
rc=$?
echo "readers_try: compile: env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/cc ${CCARGS[*]}: exit=$rc"
x /usr/bin/sed 's/^/  cc | /' "$T/cc.txt"
[ "$rc" = 0 ] || { echo "readers_try: the compile failed"; exit 2; }

met=()
notmet=()
n=0
# try NAME WANT OK DETAIL
try() {
  n=$((n + 1))
  if [ "$3" = 1 ]; then
    met+=("$1")
    echo "try $1: want $2: met ($4)"
  else
    notmet+=("$1")
    echo "try $1: want $2: NOT MET ($4)"
  fi
}
run() { x "$T/readers" "$@" 2>&1; }
# rows_try NAME FILE accept|refuse: accept means rc=0 and the rows read back equal the file's own row lines
rows_try() {
  local out first want ok=0
  out=$(run rows "$2")
  printf '%s\n' "$out" | sed "s/^/  $1 | /"
  first=$(printf '%s\n' "$out" | head -n 1)
  if [ "$3" = accept ]; then
    want=$(x /usr/bin/awk '!/^#/ && NF { print "row", $1, $2, $3 }' "$2")
    [ -n "$want" ] && [ "$first" = "rows rc=0 nrows=$(printf '%s\n' "$want" | grep -c '^row ')" ] &&
      [ "$(printf '%s\n' "$out" | grep '^row ')" = "$want" ] && ok=1
  else
    case $first in "rows rc=-1 "*) ok=1 ;; esac
  fi
  try "$1" "$3" "$ok" "$first"
}

echo "== the committed inputs"
rows_try rows_e3l "$T/src/rows-e3l.txt" accept
rows_try rows_e3 "$T/src/rows-e3.txt" accept
out=$(run conf "$T/src/e3-ham.conf")
printf '%s\n' "$out" | sed 's/^/  conf | /'
want=$(x /usr/bin/awk '!/^#/ && NF { print "confval " $0 }' "$T/src/e3-ham.conf" | LC_ALL=C sort)
ok=0
printf '%s\n' "$out" | grep -qx 'conf rc=0' && [ "$(printf '%s\n' "$want" | grep -c '^confval ')" = 7 ] &&
  [ "$(printf '%s\n' "$out" | grep '^confval ' | LC_ALL=C sort)" = "$want" ] && ok=1
try conf accept "$ok" "$(printf '%s\n' "$out" | grep '^conf rc=')"
rl=$(x /usr/bin/awk '/^restart_line=/ { n++; v = substr($0, 14) } END { if (n == 1) print v }' "$T/src/e3-ham.conf")
[ -n "$rl" ] || { echo "readers_try: e3-ham.conf has not one restart_line= line"; exit 2; }
echo "readers_try: e3-ham.conf's restart line: $rl"
# launch_try NAME accepted|refused ARG...: e3_launch as HAM would start it with these arguments
launch_try() {
  local name=$1 want=$2 out ok=0
  shift 2
  out=$(run launch "$@")
  printf '%s\n' "$out" | sed "s/^/  $name | /"
  [ "$out" = "launch read=ok restart=$rl args=$want" ] && ok=1
  try "$name" "$want" "$ok" "$# argument(s)"
}
launch_try launch_ham accepted "$rl"

echo "== seeds"
a59=$(printf '%059d' 0 | tr 0 a)
[ "${#a59}" = 59 ] || { echo "readers_try: the 59-letter name is ${#a59} long"; exit 2; }
# seed NAME ROW accept|refuse
seed() {
  printf '%s\n' "$2" > "$T/seeds/$1.txt"
  echo "  $1 | row: $2 (scenario token $(printf '%s' "$2" | cut -d' ' -f2 | tr -d '\n' | wc -c) bytes)"
  rows_try "$1" "$T/seeds/$1.txt" "$3"
}
seed seed_dotdot "s1 ../f0.scn 150" refuse
seed seed_dotx "s1 f0.scn.x 150" refuse
seed seed_scn "s1 .scn 150" refuse
seed seed_f0 "s1 f0 150" refuse
seed seed_64 "s1 ${a59}a.scn 150" refuse
seed seed_63 "s1 ${a59}.scn 150" accept
seed seed_dotdotscn "s1 f0..scn 150" refuse
seed seed_slash "s1 a/f0.scn 150" refuse
seed seed_upper "s1 f0.SCN 150" refuse
seed seed_label_dot "e3.a f0.scn 150" refuse
seed seed_n0 "s1 f0.scn 0" refuse
launch_try launch_noarg refused
launch_try launch_twoargs refused "$rl" "$rl"
launch_try launch_otherpath refused /data/crashlab/bin/hog

echo "== data (no try)"
echo "data: $(run word f0.scn)"
printf '%s\n' "s1 ${a59}.scn5" > "$T/seeds/data_cut.txt"
echo "data: the row 's1 ${a59}.scn5' (a 64-byte scenario token, no N field):"
run rows "$T/seeds/data_cut.txt" | sed 's/^/  data_cut | /'

echo "readers_try: $MODE: ${#met[@]} of $n tries gave what they should; not met: ${notmet[*]:-none}"
if [ "$MODE" = red ]; then
  pred=no
  [ "${notmet[*]:-}" = "$PREDICTED" ] && pred=yes
  echo "red_set_as_predicted=$pred (predicted: $PREDICTED)"
  [ "$pred" = yes ]
  exit $?
fi
[ "${#notmet[@]}" = 0 ]
