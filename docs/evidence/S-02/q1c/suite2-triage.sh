#!/bin/bash
# docs/evidence/S-02/q1c/suite2-triage.sh: S-02 NEXT 43 (R305), the triage of the full suite's run 1 before the stop
# note's commit (docs/evidence/S-02/suite-q1c2-run1-host.txt), in which python3 ended on a general protection fault.
# Run from the repository root:
#   bash docs/evidence/S-02/q1c/suite2-triage.sh > docs/evidence/S-02/q1c/suite2-run1-triage.txt
# It reads the run's records, the kernel lines copied at the time (build/s02/q1c/dmesg-segv.txt), git's objects and the
# files of 295c507. It writes its standard output and three scratch files under build/s02/q1c/ (code-at.bin,
# code-before.bin, fsck-3.txt), nothing else. Every git and python3 call runs with an environment built for it
# (env -i, R282); the home folder is never printed (the repository is written <repo>).
set -uo pipefail
[ -f docs/tasks/S-02.md ] && [ -d .git ] || { echo "suite2-triage: run it from the repository root" >&2; exit 1; }
root=$(pwd -P)
E=docs/evidence/S-02
H=$E/suite-q1c2-run1-host.txt
C=$E/suite-q1c1-host.txt
K=build/s02/q1c/dmesg-segv.txt
Q=build/s02/q1c
for f in "$H" "$C" "$K" "$Q/fsck-2.txt" build/s02/q1c1-files.sha256 build/s02/q1c2-files.sha256 \
         build/s02/suite-q1c2-run1-times.txt; do
  [ -s "$f" ] || { echo "suite2-triage: missing or empty: $f" >&2; exit 1; }
done
g() { env -i PATH=/usr/bin:/bin LC_ALL=C git -C "$root" "$@" < /dev/null; }
py() { env -i PATH=/usr/bin:/bin LC_ALL=C python3 -I -B "$@" < /dev/null; }
sha() { sha256sum < "$1" | cut -c1-64; }
dangling='^dangling (commit|tree|blob) [0-9a-f]{40}$'

echo "# S-02 NEXT 43 (R305): triage of the full suite's run 1 before the stop note's commit ($H, summary" \
     "$E/suite-q1c2-run1.txt), written by $E/q1c/suite2-triage.sh (sha256 $(sha "$E/q1c/suite2-triage.sh")) at" \
     "$(date -u +%Y-%m-%dT%H:%M:%SZ), HEAD $(g rev-parse --short=12 HEAD), python3 $(py -c 'import sys; print(sys.version.split()[0])')" \
     "(/usr/bin/python3.12 sha256 $(sha /usr/bin/python3.12)); every command read-only but its scratch files under $Q/"

echo "## 1. The failure (run 1 at 295c507 plus the untracked stop-q1c.md; host-test 16:50:49Z to 16:53:48Z; hero-test 56 PASS)"
echo "\$ tail -n 3 $H"
tail -n 3 "$H" | sed 's/^/  /'
t=test_ktrace.TestAgreePath.test_a_reply_missing_in_the_kernel_trace_disagrees
ok_re=' \.\.\. ok$'
n1=$(grep -c -E "$ok_re" "$H")
nf=$(grep -c -E '^(FAIL|ERROR):' "$H")
echo "\$ grep -c -E ' \\.\\.\\. ok\$' $H; grep -c -E '^(FAIL|ERROR):' $H"
echo "  $n1 result lines 'ok' before the crash (tests/host has 1560 tests); $nf FAIL or ERROR lines"
# The clean run 2 before 295c507 (suite-q1c1-host.txt) ran the same code as this run, but this note: how many 'ok'
# lines it printed before the test that was running at the crash, and that test's own result there.
at=$(grep -n -F "($t)" "$C" | head -1 | cut -d: -f1)
n2=$(head -n "$((at - 1))" "$C" | grep -c -E "$ok_re")
echo "\$ in $C (the clean run 2 before 295c507): the first line naming $t, and the 'ok' lines before it"
echo "  line $at: $(sed -n "${at}p" "$C")"
echo "  $n2 result lines 'ok' before it (run 1 above: $n1, $([ "$n1" = "$n2" ] && echo same || echo DIFFERENT))"

echo "## 2. The kernel's lines, copied from dmesg into $K (file time $(date -u -r "$K" +%Y-%m-%dT%H:%M:%SZ)) by"
echo "##    timeout 10 dmesg 2>/dev/null | sed -n '/traps: python3\\[16614\\]/,/CaptureCrash/p'"
sed 's/^/  /' "$K"
up=$(cut -d. -f1 /proc/uptime)
echo "  ($(wc -l < "$K") lines, sha256 $(sha "$K")); this boot of WSL started $(date -u -d "@$(( $(date +%s) - up ))" +%Y-%m-%dT%H:%M:%SZ)" \
     "(/proc/uptime), so the kernel log of the crash's boot is gone"
echo "  information: the host file's crash line names pid 17 and so does the last kernel line; the kernel's first line" \
     "names 16614 (a reading: 17 is the pid as the sandbox's own process namespace numbers it)"

echo "## 3. The faulting instruction and its address (from the Code: and register lines above)"
code=$(sed -n 's/.*Code: //p' "$K")
case "$code" in *'<'??'>'*) ;; *) echo "suite2-triage: no <..> marker in the Code: line" >&2; exit 1 ;; esac
before=${code%%<*}
after=${code#*<}; after=${after/>/}
before4=$(printf '%s\n' "$before" | awk '{print $(NF-3), $(NF-2), $(NF-1), $NF}')
py -c 'import sys; open(sys.argv[2], "wb").write(bytes.fromhex(sys.argv[1]))' "$after" "$Q/code-at.bin"
py -c 'import sys; open(sys.argv[2], "wb").write(bytes.fromhex(sys.argv[1]))' "$before4" "$Q/code-before.bin"
echo "\$ objdump -D -b binary -m i386:x86-64 -M intel $Q/code-before.bin   (the 4 bytes before the marked byte: $before4)"
objdump -D -b binary -m i386:x86-64 -M intel "$Q/code-before.bin" < /dev/null | sed -n '/^ *[0-9a-f]*:/p' | sed 's/^/  /'
echo "\$ objdump -D -b binary -m i386:x86-64 -M intel $Q/code-at.bin   (from the marked byte, where ip points: $after)"
objdump -D -b binary -m i386:x86-64 -M intel "$Q/code-at.bin" < /dev/null | sed -n '/^ *[0-9a-f]*:/p' | sed 's/^/  /'
echo "  (objdump: $(objdump --version < /dev/null | head -1))"
py -c '
import re, sys
t = open(sys.argv[1]).read()
r = dict(re.findall(r"\b(R[A-Z0-9]{1,2}): ([0-9a-f]{16})\b", t))
ip = int(re.search(r"\bip:([0-9a-f]+)", t).group(1), 16)
rdi, rbx = int(r["RDI"], 16), int(r["RBX"], 16)
top = rdi >> 47
high = [b for b in range(47, 64) if rdi >> b & 1]
print("  ip=0x%x; RBX=0x%x (ip - RBX = %d)" % (ip, rbx, ip - rbx))
print("  RDI=0x%016x: bits 47-63 = 0x%05x; an x86-64 address is canonical only when they are all 0 or all 1: %s"
      % (rdi, top, "canonical" if top in (0, 0x1ffff) else "NOT canonical"))
low = rdi & ((1 << 47) - 1)
r09 = int(r["R09"], 16)
print("  bits set at 47 and above: %s; RDI with them cleared: 0x%016x; R09=0x%x, %d bytes from it"
      % (", ".join(str(b) for b in high) or "none", low, r09, abs(r09 - low)))
' "$K"

echo "## 4. The repository's objects and the committed files"
echo "\$ git -C <repo> fsck --full --no-progress > $Q/fsck-2.txt   (the earlier session, 16:54Z, right after run 1; GIT_* variables removed)"
echo "  $(wc -l < "$Q/fsck-2.txt") lines, $(grep -v -c -E "$dangling" "$Q/fsck-2.txt") of another form than 'dangling commit|tree|blob <id>'" \
     "(that session's command printed 'fsck rc=0 non-dangling lines: 0'; the file does not hold the status)"
echo "\$ env -i PATH=/usr/bin:/bin LC_ALL=C timeout 900 git -C <repo> fsck --full --no-progress > $Q/fsck-3.txt 2>&1   (this run)"
env -i PATH=/usr/bin:/bin LC_ALL=C timeout 900 git -C "$root" fsck --full --no-progress > "$Q/fsck-3.txt" 2>&1 < /dev/null
rc=$?
echo "  rc=$rc; $(wc -l < "$Q/fsck-3.txt") lines, $(grep -v -c -E "$dangling" "$Q/fsck-3.txt") of another form than 'dangling commit|tree|blob <id>'"
echo "\$ env -i PATH=/usr/bin:/bin LC_ALL=C python3 -I -B host/src_stamp.py tracked <repo>   (every tracked file against HEAD's blob)"
py host/src_stamp.py tracked "$root" 2>&1 | sed 's/^/  /'
echo "\$ for each line of build/s02/q1c1-files.sha256 (recorded before 295c507's suite run 2): the sha256 of git show 295c507:<path>"
bad=0; n=0
while read -r h p; do
  n=$((n + 1))
  b=$(g show "295c507:$p" | sha256sum | cut -c1-64)
  [ "$b" = "$h" ] || { echo "  DIFFERS: $p"; bad=1; }
done < build/s02/q1c1-files.sha256
echo "  $n files: $([ "$bad" = 0 ] && echo 'all equal' || echo 'DIFFER')"
echo "\$ for each file of commit 295c507 (git show --name-only --format= 295c507): its blob's sha256 against the working file's"
bad=0; n=0
while read -r p; do
  n=$((n + 1))
  b=$(g show "295c507:$p" | sha256sum | cut -c1-64)
  [ -f "$p" ] && [ "$b" = "$(sha "$p")" ] || { echo "  DIFFERS: $p"; bad=1; }
done < <(g show --name-only --format= 295c507)
echo "  $n files: $([ "$bad" = 0 ] && echo 'all equal' || echo 'DIFFER')"
echo "\$ cat build/s02/q1c2-files.sha256 build/s02/suite-q1c2-run1-times.txt   (the note run 1 had, checked after it)"
cat build/s02/q1c2-files.sha256 build/s02/suite-q1c2-run1-times.txt | sed 's/^/  /'

echo "## 5. The owner's machine check after run 1 (2026-11-28, the owner's words)"
echo '  "I checked the machine. git fsck --full shows no errors (dangling objects only), Windows logged no WHEA hardware'
echo '  events, my RAM runs EXPO and passed memtest when I bought it in the summer. I'"'"'m keeping EXPO on."'
echo "  The lead's machine-fault rule R305 (docs/tasks/S-02.md, CLAUDE.md; commit 71a227b): the faulted run is rerun once,"
echo "  both runs are recorded, and the commit waits for a clean run."

echo "## 6. Reading"
echo "  Two faults of the kinds R305 names, in two suite runs on 2026-11-28: before 295c507, a git clone read a corrupt"
echo "  pack stream (zlib 'incorrect data check'; q1c/suite-run1-triage.txt); here, python3 crashed. The faulting"
echo "  instruction loads through RDI, which is not a canonical x86-64 address, so the processor raised a general"
echo "  protection fault (section 3); it is the first instruction after an endbr64 at RBX (ip - RBX = 4), which reads as"
echo "  a function entered through RBX and faulting on its first load through its first argument. RDI has one bit set"
echo "  above bit 46 (bit 62); without it, RDI lies in the same region as R09 (section 3). One flipped bit in memory fits"
echo "  that, as a reading, not shown. The test that was running passed in the clean run before 295c507 on the same"
echo "  code, after the same number of 'ok' lines (section 1). The cause is UNVERIFIED: these records do not rule out a"
echo "  fault in python3.12 or in the code the test ran. WSL captured a crash dump (section 2, last line); it was not"
echo "  looked at, and where WSL keeps it is UNVERIFIED. Nothing in the lab or the tests was changed; per R305 the whole"
echo "  suite runs once more before the commit (run 2)."
