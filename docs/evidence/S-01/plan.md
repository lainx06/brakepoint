# S-01 plan (investigation only)

Builder: Opus 5.5 / high. Card: `docs/tasks/S-01.md`. The lead's OK and rulings are R209 (copied verbatim at the end).
This file is the plan as posted, with R209 applied; where R209 changed it, the text says so.

## Facts found while reading
- **Run script** (`host/qemu-run.sh:246-258`): `-smp 2 -m 1G -accel tcg -cpu max`, disk `if=ide,...,snapshot=on`,
  `-kernel ifs.bin`, `-nic none -no-reboot -pidfile`, `-object rng-random,filename=/dev/urandom` + `virtio-rng-pci`,
  serial to a file, monitor on a unix socket. Its runs must go to `docs/evidence/<card>/runs`, so it is not used here;
  a scratch script repeats its QEMU line.
- **Image:** `build/deploy-manifest.txt` is `profile=matrix`, `matrix_ctl_name=logblock`; its three image hash lines
  equal those of the committed run `docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z`. `locks/ktrace-matrix`
  is `M5`, so M5 has a `.kev`. The files themselves are re-hashed before use; a mismatch stops part 1.
- **QEMU docs** (`/usr/share/doc/qemu-system-common/system/replay.html`, "QEMU version 8.2.2"): record/replay needs
  `-icount shift=auto,rr=record|replay,rrfile=F`; disks `-drive file=..,if=none,snapshot,id=img-direct` +
  `-drive driver=blkreplay,if=none,image=img-direct,id=img-blkreplay` + `-device ide-hd,drive=img-blkreplay`; no
  network. Recorded non-deterministic sources listed: keyboard/mouse, network, audio, serial input, hardware clocks;
  a host RNG backend is not listed. Reverse debugging needs a snapshot; without `rrsnapshot`, a `start_debugging`
  snapshot is made in the temporary overlay, so `snapshot` + `blkreplay` is the documented combination.
- **Checker:** `git diff --stat checker-v6 checker-v7 -- checker` prints nothing. R209: use the checker-v7 tag.
- **simd** is a PIE (`readelf -h`: `DYN`; `on_tick` at offset `0x7880`): a gdb breakpoint needs its load address.

## Part 2: SDP inventory (read only, sandbox)
Each item: the `find`/`grep` command and its output, in `sdp-inventory.md`. Searches stay in `~/qnx800/target` and
`~/qnx800/host` (and the local QNX help for the introspection API's name); nothing named license is opened, `~/.qnx`
is never touched. Items: libtraceparser and header; `procmgr_event_notify` and every `PROCMGR_EVENT_*`; libsecpolev
and header; `secpolgenerate`; the process introspection API's header; `ham`, `libham*`, `ha/ham.h`; tracelogger and
traceprinter versions (from ELF `QNX_info`/`QNX_usage`, since traceprinter fails its licence check in the sandbox);
SDP version (`.packages` metadata, as `qemu-run.sh` reads it); QEMU version and SHA-256 against
`locks/host-tools.lock`.

## Part 3: simd's own timing records
Fields from `docs/trace-format.md` (TRACE `wall_ns`, STALL, SUMMARY `max_lateness_ns`, lateness and window
definitions); per-cycle lateness of the M5 section of the committed `matrix-logblock-20261119T175705Z/serial.log` by a
read-only stdlib script; whether a late cycle is identifiable per cycle today, and what is missing, checked against
simd's code. No implementation. Output: `timing-records.md`.

## Part 4: allowance inventory (contract v4)
`allowances.md`: every clause of `docs/device-contract.md` and `docs/scenario-format.md` that gives a device freedom,
quoted with its line; allowed range; values in committed scenarios (by a listing made for the report); whether simd
can produce the limit today (with the code line). R209: it states plainly that log replies have one fixed delay per
scenario, so per-reply delays can't be produced today. Then the code of `reference`, `contract-only-1`, `ai-patch-1`,
`ai-patch-2`: each place that appears to assume more than the contract promises, labelled "candidate".

## Part 5: the 2D plant design study (R205)
`plant-2d.md` covering every scope-5 bullet; one throwaway Python prototype outside the repo (written fresh, not
importing `sim_model.py`) that replays committed runs' accept logs at y = 0, heading 0, no turning, and prints TRACE
and CONTACT lines in today's form for comparison (without `wall_ns`) with the committed sections: SAME/DIFF per section
and per run, with the command. Runs tried: T-04d `lab-20261119T173829Z`, `sim-20261119T174932Z`,
`matrix-logblock-20261119T175705Z`, `matrix-reference-20261119T175128Z`.

## Part 1: record/replay (owner-run, R209 Q5)
The builder writes the scratch script (`~/s01-scratch/`, fixed path, outside the repo) and a pre-run record, prints
the exact commands, and stops; the owner runs them in the Ubuntu terminal with the PC idle and returns the outputs.
QEMU boots copies of the image, hashed before and after every run; `TMPDIR` is set per run under its own folder;
every QEMU runs under `timeout --kill-after=30`.

| Step | What | Timeout |
|---|---|---|
| N | normal: the run script's command (`-smp 2`, no icount), scratch output | 1200 s |
| N1 | as N with `-smp 1`, no icount (R209 Q2) | 1200 s |
| R1, R2 | record | 3600 s each |
| P1, P2 | replay of R1, of R2 | 3600 s each |
| G | replay of R1 under gdb (stdio pipe), one `reverse-continue` | 5400 s |

Record command (replay identical with `rr=replay`, its `rrfile` and its own serial file):
```
TMPDIR=$D/tmp timeout --kill-after=30 3600 /usr/bin/time -v /usr/bin/qemu-system-x86_64 -smp 1 -m 1G -accel tcg -cpu max \
  -icount shift=auto,rr=record,rrfile=$D/replay.bin \
  -drive file=$IMG/disk-qemu.vmdk,format=vmdk,if=none,snapshot=on,id=img-direct \
  -drive driver=blkreplay,if=none,image=img-direct,id=img-blkreplay -device ide-hd,drive=img-blkreplay \
  -kernel $IMG/ifs.bin -nic none -no-reboot -pidfile $D/qemu.pid \
  -object rng-random,filename=/dev/urandom,id=rng0 -device virtio-rng-pci,rng=rng0 \
  -display none -serial file:$D/serial.log -monitor unix:$D/mon.sock,server,nowait
```
RNG fallbacks (R209 Q1), each a reported deviation with its error output: (a) `-object rng-builtin,id=rng0` with
`-seed 1`; (b) no virtio-rng. After each run: `host/serial_dump.py` (HEAD copy) extracts the `.kev` files into scratch;
the checker-v7 copy (`git archive checker-v7 checker`) judges M1-M5. Comparisons (after asserting both inputs exist,
are non-empty and have the expected size): R vs P `sha256` + `cmp` of each simd section, `M5.kev` and the raw serial
log; verdict cells of N, N1 against R1, R2, P1, P2. Cost: wall time and max RSS (`/usr/bin/time -v`), record file
sizes. G: simd's load address from the owner's `traceprinter` decode of R1's `M5.kev` (R209 Q6); `gdb -batch -nx -x
cmds.gdb </dev/null` with `target remote | exec qemu-system-x86_64 ... rr=replay ... -gdb stdio -S`; breakpoint at
base + `0x7880`, checked against `on_tick`'s bytes in the ELF; hit 1 (`monitor info replay`), hit 2,
`reverse-continue`; reported as it happened. If the image doesn't boot or replay fails, that part stops and what was
tried is reported.

## Evidence and commits
`docs/evidence/S-01/`: this plan, the part files, command outputs, `scratch-copies/` (prototype, run script, gdb
script; each headed "throwaway, not product code", R209 Q4), `report.md`. No images, `.kev`, record files or raw serial
logs are committed; their hashes and sizes are. `make host-test` before every commit, its result read, then a separate
commit by explicit path; never pushed. A5 checked outside the sandbox. Resume note `~/crashlab-resume.md` before
every stop.

## Order
Commit this plan; parts 2, 3, 4; **stop 1**. Part 5; stop. Part 1 (owner-run, PC idle); stop. The report.

## Plan rulings R209 (verbatim from `docs/tasks/S-01.md`, commit f54f12b)

## Plan rulings (R209, 2026-11-20, on the builder's plan)
- **Q1 RNG:** yes. If replay fails because of the host RNG, try (a) `-object rng-builtin` with `-seed 1`, then (b) no
  virtio-rng, in that order. Each is reported as a deviation from the run script, with its error output.
- **Q2 N1** (`-smp 2` vs `-smp 1`, no icount): yes. It separates the effect of one CPU from that of record/replay.
- **Q3 Part 5's place:** as proposed, between stop 1 and part 1.
- **Q4 Scratch copies:** yes. Commit copies of the prototype, the run script and the gdb script under
  `docs/evidence/S-01/scratch-copies/`, each headed "throwaway, not product code". No images, `.kev` files, record
  files or raw serial logs are committed (their hashes and sizes are).
- **Q5 Who runs part 1:** the owner, as in every earlier card. The builder writes the scratch script and a pre-run
  record, prints the exact commands, and stops. The owner runs them in the Ubuntu terminal with the PC idle and
  returns the outputs.
- **Q6 Reverse step:** yes. One traceprinter decode of R1's M5.kev (run by the owner, licensed) to find simd's load
  address, and gdb over a stdio pipe (no TCP port).
- **Checker:** use the checker-v7 tag. Its checker files equal checker-v6's (`git diff --stat checker-v6 checker-v7
  -- checker` is empty), so the result is the same; the plan says which was used.
- **A finding to carry forward:** log replies have one fixed delay per scenario today, so per-reply delays can't be
  produced. Legal-limits mode and minimize need per-reply control. `allowances.md` states this plainly, and it goes
  into the spec (R184).

## Later rulings
- **R211** (stop 1; in `docs/tasks/S-01.md`, "Stop-1 rulings", lead commit 4dd848c): spike cards take no lock; the
  findings carried into the spec. Not repeated here.
- **R212** (the verdict step of part 1; relayed by the owner in the builder's session on 2026-11-20, not yet in
  `docs/tasks/S-01.md`; the lead's words):
  "yes to the throwaway driver over an unchanged checker-v7 copy, with the run gate skipped. Committed under
  docs/evidence/S-01/scratch-copies/ headed "throwaway, not product code"; it must reproduce the committed T-04d
  logblock verdict record cell for cell before judging any scratch run; every verdict it prints is labelled
  "checker-v7 rules, run gate not run" and is never cited as evidence of any verdict, only to compare N, N1, R and P.
  Write it after the owner's blocks run."
  How the plan applies it: the driver (in `scratch-copies/`) is written after blocks 0-4. It runs in the sandbox on a
  `git archive checker-v7` copy, calling the checker's own `read_run`, `read_row` and rules as `judge_run` does, minus
  the run gate. It refuses to judge any scratch run unless its output for
  `docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z` equals
  `docs/evidence/T-04d/verdicts/matrix-logblock-20261119T175705Z/matrix.json` cell for cell. The report uses its
  verdicts only to compare N, N1, R and P.
