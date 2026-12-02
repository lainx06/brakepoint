#!/bin/bash --norc
# try-e3a.sh: throwaway, not product code (T-07b stop 1a, NEXT 66 step 2: "the scripts tried up to their first
# refusal"). The builder's tries in the sandbox, never a record of a build or a boot (the owner's are). In the form of
# S-02's docs/evidence/S-02/q5/try-q5.sh. Usage (repository root):
#   bash --norc docs/evidence/T-07b/try-e3a.sh > docs/evidence/T-07b/e3/try-e3a.txt 2>&1
# Part 1: build-e3a.sh's unchanged-image trial block against S-02's build-q4b.sh lines 269-445 and T-07's build-t07.sh
#   lines 237-413 (found by content, its line range and SHA-256 printed).
# Part 2: build-e3a.sh with no argument, then with HEAD under env -i without the SDP's variables: each must refuse
#   before it makes anything (~/t07b-scratch/e3a is checked absent before and after).
# Part 3: e3a-run.sh with a wrong image, then with e3l and no build record: each must refuse before QEMU.
# Part 4: block-e3a.sh: its `uses` line against e3a-run.sh's SHA-256, then tools/loop/run-block.sh --check-only.
# Part 5: e3/learned.py: its own refusals (no arguments; --rev HEAD with no run folder), then --trial on T-03b's
#   committed open-mode record (run lab-20261115T183132Z) and planted copies of it, each try's last line against the
#   line it should give.
# Every child gets </dev/null; scratch only under build/t07b/try (a fixed path, emptied first); the home folder is
# written as ~ (as data).
set -u
[ -f docs/tasks/T-07b.md ] || { echo "try-e3a: run me from the repository root"; exit 1; }
T=build/t07b/try
mkdir -p -- "$T"
rm -rf -- "${T:?}"/*
E=docs/evidence/T-07b
SCR=$HOME/t07b-scratch/e3a
scrub() { python3 -I -c 'import os, sys
h = os.environ.get("HOME", "").rstrip("/")
t = sys.stdin.read()
sys.stdout.write(t.replace(h, "~") if h.startswith("/") else t)'; }
n_ok=0
n_all=0
expect() {   # expect NAME WANT_REGEX GOT: one line, match=yes|no
  n_all=$((n_all + 1))
  if printf '%s\n' "$3" | grep -q -E -- "$2"; then m=yes; n_ok=$((n_ok + 1)); else m=no; fi
  echo "   $1: want /$2/ got [$3] match=$m"
}

echo "try-e3a: HEAD $(git rev-parse HEAD) (the drafts are in the working tree); script sha256 $(sha256sum "$E/try-e3a.sh" | cut -d' ' -f1)"
for f in "$E"/build-e3a.sh "$E"/block-e3a.sh "$E"/e3a-run.sh "$E"/e3/*; do
  [ "$f" = "$E/e3/try-e3a.txt" ] && continue   # this script's own record, being written
  [ -f "$f" ] && echo "   $(sha256sum "$f")"
done

echo "== part 1: the unchanged-image trial block"
python3 -I -B -c 'import hashlib, sys
def lines(p):
    return open(p, "rb").read().split(b"\n")
ref = lines(sys.argv[2])[268:445]
for p, want in ((sys.argv[1], None), (sys.argv[3], (237, 413))):
    a = lines(p)
    hits = [i for i in range(len(a) - len(ref) + 1) if a[i:i + len(ref)] == ref]
    for i in hits:
        print("   %s lines %d-%d sha256=%s" % (p, i + 1, i + len(ref), hashlib.sha256(b"\n".join(a[i:i + len(ref)]) + b"\n").hexdigest()))
    print("   %s: %d copies of build-q4b.sh lines 269-445 (sha256=%s)" % (p, len(hits), hashlib.sha256(b"\n".join(ref) + b"\n").hexdigest()))
' "$E/build-e3a.sh" docs/evidence/S-02/q4b/build-q4b.sh docs/evidence/T-07/build-t07.sh < /dev/null
got=$(grep -c '^trial_of ref$' "$E/build-e3a.sh")
expect trial_call '^1$' "$got"

echo "== part 2: build-e3a.sh up to its first refusal"
expect scratch_absent_before '^absent$' "$([ -e "$SCR" ] && echo present || echo absent)"
env -i HOME="$HOME" PATH=/usr/bin:/bin bash --norc "$E/build-e3a.sh" < /dev/null > "$T/build-noarg.txt" 2>&1
rc=$?
echo "   no argument: rc=$rc; $(scrub < "$T/build-noarg.txt" | tr '\n' ' ')"
expect build_noarg 'STOPPED: usage' "$(tail -n 1 "$T/build-noarg.txt")"
env -i HOME="$HOME" PATH=/usr/bin:/bin bash --norc "$E/build-e3a.sh" HEAD < /dev/null > "$T/build-head.txt" 2>&1
rc=$?
echo "   HEAD, no SDP variables: rc=$rc; $(scrub < "$T/build-head.txt" | tr '\n' ' ')"
expect build_head 'STOPPED: (the repository has changes|QNX_HOST is not set)' "$(tail -n 1 "$T/build-head.txt")"
expect scratch_absent_after '^absent$' "$([ -e "$SCR" ] && echo present || echo absent)"

echo "== part 3: e3a-run.sh up to its first refusal"
env -i HOME="$HOME" PATH=/usr/bin:/bin bash --norc "$E/e3a-run.sh" e3x < /dev/null > "$T/run-bad.txt" 2>&1
echo "   e3x: rc=$?; $(scrub < "$T/run-bad.txt" | tr '\n' ' ')"
expect run_badarg 'STOPPED: usage' "$(tail -n 1 "$T/run-bad.txt")"
env -i HOME="$HOME" PATH=/usr/bin:/bin bash --norc "$E/e3a-run.sh" e3l < /dev/null > "$T/run-e3l.txt" 2>&1
echo "   e3l: rc=$?; $(scrub < "$T/run-e3l.txt" | tr '\n' ' ')"
expect run_e3l 'STOPPED: no build record' "$(tail -n 1 "$T/run-e3l.txt")"

echo "== part 4: block-e3a.sh"
u=$(sed -n 's/^# uses: docs\/evidence\/T-07b\/e3a-run.sh \([0-9a-f]\{64\}\)$/\1/p' "$E/block-e3a.sh")
expect uses_hash "^$(sha256sum "$E/e3a-run.sh" | cut -d' ' -f1)\$" "$u"
env -i HOME="$HOME" PATH=/usr/bin:/bin timeout 60 tools/loop/run-block.sh --check-only "$E/block-e3a.sh" < /dev/null > "$T/check-only.txt" 2>&1
echo "   run-block.sh --check-only: rc=$?"
scrub < "$T/check-only.txt" | sed 's/^/     /'
expect check_only_refusals '^1$' "$(grep -c '^REFUSED' "$T/check-only.txt")"
expect check_only_reason 'is not listed in _lead/APPROVED.txt' "$(grep '^REFUSED' "$T/check-only.txt")"

echo "== part 5: e3/learned.py"
LP=$E/e3/learned.py
env -i PATH=/usr/bin:/bin python3 -I -B "$LP" < /dev/null > "$T/l-noarg.txt" 2>&1
expect learned_noarg '^learned=REFUSED usage' "$(tail -n 1 "$T/l-noarg.txt")"
mkdir -p -- "$T/norun"
env -i PATH=/usr/bin:/bin python3 -I -B "$LP" --rev HEAD --run "$T/norun" --build "$T/norun/none.txt" < /dev/null > "$T/l-norun.txt" 2>&1
echo "   --rev HEAD --run (empty folder): $(head -n 1 "$T/l-norun.txt" | cut -c1-160)"
expect learned_norun '^learned=REFUSED (this file is not the blob|serial.log, run.txt or the build record is missing)' "$(tail -n 1 "$T/l-norun.txt")"
LT=$T/learned
mkdir -p -- "$LT"
env -i PATH=/usr/bin:/bin python3 -I -B -c 'import sys
src, d = sys.argv[1], sys.argv[2]
t = open(src, newline="").read()
def put(name, text):
    open(d + "/" + name, "w", newline="").write(text)
def one(text, old, new):
    assert text.count(old) == 1, (old,)
    return text.replace(old, new, 1)
put("t1.log", t)
b = "secpolgenerate: present\r\n" + t
put("t1b.log", b)
add = ("# === Rules for type default__ham ============\r\nallow default__ham self:ability {\r\n    nonroot\r\n"
       "    setuid\r\n    setgid\r\n    settypeid:default__ctl\r\n};\r\nallow_attach default__ham {\r\n    /proc/ham\r\n};\r\n"
       "# === Rules for type default ============\r\nallow default self:ability {\r\n    settypeid:default__ham\r\n};\r\n"
       "allow default default__ham:channel {\r\n    connect\r\n};\r\nallow default__ctl default:sim_log {\r\n    read\r\n};\r\n"
       "type default__ham;\r\nderive_type  default__ham ctl default__ctl ;\r\n")
c = one(b, "# === Rules for type qconn_t ============", add + "# === Rules for type qconn_t ============")
c = ("E3LAUNCH pid=77 ppid=70 mono_ns=1 argc=2 arg1=/data/crashlab/bin/reference result=exec\r\n"
     "HAMCALL row=e3l1 call=ham_attach entity=e3e3l1 pid=60 ok=1 errno=0\r\n"
     "=== CRASHLAB BEGIN e3_ham_log\r\nplanted HAM log line\r\n=== CRASHLAB END e3_ham_log rc=0\r\n") + c
put("t2.log", c)
put("t3.log", one(c, "=== CRASHLAB END secpol_generated_policy rc=0\r\n", ""))
put("t4.log", one(c, "    settypeid:default__ctl\r\n};", "    settypeid:default__ctl\r\n"))
put("t5.log", one(c, "=== CRASHLAB END secpol_generated_errors rc=0", "=== CRASHLAB END secpol_generated_errors rc=1"))
put("t6.log", one(c, "secpolgenerate: present\r\n", "secpolgenerate: absent\r\n"))' \
  docs/evidence/T-03b/runs/lab-20261115T183132Z/serial.log "$LT" < /dev/null || echo "   part 5's planted copies FAILED to build"
for c in "t1|as committed (no env line)|^learned=REFUSED the env section" \
  "t1b|the env line added (no statement names default__ham or default__ctl)|^learned=EMPTY kept_a=0 kept_b=0 listed_c=0 left_out=2 " \
  "t2|planted: two default__ham statements, two naming it, one naming default__ctl, two declared already, driver lines and a HAM log|^learned=OK kept_a=2 kept_b=2 listed_c=1 left_out=4 " \
  "t3|t2 with the policy section's END line removed|^learned=REFUSED .*(not ended|begins inside)" \
  "t4|t2 with one statement's }; removed|^learned=REFUSED the policy section does not parse" \
  "t5|t2 with the errors section ended rc=1|^learned=REFUSED section secpol_generated_errors ended rc=1" \
  "t6|t2 with secpolgenerate: absent|^learned=REFUSED the env section"; do
  t=${c%%|*}
  rest=${c#*|}
  what=${rest%%|*}
  want=${rest#*|}
  env -i PATH=/usr/bin:/bin python3 -I -B "$LP" --trial --serial "$LT/$t.log" --out "$LT/$t-learned.txt" \
    > "$LT/$t.out" 2>&1 < /dev/null
  rc=$?
  echo "   $t ($what): rc=$rc; $(grep -c '^keep A' "$LT/$t.out") keep A, $(grep -c '^keep B' "$LT/$t.out") keep B, $(grep -c '^list C' "$LT/$t.out") list C, $(grep -c '^left out' "$LT/$t.out") left out"
  expect "$t" "$want" "$(tail -n 1 "$LT/$t.out")"
done
echo "   t2's output:"
sed 's/^/     /' "$LT/t2.out"
echo "   t2's candidate file:"
sed 's/^/     /' "$LT/t2-learned.txt"
echo "try-e3a: $n_ok of $n_all tries gave the line they should (a try is not a record)"
