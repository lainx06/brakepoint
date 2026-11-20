#!/bin/bash
# THROWAWAY, NOT PRODUCT CODE. S-01 part 1 (R181, R209): QEMU record/replay of the lab's logblock matrix image, in a
# scratch folder outside the repository. It is not the lab's run script and writes nothing into the repository.
#
# Usage, from the repository root, in a plain Ubuntu terminal (not the sandbox, not VS Code's terminal):
#   bash ~/s01-scratch/bin/s01-rr.sh setup            copy the image into ~/s01-scratch/image and check every hash
#   bash ~/s01-scratch/bin/s01-rr.sh N                normal: the run script's QEMU line (-smp 2, no icount)
#   bash ~/s01-scratch/bin/s01-rr.sh N1               as N with -smp 1 (R209 Q2)
#   bash ~/s01-scratch/bin/s01-rr.sh R1 | R2          record (-smp 1, icount, rr=record, blkreplay)
#   bash ~/s01-scratch/bin/s01-rr.sh P1 | P2          replay R1 | R2 (rr=replay)
#   bash ~/s01-scratch/bin/s01-rr.sh compare R1 P1    recorded vs replayed: raw serial log, every section, M5.kev
#   bash ~/s01-scratch/bin/s01-rr.sh decode           traceprinter on R1's M5.kev (needs the QNX env); simd's base
#   bash ~/s01-scratch/bin/s01-rr.sh G                replay R1 under gdb (stdio pipe), one reverse-continue
# S01_RNG=random|builtin|none (record steps only; default random, the run script's): R209 Q1's fallbacks
# (builtin = -object rng-builtin with -seed 1; none = no virtio-rng). A replay uses its recording's choice.
#
# Rules kept (CLAUDE.md): no stdin read (every child gets </dev/null); every QEMU and gdb under `timeout`; QEMU stopped by
# guest power-off, then the monitor's quit, then kill by its own pidfile, never pkill; no network (-nic none); no
# sudo; nothing deleted; a step's folder is never reused (rename it to repeat a step); the image copies are hashed before
# and after every run against the committed run's manifest.
set -euo pipefail

SCR=$HOME/s01-scratch
[ -n "${HOME:-}" ] && [ "$SCR" != /s01-scratch ] || { echo "s01-rr: HOME is not set" >&2; exit 1; }
REF_RUN=docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z   # the committed run this image produced
QEMU=/usr/bin/qemu-system-x86_64
END_MARKER='=== CRASHLAB DONE'
die() { echo "s01-rr: $*" >&2; exit 1; }
say() { echo "s01-rr: $*"; }
scrub() { sed -e "s#${HOME}#~#g"; }

[ -f host/serial_dump.py ] && [ -f docs/tasks/S-01.md ] && [ -f "$REF_RUN/deploy-manifest.txt" ] \
  || die "run me from the repository root"
REPO=$(pwd -P)
MANIFEST=$REF_RUN/deploy-manifest.txt
IMG=$SCR/image
step=${1:-}
[ -n "$step" ] || die "usage: see the header of this script"

lock_sha=$(sed -n 's/^qemu-system-x86_64 sha256=\([0-9a-f]\{64\}\) .*/\1/p' locks/host-tools.lock)
check_qemu() {
  [ "$(sha256sum "$QEMU" | cut -d' ' -f1)" = "$lock_sha" ] || die "$QEMU differs from locks/host-tools.lock"
}
image_hashes_ok() {   # the three image files in $IMG against the committed run's manifest (paths output/...)
  local f want got
  for f in ifs.bin disk-qemu.vmdk disk-qemu; do
    want=$(awk -v p="output/$f" '$2 == p {print $1}' "$MANIFEST")
    [ -n "$want" ] && [ -s "$IMG/$f" ] || return 1
    got=$(sha256sum "$IMG/$f" | cut -d' ' -f1)
    [ "$got" = "$want" ] || return 1
  done
}
resources_ok() {
  local avail_kb mem_kb
  avail_kb=$(df -Pk "$SCR" | awk 'NR == 2 {print $4}')
  mem_kb=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
  say "free disk under ~/s01-scratch: $((avail_kb / 1024 / 1024)) GiB; memory available: $((mem_kb / 1024 / 1024)) GiB"
  [ "$avail_kb" -ge $((10 * 1024 * 1024)) ] || die "less than 10 GiB free under $SCR"
  [ "$mem_kb" -ge $((4 * 1024 * 1024)) ] || die "less than 4 GiB of memory available"
  ! pgrep -x qemu-system-x86 > /dev/null || die "a QEMU is already running (pgrep -x qemu-system-x86); stop it first"
}

# ---- setup ------------------------------------------------------------------------------------------------------
if [ "$step" = setup ]; then
  check_qemu
  mkdir -p "$SCR/bin" "$SCR/runs"
  [ ! -e "$IMG" ] || die "$IMG exists already (setup runs once)"
  mkdir -p "$IMG"
  ( cd build/image && python3 -I "$REPO/host/vmdk_extents.py" output/disk-qemu.vmdk ) > "$SCR/extents.txt"
  [ "$(cat "$SCR/extents.txt")" = output/disk-qemu ] || die "the disk descriptor names other extents: $(cat "$SCR/extents.txt")"
  for f in ifs.bin disk-qemu.vmdk disk-qemu; do cp --sparse=always "build/image/output/$f" "$IMG/$f"; done
  image_hashes_ok || die "the image copies differ from $MANIFEST"
  { echo "image copies in ~/s01-scratch/image, each equal to $MANIFEST:"; ( cd "$IMG" && sha256sum ifs.bin disk-qemu.vmdk disk-qemu ); \
    echo "qemu: $QEMU sha256=$lock_sha ($("$QEMU" --version </dev/null | head -1))"; } | tee "$SCR/setup.txt"
  exit 0
fi

# ---- compare -------------------------------------------------------------------------------------------------------
sections_sha() {   # one line per CRASHLAB section of a condensed serial log: name sha256 (CR stripped)
  python3 -I -c '
import hashlib, sys
cur, buf = None, []
for raw in open(sys.argv[1], "rb").read().split(b"\n"):
    l = raw.rstrip(b"\r")
    if l.startswith(b"=== CRASHLAB BEGIN "):
        cur, buf = l.split(b" ")[3].decode(), []
    elif l.startswith(b"=== CRASHLAB END ") and cur is not None:
        print(cur, hashlib.sha256(b"\n".join(buf) + b"\n").hexdigest(), len(buf)); cur = None
    elif cur is not None:
        buf.append(l)
' "$1"
}
if [ "$step" = compare ]; then
  a=$SCR/runs/${2:?compare needs two steps}; b=$SCR/runs/${3:?compare needs two steps}
  for d in "$a" "$b"; do
    for f in serial.raw.log serial.log ktrace/M5.kev; do
      [ -s "$d/$f" ] || die "$d/$f is missing or empty: nothing to compare"
    done
  done
  for f in serial.raw.log serial.log ktrace/M5.kev; do
    sa=$(stat -c %s "$a/$f"); sb=$(stat -c %s "$b/$f")
    if cmp -s "$a/$f" "$b/$f"; then r=IDENTICAL; else r=DIFFERENT; fi
    echo "$f: $r ($2 $sa bytes $(sha256sum "$a/$f" | cut -c1-64); $3 $sb bytes $(sha256sum "$b/$f" | cut -c1-64))"
  done
  diff <(sections_sha "$a/serial.log") <(sections_sha "$b/serial.log") > /dev/null \
    && echo "sections: every section IDENTICAL ($(sections_sha "$a/serial.log" | wc -l) sections)" \
    || { echo "sections: DIFFERENT:"; diff <(sections_sha "$a/serial.log") <(sections_sha "$b/serial.log") || true; }
  exit 0
fi

# ---- decode (R1's M5.kev; needs the licensed traceprinter: run `. ~/qnx800/qnxsdp-env.sh` first) ------------------
SIMD_ELF=build/image/stage/bin/simd
if [ "$step" = decode ]; then
  d=$SCR/runs/R1; out=$SCR/runs/decode
  [ ! -e "$out" ] || die "$out exists already"
  [ -n "${QNX_HOST:-}" ] && [ -x "$QNX_HOST/usr/bin/traceprinter" ] || die "no traceprinter: run . ~/qnx800/qnxsdp-env.sh first"
  [ -s "$d/ktrace/M5.kev" ] || die "R1 has no ktrace/M5.kev"
  grep -q '^row=M5 .* match=yes ' "$d/ktrace.txt" || die "R1's ktrace.txt has no M5 row with match=yes"
  mkdir -p "$out"
  tp=$QNX_HOST/usr/bin/traceprinter
  for pass in 1 2; do
    timeout 300 "$tp" -f "$d/ktrace/M5.kev" -o "$out/M5.pass$pass.txt" </dev/null > "$out/M5.pass$pass.console" 2>&1 \
      || die "traceprinter failed (pass $pass; see $out/M5.pass$pass.console)"
    [ -s "$out/M5.pass$pass.txt" ] || die "traceprinter wrote nothing (pass $pass)"
  done
  cmp -s "$out/M5.pass1.txt" "$out/M5.pass2.txt" || die "two decodes differ"
  set +e
  python3 -I - "$out/M5.pass1.txt" "$SIMD_ELF" > "$out/simd-base.txt" <<'PY'
import struct, sys
# simd's text mapping in M5's trace: the SYSTEM MMAP event of /data/crashlab/bin/simd with offset 0 and PROT_EXEC.
blocks, cur = [], None
for line in open(sys.argv[1], encoding="latin-1"):
    if line.startswith("t:0x"):
        cur = {"head": line.split()[2:4]}
        blocks.append(cur)
    elif cur is not None and ":" in line:
        k, v = line.strip().split(":", 1)
        cur[k] = v
hits = [b for b in blocks if b["head"][:1] == ["SYSTEM"] and b["head"][1:2] == [":MMAP"]
        and b.get("path") == "/data/crashlab/bin/simd" and b.get("offset") == "0x0000000000000000"
        and int(b.get("prot", "0x0"), 16) & 0x400]
if len(hits) != 1:
    print("result=refused reason=%d text mappings of simd found (need exactly 1)" % len(hits))
    sys.exit(3)
base = int(hits[0]["vaddr"], 16)
# on_tick's offset and its first 8 bytes, from simd's ELF (first PT_LOAD at offset 0, vaddr 0: file offset = vaddr)
b = open(sys.argv[2], "rb").read()
shoff, = struct.unpack_from("<Q", b, 0x28); esz, num, strx = struct.unpack_from("<HHH", b, 0x3a)
sh = [struct.unpack_from("<IIQQQQIIQQ", b, shoff + i * esz) for i in range(num)]
sym = next(s for s in sh if s[1] == 2)            # SHT_SYMTAB
strtab = sh[sym[6]]
val = None
for i in range(sym[5] // 24):
    nm, info, other, shn, value, size = struct.unpack_from("<IBBHQQ", b, sym[4] + i * 24)
    s0 = strtab[4] + nm
    if b[s0:b.index(b"\0", s0)] == b"on_tick":
        val = value
if val is None or val >= int(hits[0]["len"], 16):
    print("result=refused reason=on_tick not found inside the text mapping"); sys.exit(3)
first8 = struct.unpack_from("<Q", b, val)[0]
print("result=ok simd_pid=%s text_vaddr=0x%x text_len=%s on_tick_offset=0x%x on_tick_vaddr=0x%x first8_le=0x%016x"
      % (hits[0].get("pid"), base, hits[0]["len"], val, base + val, first8))
PY
  rc=$?
  set -e
  { echo "traceprinter=$(echo "$tp" | scrub) sha256=$(sha256sum "$tp" | cut -c1-64)"; \
    echo "kev=R1/ktrace/M5.kev bytes=$(stat -c %s "$d/ktrace/M5.kev") sha256=$(sha256sum "$d/ktrace/M5.kev" | cut -c1-64)"; \
    echo "text_sha256=$(sha256sum "$out/M5.pass1.txt" | cut -c1-64) second_pass=identical"; \
    echo "simd_elf=$SIMD_ELF sha256=$(sha256sum "$SIMD_ELF" | cut -c1-64)"; cat "$out/simd-base.txt"; } | tee "$out/decode.txt"
  exit "$rc"
fi

# ---- the QEMU steps ------------------------------------------------------------------------------------------------
case "$step" in
  N|N1) kind=normal; tmo=1500 ;;
  R1|R2) kind=record; tmo=3600 ;;
  P1|P2) kind=replay; tmo=3600; rec=$SCR/runs/R${step#P} ;;
  G) kind=gdb; tmo=10800; rec=$SCR/runs/R1 ;;
  *) die "unknown step $step" ;;
esac
check_qemu
[ -d "$IMG" ] || die "run setup first"
image_hashes_ok || die "the image copies in $IMG differ from $MANIFEST"
D=$SCR/runs/$step
[ ! -e "$D" ] || die "$D exists already: rename it (mv) to repeat this step"
resources_ok
grep -qx 'tcg' locks/accel || die "locks/accel is not tcg"

rng=${S01_RNG:-random}
if [ "$kind" = replay ] || [ "$kind" = gdb ]; then
  [ -s "$rec/replay.bin" ] && [ -s "$rec/rng.txt" ] || die "$rec has no recording"
  rng=$(cat "$rec/rng.txt")
fi
case "$rng" in
  random)  rng_args=(-object rng-random,filename=/dev/urandom,id=rng0 -device virtio-rng-pci,rng=rng0) ;;
  builtin) rng_args=(-object rng-builtin,id=rng0 -device virtio-rng-pci,rng=rng0 -seed 1) ;;
  none)    rng_args=() ;;
  *) die "S01_RNG must be random, builtin or none" ;;
esac
[ "$kind" != normal ] || [ "$rng" = random ] || die "N and N1 always use the run script's RNG"

mkdir -p "$D/tmp"
disk_rr=(-drive "file=$IMG/disk-qemu.vmdk,format=vmdk,if=none,snapshot=on,id=img-direct"
         -drive "driver=blkreplay,if=none,image=img-direct,id=img-blkreplay" -device ide-hd,drive=img-blkreplay)
case "$step" in
  N)  core=(-smp 2 -m 1G -accel tcg -cpu max -drive "file=$IMG/disk-qemu.vmdk,format=vmdk,if=ide,id=drv0,snapshot=on") ;;
  N1) core=(-smp 1 -m 1G -accel tcg -cpu max -drive "file=$IMG/disk-qemu.vmdk,format=vmdk,if=ide,id=drv0,snapshot=on") ;;
  R*) core=(-smp 1 -m 1G -accel tcg -cpu max -icount "shift=auto,rr=record,rrfile=$D/replay.bin" "${disk_rr[@]}") ;;
  P*|G) core=(-smp 1 -m 1G -accel tcg -cpu max -icount "shift=auto,rr=replay,rrfile=$rec/replay.bin" "${disk_rr[@]}") ;;
esac
common=(-kernel "$IMG/ifs.bin" -nic none -no-reboot -pidfile "$D/qemu.pid" "${rng_args[@]}" -display none
        -serial "file:$D/serial.raw.log")
if [ "$kind" = gdb ]; then
  qcmd=("$QEMU" "${core[@]}" "${common[@]}" -monitor none -gdb stdio -S)
else
  qcmd=("$QEMU" "${core[@]}" "${common[@]}" -monitor "unix:$D/mon.sock,server,nowait")
fi
echo "$rng" > "$D/rng.txt"
{ printf 'qemu:'; printf ' %q' "${qcmd[@]}"; echo; } | scrub > "$D/command.txt"
{ echo "step=$step kind=$kind rng=$rng timeout_s=$tmo"; echo "qemu_version=$("$QEMU" --version </dev/null | head -1)";
  echo "qemu_sha256=$lock_sha"; echo "accel=tcg"; echo "host_os=$(uname -srm)"; \
  grep -h '^sdp_version' "$REF_RUN/env.txt"; echo "image=the committed run $REF_RUN's (manifest hashes checked)"; } \
  | scrub > "$D/env.txt"
cp "$MANIFEST" "$D/deploy-manifest.txt"
say "$step: $(cat "$D/command.txt")"

stop_how=''
start_ns=$(date +%s%N)
if [ "$kind" = gdb ]; then
  base_line=$(grep '^result=ok ' "$SCR/runs/decode/simd-base.txt" 2>/dev/null) || die "run decode first (no simd base)"
  addr=$(sed -n 's/.* on_tick_vaddr=\(0x[0-9a-f]*\) .*/\1/p' <<< "$base_line")
  first8=$(sed -n 's/.* first8_le=\(0x[0-9a-f]*\)$/\1/p' <<< "$base_line")
  [ -n "$addr" ] && [ -n "$first8" ] || die "simd-base.txt is malformed"
  remote=$(printf ' %q' env "TMPDIR=$D/tmp" "${qcmd[@]}")
  cat > "$D/cmds.gdb" <<GDB
set pagination off
set confirm off
target remote | exec$remote
echo == connected\n
monitor info replay
break *$addr if *(unsigned long long *)\$pc == $first8
continue
echo == hit 1\n
info registers rip
x/16xb \$pc
monitor info replay
continue
echo == hit 2\n
info registers rip
x/16xb \$pc
monitor info replay
reverse-continue
echo == after reverse-continue\n
info registers rip
x/16xb \$pc
monitor info replay
monitor quit
GDB
  scrub < "$D/cmds.gdb" > "$D/cmds.gdb.txt"
  set +e
  /usr/bin/time -v -o "$D/time.txt" timeout --kill-after=30 "$tmo" gdb -batch -nx -x "$D/cmds.gdb" </dev/null \
    > "$D/gdb.log" 2>&1
  qrc=$?
  set -e
  stop_how=gdb-batch-ended
  qp=$(cat "$D/qemu.pid" 2>/dev/null || true)
  if [[ "$qp" =~ ^[0-9]+$ ]] && kill -0 "$qp" 2>/dev/null; then kill "$qp" 2>/dev/null || true; stop_how="$stop_how; qemu killed by pidfile"; fi
else
  TMPDIR=$D/tmp /usr/bin/time -v -o "$D/time.txt" timeout --kill-after=30 "$tmo" "${qcmd[@]}" </dev/null \
    > "$D/qemu.stdout" 2> "$D/qemu.stderr" &
  tpid=$!
  alive() { kill -0 "$tpid" 2>/dev/null; }
  while alive && ! grep -q "^$END_MARKER" "$D/serial.raw.log" 2>/dev/null; do sleep 1; done
  for _ in $(seq 60); do alive || break; sleep 1; done
  if ! alive; then
    stop_how=guest
  else
    python3 -I -c '
import socket, sys
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.settimeout(5); s.connect(sys.argv[1]); s.sendall(b"quit\n"); s.close()
' "$D/mon.sock" </dev/null 2>/dev/null && stop_how=monitor-quit || true
    for _ in $(seq 15); do alive || break; sleep 1; done
    if alive; then
      qp=$(cat "$D/qemu.pid" 2>/dev/null || true)
      [[ "$qp" =~ ^[0-9]+$ ]] && kill "$qp" 2>/dev/null || true
      stop_how=killed-by-pidfile
    fi
  fi
  set +e; wait "$tpid"; qrc=$?; set -e
fi
end_ns=$(date +%s%N)
wall=$(( (end_ns - start_ns) / 1000000 ))
image_hashes_ok && img_after=OK || img_after=CHANGED
marker=$(grep -c "^$END_MARKER" "$D/serial.raw.log" 2>/dev/null || true)

dump_rc=skipped
if [ -s "$D/serial.raw.log" ]; then
  set +e
  python3 -I host/serial_dump.py --raw "$D/serial.raw.log" --manifest "$D/deploy-manifest.txt" --out "$D/serial.log" \
    --report "$D/dumps.txt" --kev-dir "$D/ktrace" --ktrace-report "$D/ktrace.txt" </dev/null > "$D/serial_dump.out" 2>&1
  dump_rc=$?
  set -e
fi
tests=$(tr -d '\r' < "$D/serial.raw.log" 2>/dev/null | grep -E '^TESTS ' | head -1 || true)
rss=$(sed -n 's/^\tMaximum resident set size (kbytes): //p' "$D/time.txt" 2>/dev/null || true)
{
  echo "step=$step kind=$kind rng=$rng exit=$qrc stopped_by=$stop_how wall_ms=$wall max_rss_kb=${rss:-?}"
  echo "end_marker_lines=${marker:-0} serial_dump_rc=$dump_rc image_after=$img_after"
  echo "tests=${tests:-none}"
  for f in serial.raw.log serial.log ktrace/M5.kev replay.bin; do
    [ -e "$D/$f" ] && echo "file $f bytes=$(stat -c %s "$D/$f") sha256=$(sha256sum "$D/$f" | cut -c1-64)"
  done
  [ "$kind" = record ] && echo "file replay.bin (recording) bytes=$(stat -c %s "$D/replay.bin" 2>/dev/null || echo none)"
  [ -s "$D/qemu.stderr" ] && { echo "qemu stderr (first 20 lines):"; head -20 "$D/qemu.stderr" | scrub; }
  [ "$kind" = gdb ] && { echo "gdb log (the lines that matter):"; grep -E '^== |^rip|^0x|Breakpoint|Replay|instruction|reverse|No more|Error|error|warning' "$D/gdb.log" | scrub | head -60; }
  true
} | tee "$D/summary.txt"
