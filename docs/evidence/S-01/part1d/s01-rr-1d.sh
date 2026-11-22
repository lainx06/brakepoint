#!/bin/bash
# THROWAWAY, NOT PRODUCT CODE. S-01 part 1b (R213, R214): QEMU record/replay of the lab's logblock matrix image at fixed
# icount shifts, in a scratch folder outside the repository. A copy of part 1's s01-rr.sh (unchanged, still the record
# of part 1) with the part-1b changes. It is not the lab's run script and writes nothing into the repository.
#
# QCOW2 COPY (S-01 part 1b finish, the lead's ruling 2 after F2): s01-rr-1b.sh plus a qcow2 copy of the disk for the
# snapshot steps. Ssauto failed with "The vmdk format used by node ... does not support live migration" / "Could not
# create snapshot for icount record". New steps, nothing else changes:
#   qsetup               convert disk-qemu.vmdk to ~/s01-scratch/image-q/disk-qemu.qcow2 and check that its contents
#                        are the vmdk's (qemu-img compare, virtual sizes, the raw contents' SHA-256); records the hashes
#   Ssautoq | Qsautoq    Ssauto | Qsauto with the overlay's backing file the qcow2 copy instead of the vmdk
#   G Ssautoq            G on Ssautoq
# Every snapshot step also lists the overlay's snapshots (qemu-img snapshot -l) into snapshots.txt.
#
# PART 1c COPY (R216): s01-rr-1b-q.sh with no sleep option on any QEMU line (sleep=off stopped the image finding its
# disk) and new step names, "n" for "no sleep option":
#   qsetup                      as in s01-rr-1b-q.sh
#   Snautoq | Qnautoq | G Snautoq   F3: the snapshot record on the qcow2 copy, its replay, the reverse step
#   Rn0 Rn1 Rn2 (Rn<S>b, Rn<S>c) | Pn...   F4: records at a fixed shift | their replays
#   completed STEP              PASS-style check: end marker, TEST M1-M5 once each, one "TESTS total=5" line
#   sweep                       F4 in one step: Rn0-Rn2, a replay and compare only for a completed record, health,
#                               the candidate (s01-1b.py select), then B3 for it (R214, R216)
# Every s-named step (Rs*, Ps*, Ss*, Qs*) and chain are refused here: they are the sleep=off runs' names.
#
# PART 1d COPY (R217 carry-over, run under P-01 item 5): s01-rr-1c.sh plus three steps, nothing else changes:
#   Sn2q | Qn2q | G Sn2q        the snapshot record at shift 2 on the qcow2 copy, its replay, the reverse step
#                               (Snautoq / Qnautoq / G Snautoq with the shift 2 instead of auto)
# compare, health and decode take the new names as they are. G accepts only Sn2q here (G Snautoq ran in part 1c).
# One message changed: chain's refusal no longer spells the option (run-block.sh refuses that text anywhere).
#
# Usage, from the repository root, in a plain Ubuntu terminal (not the sandbox, not VS Code's terminal):
#   bash ~/s01-scratch/bin/s01-rr-1b.sh N1b | N1c        normal, -smp 1: exactly part 1's N1 line (the baseline, B1)
#   bash ~/s01-scratch/bin/s01-rr-1b.sh baseline         the selection limits from N1, N1b, N1c (R214 Q1 (b))
#   bash ~/s01-scratch/bin/s01-rr-1b.sh Rs<S>[b|c]       record at shift S (0, 1, 2 or auto), -smp 1
#   bash ~/s01-scratch/bin/s01-rr-1b.sh Ps<S>[b|c]       replay Rs<S>[b|c]
#   bash ~/s01-scratch/bin/s01-rr-1b.sh Ss<S> | Qs<S>    record with rrsnapshot=init on a qcow2 overlay | replay it
#   bash ~/s01-scratch/bin/s01-rr-1b.sh compare A B      recorded vs replayed: raw serial log, every section, M5.kev
#   bash ~/s01-scratch/bin/s01-rr-1b.sh health STEP      H0-H3 of a step (s01-1b.py), frozen and selection limits
#   bash ~/s01-scratch/bin/s01-rr-1b.sh decode REC       traceprinter on REC's M5.kev (needs the QNX env)
#   bash ~/s01-scratch/bin/s01-rr-1b.sh G REC            replay REC (an Ss step) under gdb, one reverse-continue
#   bash ~/s01-scratch/bin/s01-rr-1b.sh chain            B2, the two-CPU item, B3 and B4 as one block (R214)
# S01_DRYRUN=1 prints what a step would run (QEMU, qemu-img and gdb lines) and creates nothing.
# The shift comes from the step name and is written to shift.txt; a replay takes its recording's shift and RNG.
#
# Rules kept (CLAUDE.md): no stdin read (every child gets </dev/null); every QEMU, qemu-img, traceprinter and gdb under
# `timeout`; QEMU stopped by guest power-off, then the monitor's quit, then kill by its own pidfile, never pkill; no
# network (-nic none); no sudo; nothing deleted; a step's folder is never reused (rename it to repeat a step); the image
# copies are hashed before and after every run against the committed run's manifest.
set -euo pipefail

SCR=$HOME/s01-scratch
[ -n "${HOME:-}" ] && [ "$SCR" != /s01-scratch ] || { echo "s01-rr-1b: HOME is not set" >&2; exit 1; }
REF_RUN=docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z   # the committed run this image produced
PRERUN=docs/evidence/S-01/prerun-part1b.md                          # holds the committed selection limits (R214)
QEMU=/usr/bin/qemu-system-x86_64
QEMU_IMG=/usr/bin/qemu-img
QEMU_IMG_SHA=634320b91165669917123e8e79cce1c4d00cee0a4aa4d662d7c0a8186479b3fb   # not in locks/host-tools.lock (R214 Q4)
PY=/usr/bin/python3
GDB=/usr/bin/gdb
DRY=${S01_DRYRUN:-}
BIN=$SCR/bin
[ -z "$DRY" ] || BIN=${S01_BIN:-$BIN}   # a dry run may name another folder holding the two scripts (the sandbox's trial)
TOOL=$BIN/s01-1b.py
TOOL_SHA=2958bd0ace428350d55fce5699273a367e4b19dab226de1c15d88599cbb3b4ef
SELF=$BIN/s01-rr-1d.sh
END_MARKER='=== CRASHLAB DONE'
die() { echo "s01-rr-1b: $*" >&2; exit 1; }
say() { echo "s01-rr-1b: $*"; }
scrub() { sed -e "s#${HOME}#~#g"; }

[ -f host/serial_dump.py ] && [ -f docs/tasks/S-01.md ] && [ -f "$REF_RUN/deploy-manifest.txt" ] \
  || die "run me from the repository root"
MANIFEST=$REF_RUN/deploy-manifest.txt
IMG=$SCR/image
IMGQ=$SCR/image-q                 # qsetup's qcow2 copy of the vmdk image (never part of the original image folder)
QBASE=$IMGQ/disk-qemu.qcow2
step=${1:-}
[ -n "$step" ] || die "usage: see the header of this script"
[ "$(sha256sum "$TOOL" 2>/dev/null | cut -d' ' -f1)" = "$TOOL_SHA" ] || die "$TOOL is missing or is not the committed copy"

lock_sha=$(sed -n 's/^qemu-system-x86_64 sha256=\([0-9a-f]\{64\}\) .*/\1/p' locks/host-tools.lock)
check_qemu() {
  [ "$(sha256sum "$QEMU" | cut -d' ' -f1)" = "$lock_sha" ] || die "$QEMU differs from locks/host-tools.lock"
}
check_qemu_img() {
  [ "$(sha256sum "$QEMU_IMG" | cut -d' ' -f1)" = "$QEMU_IMG_SHA" ] || die "$QEMU_IMG is not the one this script names"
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
committed_limits() {   # the one HEALTH-LIMITS line of $PRERUN, which must be committed and unchanged (R214 Q1)
  local n
  ! env | grep -q '^GIT_' || die "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"
  git ls-files --error-unmatch "$PRERUN" > /dev/null 2>&1 || return 1
  git diff --quiet HEAD -- "$PRERUN" || die "$PRERUN differs from the commit: the limits must be committed (R214)"
  n=$(grep -c '^HEALTH-LIMITS ' "$PRERUN" || true)
  [ "$n" = 1 ] || return 1
  sed -n 's/^HEALTH-LIMITS \([a-z_=0-9,]*\)$/\1/p' "$PRERUN"
}

# ---- compare (its own folder runs/compare-A-B) ---------------------------------------------------------------------
sections_sha() {   # one line per CRASHLAB section of a condensed serial log: name sha256 (CR stripped)
  "$PY" -I -c '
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
  an=${2:?compare needs two steps}; bn=${3:?compare needs two steps}
  a=$SCR/runs/$an; b=$SCR/runs/$bn; out=$SCR/runs/compare-$an-$bn
  [ -z "$DRY" ] || { say "dry run: would compare $an and $bn into $(echo "$out" | scrub)"; exit 0; }
  [ ! -e "$out" ] || die "$out exists already"
  mkdir -p "$out"
  {
    verdict=IDENTICAL
    for d in "$a" "$b"; do
      for f in serial.raw.log serial.log ktrace/M5.kev; do
        [ -s "$d/$f" ] || { echo "missing or empty: $(basename "$d")/$f"; verdict=INCONCLUSIVE; }
      done
    done
    if [ "$verdict" = IDENTICAL ]; then
      for f in serial.raw.log serial.log ktrace/M5.kev; do
        sa=$(stat -c %s "$a/$f"); sb=$(stat -c %s "$b/$f")
        if cmp -s "$a/$f" "$b/$f"; then r=IDENTICAL; else r=DIFFERENT; verdict=DIFFERENT; fi
        echo "$f: $r ($an $sa bytes $(sha256sum "$a/$f" | cut -c1-64); $bn $sb bytes $(sha256sum "$b/$f" | cut -c1-64))"
      done
      if diff <(sections_sha "$a/serial.log") <(sections_sha "$b/serial.log") > /dev/null; then
        echo "sections: every section IDENTICAL ($(sections_sha "$a/serial.log" | wc -l) sections)"
      else
        echo "sections: DIFFERENT:"; diff <(sections_sha "$a/serial.log") <(sections_sha "$b/serial.log") || true
        verdict=DIFFERENT
      fi
    fi
    echo "compare=$verdict $an $bn"
  } | tee "$out/summary.txt"
  grep -q '^compare=IDENTICAL ' "$out/summary.txt"
  exit $?
fi

# ---- health (its own folder runs/health-STEP) -----------------------------------------------------------------------
if [ "$step" = health ]; then
  sn=${2:?health needs a step}; out=$SCR/runs/health-$sn
  [ -z "$DRY" ] || { say "dry run: would judge H0-H3 of $sn into $(echo "$out" | scrub)"; exit 0; }
  [ ! -e "$out" ] || die "$out exists already"
  lim=$(committed_limits) || lim=''
  mkdir -p "$out"
  if [ -n "$lim" ]; then
    "$PY" -I -B "$TOOL" health --limits "$lim" "$SCR/runs/$sn" </dev/null | scrub | tee "$out/summary.txt"
  else
    "$PY" -I -B "$TOOL" health "$SCR/runs/$sn" </dev/null | scrub | tee "$out/summary.txt"
  fi
  exit "${PIPESTATUS[0]}"
fi

# ---- baseline (B1; its own folder runs/baseline) ---------------------------------------------------------------------
if [ "$step" = baseline ]; then
  out=$SCR/runs/baseline
  [ ! -e "$out" ] || die "$out exists already"
  mkdir -p "$out"
  set +e
  "$PY" -I -B "$TOOL" baseline "$SCR/runs/N1" "$SCR/runs/N1b" "$SCR/runs/N1c" </dev/null 2>&1 | scrub \
    | tee "$out/summary.txt"
  rc=${PIPESTATUS[0]}
  set -e
  exit "$rc"
fi

# ---- decode REC (its own folder runs/decode-REC; needs the licensed traceprinter: . ~/qnx800/qnxsdp-env.sh) --------
SIMD_ELF=build/image/stage/bin/simd
if [ "$step" = decode ]; then
  rn=${2:?decode needs a recording}; d=$SCR/runs/$rn; out=$SCR/runs/decode-$rn
  [ -z "$DRY" ] || { say "dry run: would run traceprinter twice on $rn/ktrace/M5.kev into $(echo "$out" | scrub)"; exit 0; }
  [ ! -e "$out" ] || die "$out exists already"
  [ -n "${QNX_HOST:-}" ] && [ -x "$QNX_HOST/usr/bin/traceprinter" ] || die "no traceprinter: run . ~/qnx800/qnxsdp-env.sh first"
  [ -s "$d/ktrace/M5.kev" ] || die "$rn has no ktrace/M5.kev"
  grep -q '^row=M5 .* match=yes ' "$d/ktrace.txt" || die "$rn's ktrace.txt has no M5 row with match=yes"
  mkdir -p "$out"
  tp=$QNX_HOST/usr/bin/traceprinter
  for pass in 1 2; do
    timeout 300 "$tp" -f "$d/ktrace/M5.kev" -o "$out/M5.pass$pass.txt" </dev/null > "$out/M5.pass$pass.console" 2>&1 \
      || die "traceprinter failed (pass $pass; see $out/M5.pass$pass.console)"
    [ -s "$out/M5.pass$pass.txt" ] || die "traceprinter wrote nothing (pass $pass)"
  done
  cmp -s "$out/M5.pass1.txt" "$out/M5.pass2.txt" || die "two decodes differ"
  set +e
  "$PY" -I - "$out/M5.pass1.txt" "$SIMD_ELF" > "$out/simd-base.txt" <<'PY'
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
    echo "kev=$rn/ktrace/M5.kev bytes=$(stat -c %s "$d/ktrace/M5.kev") sha256=$(sha256sum "$d/ktrace/M5.kev" | cut -c1-64)"; \
    echo "text_sha256=$(sha256sum "$out/M5.pass1.txt" | cut -c1-64) second_pass=identical"; \
    echo "simd_elf=$SIMD_ELF sha256=$(sha256sum "$SIMD_ELF" | cut -c1-64)"; cat "$out/simd-base.txt"; } \
    | tee "$out/decode.txt" > "$out/summary.txt"
  cat "$out/summary.txt"
  exit "$rc"
fi

# ---- completed STEP: did a record complete (R216: replay a record only if it completed with five TEST lines) ------
completed5() {   # prints the reason; returns 0 only for an end marker, TEST M1-M5 once each and one TESTS total=5 line
  local d=$1 tl n u t
  [ -s "$d/summary.txt" ] && [ -s "$d/serial.raw.log" ] || { echo "not complete: no summary or no serial log"; return 1; }
  grep -q '^end_marker_lines=1 ' "$d/summary.txt" || { echo "not complete: no end marker"; return 1; }
  tl=$(tr -d '\r' < "$d/serial.raw.log" | grep -E '^TEST M[1-5] [A-Z]+ ' || true)
  n=$(grep -c . <<< "$tl" || true); u=$(cut -d' ' -f2 <<< "$tl" | sort -u | grep -c . || true)
  t=$(tr -d '\r' < "$d/serial.raw.log" | grep -cE '^TESTS total=5 ' || true)
  [ "$n" = 5 ] && [ "$u" = 5 ] && [ "$t" = 1 ] || { echo "not complete: TEST lines $n (rows $u), TESTS total=5 lines $t"; return 1; }
  echo "complete: end marker, TEST M1-M5 once each, one TESTS total=5 line"
}
if [ "$step" = completed ]; then
  sn=${2:?completed needs a step}
  completed5 "$SCR/runs/$sn"; exit $?
fi
[ "$step" != chain ] || die "chain belongs to s01-rr-1b.sh (the sleep option, R216): use sweep"

# ---- sweep: F4, the fixed-shift sweep without a sleep option, then B3 (R216) -------------------------------------
if [ "$step" = sweep ]; then
  chain_start=$(date +%s)
  if lim=$(committed_limits) && [ -n "$lim" ]; then
    say "selection limits (committed in $PRERUN): $lim"
  elif [ -n "$DRY" ]; then
    lim=lateness_ns=5000000,window_ns=105000000,stall_count=0,stall_gap_us=0,reaction_ticks=1
    say "dry run: no committed HEALTH-LIMITS line yet; showing the chain with the frozen limits"
  else
    die "no committed HEALTH-LIMITS line in $PRERUN: the sweep starts only after the baseline is committed (R214)"
  fi
  if [ -z "$DRY" ]; then
    old=$(cd "$SCR/runs" && ls -d Rn[012]* Pn[012]* compare-Rn* health-Rn* select-1c sweep 2>/dev/null | head -5 || true)
    [ -z "$old" ] || die "folders of an earlier sweep exist ($(echo $old)): rename them (mv) first, so no old summary is read"
    out=$SCR/runs/sweep
    [ ! -e "$out" ] || die "$out exists already"
    mkdir -p "$out"
  fi
  lines=()
  folder_of() {   # the folder a step writes
    case "$1" in
      compare) echo "$SCR/runs/compare-$2-$3" ;;
      health|decode) echo "$SCR/runs/$1-$2" ;;
      G) echo "$SCR/runs/G-$2" ;;
      *) echo "$SCR/runs/$1" ;;
    esac
  }
  run_step() {    # every step writes its own folder and summary, even if it refuses or an earlier step failed
    local name f rc t0 t1
    name=$(IFS=-; echo "$*"); f=$(folder_of "$@")
    say "---- chain step $name"
    t0=$(date +%s)
    if [ -n "$DRY" ]; then
      S01_DRYRUN=1 bash "$SELF" "$@" </dev/null || true
      lines+=("$name (dry run)")
      return 0
    fi
    set +e
    bash "$SELF" "$@" </dev/null 2>&1 | tee "$SCR/runs/sweep/console-$name.txt"
    rc=${PIPESTATUS[0]}
    set -e
    t1=$(date +%s)
    if [ ! -s "$f/summary.txt" ]; then
      mkdir -p "$f"
      { echo "step=$name refused_or_failed rc=$rc (the step wrote no summary; its console follows)"; \
        tail -5 "$SCR/runs/sweep/console-$name.txt"; } | scrub > "$f/summary.txt"
    fi
    lines+=("$name rc=$rc step_s=$((t1 - t0)) | $(key_line "$f/summary.txt")")
  }
  key_line() {    # the line of a step's summary that says how it ended
    local k
    for k in '^reverse_step=' '^compare=' '^health_(frozen|select)=' '^result=' '^step='; do
      if grep -q -E "$k" "$1" 2>/dev/null; then grep -E "$k" "$1" | cut -d' ' -f1-12 | paste -sd ';' -; return 0; fi
    done
    head -1 "$1" 2>/dev/null | cut -c1-160
  }
  rec_then_replay() {   # a record; its replay and compare only if it completed (R216); then its health
    local r=$1 p=$2 why
    run_step "$r"
    if [ -n "$DRY" ]; then
      say "dry run: $p and compare-$r-$p run only if '$(basename "$SELF") completed $r' says complete"
      run_step "$p"; run_step compare "$r" "$p"
    elif why=$(completed5 "$SCR/runs/$r"); then
      run_step "$p"; run_step compare "$r" "$p"
    else
      say "$p skipped: $r $why"; lines+=("$p | skipped: $r $why")
    fi
    run_step health "$r"
  }
  # B2 again (R216): shifts 0, 1, 2, no sleep option
  for s in 0 1 2; do rec_then_replay "Rn$s" "Pn$s"; done
  # the candidate, by the committed rule (R213 item 1, R214): its own folder runs/select-1c; a skipped replay has no
  # compare summary, which select reads as MISSING (not eligible)
  if [ -n "$DRY" ]; then
    c=${S01_DRYRUN_CANDIDATE:-none}; say "dry run: candidate taken as $c (S01_DRYRUN_CANDIDATE)"
  else
    mkdir -p "$SCR/runs/select-1c"
    "$PY" -I -B "$TOOL" select "$lim" $(for s in 0 1 2; do echo "$s:$SCR/runs/Rn$s:$SCR/runs/compare-Rn$s-Pn$s/summary.txt"; done) \
      </dev/null | scrub | tee "$SCR/runs/select-1c/summary.txt"
    c=$(sed -n 's/^candidate=\([a-z0-9]*\) .*/\1/p' "$SCR/runs/select-1c/summary.txt")
    [ -n "$c" ] || c=none
    lines+=("select-1c | $(grep -m1 '^candidate=' "$SCR/runs/select-1c/summary.txt")")
  fi
  # (the two-CPU item stays "not attempted"; the builder reports it, R216. B4 is F3, run before the sweep.)
  # B3: the candidate twice more, fresh seeds, each replayed and compared if it completed (R214 Q2, R216)
  if [ "$c" != none ]; then
    for x in b c; do rec_then_replay "Rn$c$x" "Pn$c$x"; done
  else
    say "B3 skipped: no shift passed (R214)"; lines+=("B3 | skipped: no candidate")
  fi
  say "==== sweep done in $(( $(date +%s) - chain_start )) s; one line per step:"
  if [ -n "$DRY" ]; then printf '%s\n' "${lines[@]}"; else printf '%s\n' "${lines[@]}" | scrub | tee "$SCR/runs/sweep/summary.txt"; fi
  exit 0
fi

# ---- qsetup: a qcow2 copy of the vmdk image, its contents checked (ruling 2 after F2) ------------------------------
imgq_ok() {   # the qcow2 copy against the hash qsetup recorded after every check passed
  [ -s "$QBASE" ] && [ -s "$QBASE.sha256" ] || return 1
  [ "$(sha256sum "$QBASE" | cut -d' ' -f1)" = "$(cut -d' ' -f1 "$QBASE.sha256")" ]
}
if [ "$step" = qsetup ]; then
  check_qemu_img
  [ -d "$IMG" ] || die "run part 1's setup first ($IMG is missing)"
  image_hashes_ok || die "the image copies in $IMG differ from $MANIFEST"
  conv=("$QEMU_IMG" convert -f vmdk -O qcow2 "$IMG/disk-qemu.vmdk" "$QBASE")
  cmpd=("$QEMU_IMG" compare -f vmdk -F qcow2 "$IMG/disk-qemu.vmdk" "$QBASE")
  cmps=("$QEMU_IMG" compare -s -f vmdk -F qcow2 "$IMG/disk-qemu.vmdk" "$QBASE")
  rawc=("$QEMU_IMG" convert -f qcow2 -O raw "$QBASE" "$IMGQ/content.raw")
  if [ -n "$DRY" ]; then
    for a in conv cmpd cmps rawc; do declare -n arr=$a; { printf '%s:' "$a"; printf ' %q' "${arr[@]}"; echo; } | scrub; done
    exit 0
  fi
  [ ! -e "$IMGQ" ] || die "$IMGQ exists already: rename it (mv) to repeat qsetup"
  mkdir -p "$IMGQ"
  vsize() { "$QEMU_IMG" info -f "$1" --output=json "$2" </dev/null | "$PY" -I -c 'import json,sys; print(json.load(sys.stdin)["virtual-size"])'; }
  set +e
  {
    ok=yes
    echo "qemu_img=$QEMU_IMG sha256=$QEMU_IMG_SHA version=$("$QEMU_IMG" --version </dev/null | head -1)"
    for f in disk-qemu.vmdk disk-qemu; do
      echo "source $f bytes=$(stat -c %s "$IMG/$f") sha256=$(sha256sum "$IMG/$f" | cut -c1-64)"
    done
    # the vmdk must be one FLAT extent "disk-qemu" at offset 0 covering the whole data file, so that the data file's
    # bytes are the disk's contents
    ext=$(grep -E '^(RW|RDONLY|NOACCESS) ' "$IMG/disk-qemu.vmdk")
    echo "vmdk extents: $ext"
    sectors=$(sed -n 's/^RW \([0-9]*\) FLAT "disk-qemu" 0$/\1/p' <<< "$ext")
    if [ "$(wc -l <<< "$ext")" = 1 ] && [ -n "$sectors" ] && [ $((sectors * 512)) = "$(stat -c %s "$IMG/disk-qemu")" ]; then
      echo "extent_check=OK (one FLAT extent, $sectors sectors = the data file's size)"
    else echo "extent_check=FAIL"; ok=no; fi
    { printf 'convert:'; printf ' %q' "${conv[@]}"; echo; }
    timeout 600 "${conv[@]}" </dev/null 2>&1; rc=$?; echo "convert_rc=$rc"; [ "$rc" = 0 ] || ok=no
    { printf 'compare:'; printf ' %q' "${cmpd[@]}"; echo; }
    out=$(timeout 600 "${cmpd[@]}" </dev/null 2>&1); rc=$?; echo "$out"; echo "compare_rc=$rc"
    [ "$rc" = 0 ] && [ "$out" = "Images are identical." ] || ok=no
    { printf 'compare_strict (reported, not judged: allocation may differ after a convert):'; printf ' %q' "${cmps[@]}"; echo; }
    timeout 600 "${cmps[@]}" </dev/null 2>&1; echo "compare_strict_rc=$?"
    va=$(vsize vmdk "$IMG/disk-qemu.vmdk"); vb=$(vsize qcow2 "$QBASE")
    echo "virtual_size vmdk=$va qcow2=$vb"
    [ -n "$va" ] && [ "$va" = "$vb" ] && [ "$va" = "$(stat -c %s "$IMG/disk-qemu")" ] || ok=no
    { printf 'raw_contents:'; printf ' %q' "${rawc[@]}"; echo; }
    timeout 600 "${rawc[@]}" </dev/null 2>&1; rc=$?; echo "raw_convert_rc=$rc"; [ "$rc" = 0 ] || ok=no
    ra=$(sha256sum "$IMG/disk-qemu" | cut -c1-64); rb=$(sha256sum "$IMGQ/content.raw" 2>/dev/null | cut -c1-64)
    echo "contents_sha256 vmdk_data_file=$ra qcow2_as_raw=$rb bytes=$(stat -c %s "$IMGQ/content.raw" 2>/dev/null)"
    [ -n "$rb" ] && [ "$ra" = "$rb" ] || ok=no
    echo "file disk-qemu.qcow2 bytes=$(stat -c %s "$QBASE" 2>/dev/null) sha256=$(sha256sum "$QBASE" 2>/dev/null | cut -c1-64)"
    if [ "$ok" = yes ]; then echo "qsetup=OK"; else echo "qsetup=FAIL"; fi
  } 2>&1 | scrub > "$IMGQ/setup.txt"
  set -e
  cat "$IMGQ/setup.txt"
  grep -qx 'qsetup=OK' "$IMGQ/setup.txt" || die "qsetup failed: no hash recorded, so no Ssautoq step will run"
  sha256sum "$QBASE" | cut -d' ' -f1 > "$QBASE.sha256"
  exit 0
fi

# ---- the QEMU steps ------------------------------------------------------------------------------------------------
rec=''; shift_v=''; snap=''
case "$step" in
  N1b|N1c) kind=normal; tmo=1500 ;;
  Rn0|Rn1|Rn2|Rn[012]b|Rn[012]c) kind=record; tmo=3600 ;;                  # F4 (R216: the 3600 s cap kept)
  Pn0|Pn1|Pn2|Pn[012]b|Pn[012]c) kind=replay; tmo=7200; rec=$SCR/runs/R${step#P} ;;
  Snautoq) kind=record; tmo=3600; snap=init ;;                              # F3, on the qcow2 copy (qsetup)
  Qnautoq) kind=replay; tmo=7200; snap=init; rec=$SCR/runs/Snautoq ;;
  Sn2q) kind=record; tmo=3600; snap=init ;;                                 # part 1d (R217), on the qcow2 copy
  Qn2q) kind=replay; tmo=7200; snap=init; rec=$SCR/runs/Sn2q ;;
  G) kind=gdb; tmo=10800; snap=init; rn=${2:?G needs a recording (Sn2q)}; rec=$SCR/runs/$rn
     [[ "$rn" =~ ^Sn2q$ ]] || die "G replays the snapshot recording Sn2q (part 1d)"
     step=G-$rn ;;
  *) die "unknown step $step" ;;
esac
if [ "$kind" != normal ]; then
  shift_v=$(sed -E 's/^(G-)?[RPSQ]n(0|1|2|auto)[bcq]?$/\2/' <<< "$step")
fi
base=vmdk
case $step in *autoq|*n2q) base=qcow2 ;; esac   # Snautoq, Qnautoq, Sn2q, Qn2q, G-Sn2q: the overlay sits on qsetup's copy
check_qemu
[ -z "$snap" ] || check_qemu_img
[ -d "$IMG" ] || die "run part 1's setup first ($IMG is missing)"
image_hashes_ok || die "the image copies in $IMG differ from $MANIFEST"
[ "$base" != qcow2 ] || imgq_ok || [ -n "$DRY" ] || die "$QBASE is missing or differs from its recorded hash (run qsetup first)"
D=$SCR/runs/$step
[ ! -e "$D" ] || die "$D exists already: rename it (mv) to repeat this step"
[ -n "$DRY" ] || resources_ok
grep -qx 'tcg' locks/accel || die "locks/accel is not tcg"

rng=random
if [ -n "$rec" ]; then
  if [ -s "$rec/replay.bin" ] && [ -s "$rec/rng.txt" ] && [ -s "$rec/shift.txt" ]; then
    rng=$(cat "$rec/rng.txt")
    [ "$(cat "$rec/shift.txt")" = "$shift_v" ] || die "$rec was recorded at shift $(cat "$rec/shift.txt"), not $shift_v"
  elif [ -n "$DRY" ]; then
    say "dry run: $(echo "$rec" | scrub) has no recording yet; showing the line with shift $shift_v and rng random"
  else
    die "$rec has no recording (replay.bin, rng.txt, shift.txt)"
  fi
  if [ -n "$snap" ] && [ -z "$DRY" ]; then
    [ -s "$rec/overlay.qcow2" ] && [ -s "$rec/overlay.sha256" ] || die "$rec has no overlay.qcow2 with its hash"
  fi
fi
case "$rng" in
  random) rng_args=(-object rng-random,filename=/dev/urandom,id=rng0 -device virtio-rng-pci,rng=rng0) ;;
  *) die "part 1b records with the run script's RNG only (rng.txt says $rng)" ;;
esac

disk_rr=(-drive "file=$IMG/disk-qemu.vmdk,format=vmdk,if=none,snapshot=on,id=img-direct"
         -drive "driver=blkreplay,if=none,image=img-direct,id=img-blkreplay" -device ide-hd,drive=img-blkreplay)
disk_snap=(-drive "file=$D/overlay.qcow2,format=qcow2,if=none,id=img-direct"
           -drive "driver=blkreplay,if=none,image=img-direct,id=img-blkreplay" -device ide-hd,drive=img-blkreplay)
rr_opts=''
[ -z "$snap" ] || rr_opts=",rrsnapshot=$snap"
case "$kind" in
  normal) core=(-smp 1 -m 1G -accel tcg -cpu max -drive "file=$IMG/disk-qemu.vmdk,format=vmdk,if=ide,id=drv0,snapshot=on") ;;
  record) icount="shift=$shift_v,rr=record,rrfile=$D/replay.bin$rr_opts" ;;              # no sleep option (R216)
  replay|gdb) icount="shift=$shift_v,rr=replay,rrfile=$rec/replay.bin$rr_opts" ;;
esac
if [ "$kind" != normal ]; then
  if [ -n "$snap" ]; then core=(-smp 1 -m 1G -accel tcg -cpu max -icount "$icount" "${disk_snap[@]}")
  else core=(-smp 1 -m 1G -accel tcg -cpu max -icount "$icount" "${disk_rr[@]}"); fi
fi
common=(-kernel "$IMG/ifs.bin" -nic none -no-reboot -pidfile "$D/qemu.pid" "${rng_args[@]}" -display none
        -serial "file:$D/serial.raw.log")
if [ "$kind" = gdb ]; then
  qcmd=("$QEMU" "${core[@]}" "${common[@]}" -monitor none -gdb stdio -S)
else
  qcmd=("$QEMU" "${core[@]}" "${common[@]}" -monitor "unix:$D/mon.sock,server,nowait")
fi
img_create=(); img_copy=''
if [ -n "$snap" ] && [ "$kind" = record ]; then
  if [ "$base" = qcow2 ]; then img_create=("$QEMU_IMG" create -f qcow2 -F qcow2 -b "$QBASE" "$D/overlay.qcow2")
  else img_create=("$QEMU_IMG" create -f qcow2 -F vmdk -b "$IMG/disk-qemu.vmdk" "$D/overlay.qcow2"); fi
elif [ -n "$snap" ]; then
  img_copy="cp --sparse=always $rec/overlay.qcow2 $D/overlay.qcow2 (then its SHA-256 must equal $rec/overlay.sha256)"
fi

if [ -n "$DRY" ]; then
  echo "== dry run $step (kind=$kind shift=${shift_v:-none} rng=$rng timeout_s=$tmo)" | scrub
  [ ${#img_create[@]} -eq 0 ] || { printf 'qemu-img:'; printf ' %q' "${img_create[@]}"; echo; } | scrub
  [ -z "$img_copy" ] || echo "overlay: $img_copy" | scrub
  { printf 'qemu:'; printf ' %q' "${qcmd[@]}"; echo; } | scrub
  exit 0
fi

mkdir -p "$D/tmp"
if [ ${#img_create[@]} -ne 0 ]; then
  timeout 60 "${img_create[@]}" </dev/null > "$D/qemu-img.txt" 2>&1 || die "qemu-img create failed (see $D/qemu-img.txt)"
  [ -s "$D/overlay.qcow2" ] || die "qemu-img wrote no overlay"
  { printf 'qemu-img:'; printf ' %q' "${img_create[@]}"; echo; } | scrub > "$D/qemu-img-command.txt"
elif [ -n "$img_copy" ]; then
  cp --sparse=always "$rec/overlay.qcow2" "$D/overlay.qcow2"
  [ "$(sha256sum "$D/overlay.qcow2" | cut -d' ' -f1)" = "$(cut -d' ' -f1 "$rec/overlay.sha256")" ] \
    || die "the overlay copy differs from $rec/overlay.sha256"
  echo "overlay: copied from $(basename "$rec")/overlay.qcow2, sha256 $(cut -d' ' -f1 "$rec/overlay.sha256")" > "$D/overlay-source.txt"
fi
echo "$rng" > "$D/rng.txt"
[ -z "$shift_v" ] || echo "$shift_v" > "$D/shift.txt"
{ printf 'qemu:'; printf ' %q' "${qcmd[@]}"; echo; } | scrub > "$D/command.txt"
{ echo "step=$step kind=$kind shift=${shift_v:-none} sleep_option=none rng=$rng rrsnapshot=${snap:-none} timeout_s=$tmo"
  echo "qemu_version=$("$QEMU" --version </dev/null | head -1)"
  echo "qemu_sha256=$lock_sha"; echo "accel=tcg"; echo "host_os=$(uname -srm)"
  [ -z "$snap" ] || echo "qemu_img=$QEMU_IMG sha256=$QEMU_IMG_SHA version=$("$QEMU_IMG" --version </dev/null | head -1) (not in locks/host-tools.lock: a reported deviation, R214 Q4)"
  [ "$base" != qcow2 ] || echo "disk_base=$QBASE sha256=$(cut -d' ' -f1 "$QBASE.sha256") (qsetup's qcow2 copy of disk-qemu.vmdk; contents checked in image-q/setup.txt)"
  grep -h '^sdp_version' "$REF_RUN/env.txt"; echo "image=the committed run $REF_RUN's (manifest hashes checked)"; } \
  | scrub > "$D/env.txt"
cp "$MANIFEST" "$D/deploy-manifest.txt"
say "$step: $(cat "$D/command.txt")"

stop_how=''
start_ns=$(date +%s%N)
gdb_verdict=''
if [ "$kind" = gdb ]; then
  base_line=$(grep '^result=ok ' "$SCR/runs/decode-$rn/simd-base.txt" 2>/dev/null) || die "run decode $rn first (no simd base)"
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
  /usr/bin/time -v -o "$D/time.txt" timeout --kill-after=30 "$tmo" "$GDB" -batch -nx -x "$D/cmds.gdb" </dev/null \
    > "$D/gdb.log" 2>&1
  qrc=$?
  set -e
  stop_how=gdb-batch-ended
  qp=$(cat "$D/qemu.pid" 2>/dev/null || true)
  if [[ "$qp" =~ ^[0-9]+$ ]] && kill -0 "$qp" 2>/dev/null; then kill "$qp" 2>/dev/null || true; stop_how="$stop_how; qemu killed by pidfile"; fi
  gdb_verdict=$("$PY" -I -B "$TOOL" gdb "$D/gdb.log" "$addr" </dev/null 2>&1 || true)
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
    "$PY" -I -c '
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
image_hashes_ok && { [ "$base" != qcow2 ] || imgq_ok; } && img_after=OK || img_after=CHANGED
marker=$(grep -c "^$END_MARKER" "$D/serial.raw.log" 2>/dev/null || true)
[ "$kind" != record ] || [ -z "$snap" ] || [ ! -s "$D/overlay.qcow2" ] || sha256sum "$D/overlay.qcow2" | cut -d' ' -f1 > "$D/overlay.sha256"
[ -z "$snap" ] || [ ! -s "$D/overlay.qcow2" ] \
  || timeout 60 "$QEMU_IMG" snapshot -l "$D/overlay.qcow2" </dev/null > "$D/snapshots.txt" 2>&1 || true

dump_rc=skipped
if [ -s "$D/serial.raw.log" ]; then
  set +e
  "$PY" -I host/serial_dump.py --raw "$D/serial.raw.log" --manifest "$D/deploy-manifest.txt" --out "$D/serial.log" \
    --report "$D/dumps.txt" --kev-dir "$D/ktrace" --ktrace-report "$D/ktrace.txt" </dev/null > "$D/serial_dump.out" 2>&1
  dump_rc=$?
  set -e
fi
tests=$(tr -d '\r' < "$D/serial.raw.log" 2>/dev/null | grep -E '^TESTS ' | head -1 || true)
rss=$(sed -n 's/^\tMaximum resident set size (kbytes): //p' "$D/time.txt" 2>/dev/null || true)
{
  echo "step=$step kind=$kind shift=${shift_v:-none} rng=$rng rrsnapshot=${snap:-none} exit=$qrc stopped_by=$stop_how wall_ms=$wall max_rss_kb=${rss:-?}"
  echo "end_marker_lines=${marker:-0} serial_dump_rc=$dump_rc image_after=$img_after"
  echo "tests=${tests:-none}"
  for f in serial.raw.log serial.log ktrace/M5.kev replay.bin overlay.qcow2; do
    [ -e "$D/$f" ] && echo "file $f bytes=$(stat -c %s "$D/$f") sha256=$(sha256sum "$D/$f" | cut -c1-64)"
  done
  [ "$kind" = record ] && echo "file replay.bin (recording) bytes=$(stat -c %s "$D/replay.bin" 2>/dev/null || echo none)"
  [ -s "$D/qemu.stderr" ] && { echo "qemu stderr (first 20 lines):"; head -20 "$D/qemu.stderr" | scrub; }
  [ -e "$D/snapshots.txt" ] && { echo "qemu-img snapshot -l overlay.qcow2:"; cat "$D/snapshots.txt"; }
  [ -n "$gdb_verdict" ] && echo "$gdb_verdict"
  [ "$kind" = gdb ] && { echo "gdb log (the lines that matter):"; grep -E '^== |^rip|^0x|Breakpoint|Replay|instruction|reverse|No more|Error|error|warning|snapshot' "$D/gdb.log" | scrub | head -60; }
  true
} | scrub | tee "$D/summary.txt"
