# T-11b plan: contract version 5's allowances, the seed and the REJECT records (NEXT 102; R373)

Card `docs/tasks/T-11b.md` (R373, fixed before the plan). Builder: Opus 5.5. Branch `plant-2d`. No code is written
before the ruling (NEXT 102 item 3). Every line number below is of HEAD `3db8b75` (the owner's commit of this card)
unless it says otherwise. Questions for the lead are in section 8 (Q-L1 .. Q-L12); the next ruling number is R374.

## 0. Facts checked for this plan
- `git branch --show-current` -> `plant-2d`; `git rev-parse --short master` -> `2ac2596`; HEAD `3db8b75`;
  `compgen -e | grep -c '^QNX_'` -> `0` (13:18 ET).
- `next-102.txt`: the NEXT's text from `number: 102` to its end, sha256 `6f42876d…` equal to the hash next.sh printed.
- **The pin list, by script** (NEXT 102 item 3; CLAUDE.md, T-11's lessons): `pins.txt`, made by
  `env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/pins.py` (rc=0; its first two lines give
  the command, the script's sha256 and HEAD). Section 9 summarises it and says how the plan keeps each kind of pin.
- **The generator's sample values**: `gen-vectors.txt`, made by `... python3 -I -B docs/evidence/T-11b/gen_vectors.py`
  (rc=0): the plan's arithmetic only (Q-P1), neither the C nor the model.
- **Committed contract-5 scenario files** (listing made for this plan):
  `git ls-files '*.scn' | xargs grep -l '^contract_version=5'` -> 19 files: `docs/evidence/S-02/scratch/` 2,
  `docs/evidence/T-07/scn/` 8, `docs/evidence/T-07b/stop3/scn/` 3, `target/tests/fixtures-t11/` 2,
  `target/tests/fixtures2d/` 4. Every one holds `lidar_latency_ticks`; `fixtures2d/d-max.scn` also holds
  `log_latency_ticks`. None holds an allowance key (none exists yet).
- **Committed contract-5 sections**: `git grep -c 'SCENARIO sha256=.* contract_version=5 ' 2ac2596 -- docs/evidence`
  -> 19 SCENARIO lines in five run excerpts of T-07 (15) and T-07b (4) (and one review transcript line). These are
  among the 33 T-07-form sections the identities of T-15 and T-16 replay (R373 item 4).

## 1. Q-P1 The generator (spec D7.3 (a), OR14: "not written out" until now; R373 item 2 lets the plan propose)
Proposal (ruled text in section 2.2's "The generator"):
- **The integer method.** SplitMix64 in unsigned 64-bit arithmetic (sums and products mod 2^64). `mix(z)`:
  `z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9; z = (z ^ (z >> 27)) * 0x94D049BB133111EB; return z ^ (z >> 31);` and the
  step constant `0x9E3779B97F4A7C15`: three constants and four lines, as D7.3 (a) asks.
- **Seed handling.** One stream per use: stream 1 the log delays, stream 2 the lidar ages. A stream starts from the
  state `stream × 2^32 + seed`. The seed is at most 999999999 < 2^30, so no two (seed, stream) pairs share a start.
- **Index, not order.** The i-th value of a stream (i from 1) is `x_i = mix(start + i × 0x9E3779B97F4A7C15)`, which
  is SplitMix64's i-th output from that start. Write n's delay uses stream 1's x_n; tick k's age uses stream 2's
  x_(k+1). Every value is a pure function of (seed, stream, index): there is no order of drawing, no state carried
  between draws, and an override of one index moves no other value (minimize needs that, R177).
- **Range.** A value in lo .. hi is `lo + (x mod (hi − lo + 1))`. Bias, stated (`gen-vectors.txt`): for 101 values,
  79 values have one preimage more than the other 22 out of about 1.8 × 10^17 each (relative excess 5.5 × 10^-18);
  for 51 values, 2.8 × 10^-18. When lo = hi no draw is made.
- **Seed needed** only when a range has lo < hi: such a file without `seed` is refused (`missing_seed`, Q-L6).
- **Sample values** (`gen-vectors.txt`): SplitMix64 from state 0 gives `0xE220A8397B1DCDAF 0x6E789E6AA1B965F4
  0x06C45D188009454F`. The first equals the value the builder recalls as the published reference's first output for
  state 0; it was not checked against the reference (no network): UNVERIFIED. For the example file of section 2.2
  (`seed=42`, log 0 .. 20 with `log_delay=3:100`, lidar 1 .. 8 with `lidar_age=10:50`): d_1 .. d_12 =
  `12 17 100 12 0 1 12 17 13 19 20 19`; raw ages of ticks 0 .. 15 = `1 2 8 4 8 8 7 5 8 5 50 5 1 7 7 5`; applied
  L_0 .. L_15 = `1 2 3 4 5 6 7 5 6 5 6 5 1 2 3 4` (the override 50 at tick 10 is applied as 6 by the monotone rule).
- **How C and the model are shown to draw the same values** (R373 item 3): a host driver `tests/host/t11b_host.c`
  (new; built against `target/include`) prints `draw SEED STREAM I LO HI` and, for a scenario file, d_1 .. d_N and
  L_0 .. L_T as simd's core computes them; `test_t11b_gen.py` compares them with the model's (written from the ruled
  text, apart from the C) on the known values above, on every seed of a 1000-seed set (each stream, indices 1 .. 300,
  ranges 0 .. 0, 0 .. 100, 0 .. 50 and random ones), and on the edge indices 1, 2^32 and 999999999. The A4 test
  (section 6) then compares whole runs.

## 2. Q-P2 The draft document text (R373 item 2: additions only, lines of at most 120 characters, "new in v5")
Each block below is appended at the end of its document, after its last line today (device-contract.md 547 lines,
scenario-format.md 481, trace-format.md 667); no existing line changes (Q-L3 asks about one stale sentence). The
blocks are the text proposed for the ruling; the words marked by a Q-L are the lead's to choose. Between the
`~~~` marks, byte for byte (the `~~~` lines are not part of the text).

### 2.1 `docs/device-contract.md` (D6.2 (a), D6.3 (a), D6.8 (d), D6.10 (a); rows A1-A21)
~~~
## Allowances: per-reply log delays and per-tick lidar ages (T-11b; spec D6.2 (a), D6.3 (a), D6.10 (a); new in v5)
- **Allowance runs.** A contract-5 run whose scenario holds an allowance key (`seed`, `log_delay_min`,
  `log_delay_max`, `log_delay`, `lidar_age_min`, `lidar_age_max` or `lidar_age`; `docs/scenario-format.md`,
  "Allowance keys") is an allowance run. In it the two clauses below take the place of the one delay of "Log" and the
  one latency of "Lidar"; every other rule of a contract-5 run is kept. A contract-5 run with no allowance key, and
  every contract-4 run, keeps one delay and one latency per run. New in v5.
- **Each log reply's delay (spec D6.2 (a)).** The n-th write the log accepts in the run (n from 1; every connection,
  in the order simd accepts them) is replied at the start of tick a + d_n, where a is the tick it was accepted in and
  d_n, 0 .. 100 ticks, is the scenario's delay for write n. A refused write (`EAGAIN`, `EINVAL`, `EMSGSIZE`) is not
  accepted and takes no n. Replies to writes that wait at once may come in any order. Kept from "Log": at most 32
  writes wait at once and the 33rd gets `EAGAIN`; `EINTR` on an unblock; `EBADF` on a close; `EIO` at the run's end;
  a 0-byte write gets `EINVAL` or 0. New in v5.
- **Each tick's lidar age (spec D6.3 (a)).** The reading reported during tick k is the measurement of tick k − L_k,
  where L_k, 0 .. 50 ticks, is the scenario's age for tick k after the monotone rule: L_0 is tick 0's age, and
  L_k = min(the age for tick k, L_(k−1) + 1). So `measured_tick` never goes backwards. While k < L_k there is no
  measurement yet: `valid` 0, `measured_tick` 0 and `range_mm` 10000, as "Lidar" says before tick L; once valid, a
  reading is never invalid again but under F6. Every read during one tick returns the same reading, and the scan
  reports the scan of the same tick k − L_k. An age over 50 is not an allowance: only F6 makes one. New in v5.
- **The version-3 status (spec D6.8 (d)).** In an allowance run `age_max_ticks` is the largest age the scenario can
  give a tick: the larger of `lidar_age_max` and the largest `lidar_age` override. New in v5.
- **Refused messages (spec D8.5 (a)).** simd records each message it refuses for its content or size on a REJECT
  line (`docs/trace-format.md`, "REJECT and the allowance records"); the reply a client gets is the one this
  document gives, unchanged. New in v5.

### The allowance map (spec D6.10 (a); new in v5)
Each row of `docs/evidence/S-01/allowances.md` and the clause of this document that states it in version 5. "Kept":
version 4's clause, kept word for word (spec D6.1 (a)).

| Row | Allowance | Version 5 |
|---|---|---|
| A1 | the lidar reading's age, 0 .. 50 ticks | per tick and monotone: "Allowances", "Each tick's lidar age" |
| A2 | no measurement before tick L | kept while k < L_k: "Each tick's lidar age"; later only under F6 |
| A3 | range rounded up; 0 inside the footprint; 10000 else | kept: "Lidar: `/dev/sim/lidar`"; per beam: "Scan" |
| A4 | a read never blocks; one reading per tick | kept: "Each tick's lidar age"; only F6 variant b holds a read |
| A5 | a log write waits 0 .. 100 ticks | per reply: "Allowances", "Each log reply's delay" |
| A6 | the 33rd waiting write gets `EAGAIN` | kept: "Log: `/dev/sim/log`"; "Each log reply's delay" |
| A7 | a waiting write may end `EINTR` | kept: "Log: `/dev/sim/log`"; "Each log reply's delay" |
| A8 | a waiting write may end `EBADF` | kept: "Log: `/dev/sim/log`"; "Each log reply's delay" |
| A9 | a write still waiting at the end gets `EIO` | kept: "Log: `/dev/sim/log`"; "Each log reply's delay" |
| A10 | a 0-byte write gets `EINVAL` or 0 | kept: "Log: `/dev/sim/log`"; "Each log reply's delay" |
| A11 | a late tick stretches simulation time | not an allowance (D6.10): the timing gate's; "Ticks" kept |
| A12 | the lease's wall length varies inside one tick | kept: "Lease and command expiry" |
| A13 | a second writer gets `EBUSY` | kept: "Single writer" |
| A14 | a write open refused `EPERM` under the policy | kept: "Security policy (F4, version 4)" |
| A15 | DISCONNECTED late with a shared fd | kept: "Known limitation: `dup()` and `fork()` (R3)" |
| A16 | the events ring keeps the newest 64 | kept: "Events devctl (R4)"; "Events version 3" |
| A17 | replay mode refuses write opens | not an allowance (D6.10): a replay has no controller |
| A18 | the plant brakes at 10 .. 20000 mm/s² | range kept; the status tells it: "Status version 3" |
| A19 | the plant speeds up at 10 .. 20000 mm/s² | as A18 |
| A20 | where and when the person appears | not an allowance (D6.10): a world parameter of the scenario |
| A21 | contact may overlap by one tick's travel | not an allowance (D6.10): a plant fact for the checker |
~~~

### 2.2 `docs/scenario-format.md` (D6.2 (a), D6.3 (a), D7.3 (a), D7.4 (a), D7.7 (a), OR2, OR3, OR8-OR11, OR14)
~~~
## Allowance keys (T-11b; spec D7.3 (a), D7.4 (a), D7.7 (a), OR2, OR3, OR8-OR11, OR14; new in v5)
A contract-5 file may hold the keys below. A file that holds any of them is an **allowance file**, and its run an
allowance run (`docs/device-contract.md`, "Allowances"). Each key is new in v5 and is refused in a contract-4 file
(OR8, `v5_key_in_v4_file`). Numbers have the form of "File format". A contract-5 file that holds none of them is read
and run as "Keys new in v5" says, its `lidar_latency_ticks` and `log_latency_ticks` included: the rules OR2 and OR3
below apply to allowance files.

| Key | Allowed values | Meaning |
|---|---|---|
| `seed` | 0 .. 999999999 | the generator's seed (below); required when a pair of bounds below differs |
| `log_delay_min` | 0 .. 100, with `log_delay_max` | the smallest delay, in ticks, the generator gives a log write |
| `log_delay_max` | 0 .. 100, with `log_delay_min` | the largest; a fixed delay n is both bounds n |
| `log_delay` | `<n>:<ticks>`: n 1 .. 999999999, ticks 0 .. 100 | write n's delay; may repeat |
| `lidar_age_min` | 0 .. 50; required in an allowance file | the smallest age, in ticks, the generator gives a tick |
| `lidar_age_max` | 0 .. 50; required in an allowance file | the largest; a fixed age L is both bounds L |
| `lidar_age` | `<tick>:<age>`: tick 0 .. `ticks_total`, age 0 .. 50 | tick k's age before the monotone rule; repeats |

- **Repeats (spec D7.7 (a)).** `log_delay` and `lidar_age` may each appear up to 256 times (`too_many_overrides` on
  the 257th); every other key at most once. A repeated n, or a repeated tick, is refused (`duplicate_override`,
  OR10); the lines may come in any order.
- **Refused at the line.** A `seed` not a number: `seed_out_of_range`. A `log_delay_min`, `log_delay_max` or
  `log_delay` value not of its form or out of its range: `log_delay_out_of_range`. The same for the three lidar keys:
  `lidar_age_out_of_range` (OR11).
- **Refused after the last line**, after every check of the sections above, in this order: `log_latency_ticks` or
  `lidar_latency_ticks` in an allowance file (`v4_key_in_v5_file`, OR2, OR3); no lidar bound in it
  (`missing_lidar_age`, OR3); one bound of a pair without the other (`unpaired_bound`, OR9); a minimum over its
  maximum (`bounds_reversed`, OR9); a `lidar_age` tick over `ticks_total` (`lidar_age_out_of_range`, OR11); a pair
  of bounds that differ with no `seed` (`missing_seed`).
- **The generator (spec D7.3 (a), OR14).** SplitMix64 in unsigned 64-bit arithmetic (every sum and product mod 2^64):
  `mix(z)` is `z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9; z = (z ^ (z >> 27)) * 0x94D049BB133111EB; return
  z ^ (z >> 31)`. Stream 1 is the log delays and stream 2 the lidar ages. A stream's i-th value (i from 1) is
  x_i = mix(stream × 2^32 + seed + i × 0x9E3779B97F4A7C15): SplitMix64's i-th output from the state
  stream × 2^32 + seed. A value in lo .. hi is lo + (x_i mod (hi − lo + 1)). Its bias is small: for 101 values, 79 of
  them have one preimage more than the other 22, out of about 1.8 × 10^17 each.
- **Write n's delay d_n** (n from 1: the n-th write the log accepts): t when a line `log_delay=n:t` exists; else
  `log_delay_min` when the bounds are equal; else stream 1's x_n drawn into `log_delay_min` .. `log_delay_max`; 0 when
  the file has no log bounds (OR2: a file with no `log_delay` key delays no write).
- **Tick k's age L_k** (k from 0): the raw age is a when a line `lidar_age=k:a` exists; else `lidar_age_min` when the
  bounds are equal; else stream 2's x_(k+1) drawn into `lidar_age_min` .. `lidar_age_max`. L_0 is tick 0's raw age
  and L_k = min(the raw age, L_(k−1) + 1): the applied age (spec D6.3 (a)), computed for every tick, F6's included.
  A value depends only on the seed, its stream and its own n or k, so an override changes no other value.
- **F5 (OR2).** An allowance run declares F5 when a write's delay can be 1 or more: `log_delay_max` of 1 or more, or
  a `log_delay` line of 1 or more ticks. Its FAULT line is in `docs/trace-format.md`, "REJECT and the allowance
  records".
- **The SCENARIO line (spec D7.3 (a), D7.7 (a)).** An allowance file's line leaves out `lidar_latency_ticks` and
  `log_latency_ticks` (the file has neither) and adds, after the F6, F7 and F8 keys and before the 2D keys, the
  allowance keys the file holds, in this order: `seed`, `log_delay_min`, `log_delay_max`, each `log_delay` line in
  file order, `lidar_age_min`, `lidar_age_max`, each `lidar_age` line in file order.

An allowance file (the example of the generator's sample values; 1D, 600 ticks):
```
name=allow-example
ticks_total=600
robot_start_mm=0
person_x_mm=5000
person_appear_tick=none
accel_mm_s2=1000
brake_mm_s2=2000
contract_version=5
seed=42
log_delay_min=0
log_delay_max=20
log_delay=3:100
lidar_age_min=1
lidar_age_max=8
lidar_age=10:50
```
Its first delays d_1 .. d_6 are 12 17 100 12 0 1, and its applied ages L_0 .. L_11 are 1 2 3 4 5 6 7 5 6 5 6 5.
~~~

### 2.3 `docs/trace-format.md` (D3.3, D3.4, D8.4 (a), D8.5 (a), D8.6 (a), D8.7 (a))
~~~
## REJECT and the allowance records (T-11b; spec D3.3, D3.4, D8.4 (a)-D8.7 (a); new in v5)
Lines new in a section of the T-07 form (and the 2D form), each new in v5:
```
REJECT <tick> pid=<n> device=<motor|log|lidar|scan> reason=<word> seq=<n> bytes=<n>
FAULT 0 F5 delay_max=<n>
```
- **REJECT** (spec D8.5 (a), D3.4): one line for each message a device refuses for its content or size during ticks
  0 .. `ticks_total`, printed among its tick's events in the order they happened. Recorded evidence only: it is not
  accept-log input (the parser refuses it), no plant rule reads it, and a replay (which has no clients) has none.
- `pid`: the kernel's client pid of the message, as on CLIENT. `seq`: for the motor, the `seq` its REJECT event
  records ("Events devctl": 0 for `SIZE` and `EXPIRED`); 0 for the other devices. `bytes`: the write's size, or the
  size the read asked for.
- `reason`, by device: motor `SIZE`, `MAGIC`, `VERSION`, `VELOCITY`, `SEQ`, `EXPIRED` or `YAW` (the command's reason,
  "Validation order and error codes"); log `SIZE` (over 256 bytes, `EMSGSIZE`) or `EMPTY` (0 bytes, `EINVAL`, when the
  write reaches simd); lidar and scan `SHORT` (a read smaller than the reading, `EMSGSIZE`). No other refusal is a
  REJECT: `EAGAIN`, `EBADF`, `EBUSY`, `EPERM` (DENIED records a policy's), `ENOTTY` and `ENOSYS` refuse no content,
  and `/dev/sim/ctl`, the lab's own device, has no REJECT.
- **Buffer** (spec D8.6 (a)): REJECT records have their own buffer of 4096; SUMMARY's `reject_total` counts every
  refusal of ticks 0 .. `ticks_total`. Past the first 4096 a refusal is counted and not kept, and `lost` and
  `complete` do not change.
- **SUMMARY** in this form carries `reject_total=<n>` between `max_lateness_ns` and `lost` (0 in a replay).
- **F5 in an allowance run** (`docs/scenario-format.md`, "Allowance keys"; OR2): `delay_max` is the largest delay the
  scenario can give a write (the larger of `log_delay_max` and the largest `log_delay` override), at least 1. A run
  that is not an allowance run keeps `FAULT 0 F5 log_latency_ticks=<n>`.
- **The SCENARIO line** of an allowance file carries the allowance keys and leaves out `lidar_latency_ticks` and
  `log_latency_ticks` (`docs/scenario-format.md`, "Allowance keys").
- **Each value used, from the records** (spec D8.4 (a): simd writes no compliance verdict). The scenario file alone
  gives every d_n and L_k. The section's LOG lines, in file order, are writes 1, 2, ...: for `replied` and `lost`,
  `done_tick − tick` is d_n; for `unblocked` and `closed`, `tick <= done_tick < tick + d_n`; for `end`,
  `tick + d_n > ticks_total`. TRACE k, outside F6: with `rep_valid` 1, `tick − rep_tick` is L_k; with `rep_valid` 0,
  k < L_k; during F6 it holds F6's reading. A value no record shows (a write n after the last LOG line) is unused.
  A section with `lost` above 0 shows only part of them.
- **Determinism** (the addition to the claim above, spec D8.5 (a)): REJECT lines join DENIED and CLIENT, and SUMMARY's
  `reject_total` joins the fields that may differ (a replay has no clients).
- The readers learn these lines in T-12 and refuse them until then (spec D8.7 (a)).
- **Cost:** 4096 records of 32 bytes (128 KiB) beside the other buffers; about 70 bytes of serial log per REJECT line.
~~~

## 3. Q-P3 What records show each used value (spec D8.4 (a))
- **Log delays.** LOG lines are kept in accept order (`sim_rule_log_accept` makes the record when it accepts,
  `target/include/sim_core.h:857-877`; the print loop prints records in their order, `:2009`), so the n-th LOG line
  is write n. `replied`/`lost` show d_n exactly (`done_tick − tick`); `unblocked`, `closed` and `end` show a bound
  only (the write stopped waiting before its due tick, or the run ended first). The record cannot show d_n there:
  no reply was made.
- **Lidar ages.** TRACE's `rep_tick` and `rep_valid` (`sim_core.h:1439-1447`) show L_k exactly when valid; when
  invalid they show k < L_k; under F6 the line shows the held reading (`:1448-1452`), not L_k.
- **What else would be needed so nothing goes unrecorded:** a record of d_n for writes that end before their reply and
  of L_k for invalid and F6 ticks. Every such value is still reproducible from the scenario file alone (the
  generator is a function of the file), and D8.4 (a) as ruled says "the existing LOG and TRACE fields already record
  them" and lists values no record shows as unused. **Proposal (Q-L9 (a)):** no new line or field; the recomputation
  (scope 4, `recompute.py`) prints for each value one of `shown` (equal), `bounded` (the record agrees with the bound
  above), `unused` (n after the last LOG line) or `F6` (held reading), and any `mismatch`. (b), if the lead wants
  every used value shown: an evidence-only line per value, which D8.4 (a) did not ask for.
- **Which values were drawn and which overridden** needs no record either: the SCENARIO line carries every allowance
  key (section 2.2), so the line plus the ruled generator give the schedule; the scenario's sha256 on SCENARIO ties it
  to the file.

## 4. Q-P4 simd: where the delay and the age are applied, the monotone rule, F6, F5, the REJECT buffer
Design rule (R366's pattern, and the pins of section 9): every contract-4 path and every line a committed mutant
patch or a test literal pins stays byte for byte; the new rules are new functions, and new lines placed outside every
pinned context. Line numbers are HEAD's.

**The parsers** (`target/include/sim_scenario.h`, `target/include/run_faults.h`, two C implementations kept apart, as
R333 A1's parity asks):
- New keys appended to `enum sim_key` before `SIM_K_COUNT` (`sim_scenario.h:139-147`) and to `sim_key_names`
  (`:149-155`); the same in `rf_key_names` (`run_faults.h:239-245`), which `test_t11_reader.py`'s R4 compares.
- New fields after `obstacle[]` in `struct sim_scenario` (`sim_scenario.h:82-116`): `allow` (1 in an allowance file),
  `seed`, the two pairs of bounds (`SIM_KEY_ABSENT` when absent), and up to 256 overrides of each kind in file order.
- Line rules: one branch per new key in the key switch, with the reason texts of section 2.2 in the file's
  `why` form (`"is not ... (word, RULE)"`, `:354-520`); the duplicate check (`:344`, `run_faults.h:383`) gains the two
  repeatable keys (an edited condition, not pinned: section 9).
- After the last line: the missing-key loop (`sim_scenario.h:545-551`, `run_faults.h:450-455`) skips
  `lidar_latency_ticks` in an allowance file (one edited condition; the message `"missing key '%s'"`, pinned by
  `test_sim_core.py:144` and `test_sim_log.py:127`, is kept); a second OR8 loop for the new keys after the first
  (`:563-569`, `run_faults.h:457`); the allowance file checks of section 2.2 appended after the last existing check,
  so every existing reason keeps its order.
- 16384 bytes: already a contract-5 file's limit (`SIM_SCENARIO_V5_MAX_BYTES`, `:57`).

**The generator and the schedule** (a new header `target/include/sim_allow.h`, included by `sim_core.h`): `sim_mix`,
`sim_draw(seed, stream, i, lo, hi)`, `sim_log_delay(sc, n)` and `sim_age_raw(sc, k)` (an override found by a scan of
at most 256 entries), all integer, no clock, no I/O.

**The log delay** (`sim_core.h`): `sim_rule_log_accept` (`:857-877`) sets `due` at `:869`, which is inside T-03a
mutant m19's context (`:866-872`, `docs/evidence/T-03a/mutants/m19.patch`). The new lines go after `:874`, before
`s->nlogw++;`: in an allowance run, `s->log_n++` and `due = tick + sim_log_delay(&s->sc, s->log_n)`. So n counts
every accepted write (not an `EAGAIN` one, which returns at `:861-863`; not a refused one, which never gets here),
also when its LOG record is lost. A live write and a replayed LOG entry both come through this function
(`sim_rule_replay`, `:1461`), so the replay's due ticks and its outcome checks use the same d_n. `sim_log_due` and
`log_write`'s immediate reply (`simd.c:672-676`) already serve d_n = 0.

**The lidar age** (`sim_core.h:1421-1458`): `uint64_t lat = s->sc.lidar_latency_ticks;` (`:1424`) is inside T-02
mutant m8's context (`:1421-1426`) and stays. New lines after the base block and before the F6 block (`:1448`): in
an allowance run, `lat = sim_age_next(s, k)` (the applied L_k: `min(raw, previous + 1)`, the previous kept in a new
field of `struct sim`, tick 0 taking its raw age), and `rep_valid`, `rep_tick` and `range_rep_mm` recomputed from it
as the base block does. Then the F6 block (`:1448-1452`) replaces the reported reading as today, so F6 wins; the
chain of L_k goes on under F6, so after F6 the age continues from where the rule left it. `lat` is then handed to
`sim_rule_sample_2d` (`:1454`), so the scan shares the age (D6.3 (a)).

**The version-3 status** (`sim_core.h:1305`): one new line after it: in an allowance run `age_max_ticks` is the
larger of `lidar_age_max` and the largest override age.

**F5** (`sim_rule_scenario_faults`, `:962-982`): the old block (`:964-966`) never fires in an allowance run
(`log_latency_ticks` is refused there, so 0). A new block after it records F5 at tick 0 when a delay can be 1 or more,
with `delay_max` as its value; the print branch (`:2032`) gains the allowance form of section 2.3.

**REJECT** (spec D8.5 (a), D8.6 (a), D3.4):
- The core: a REJECT buffer handed in by the caller as `rec2d` is (`sim_reject_buffer(s, buf, 4096)`), and one rule
  `sim_rule_reject_note(s, device, pid, reason, seq, bytes)` that counts `reject_total` and keeps the record while
  fewer than 4096 are kept; nothing after the run's end (as `sim_rec_new`, `:836-852`); `lost` untouched. Each record
  keeps `ntrev` at its making, so the print loop (`:2009-2083`) prints, before each event record, the REJECTs made
  before it, and the tick's remaining ones after the tick's last event: the order they happened. The motor's
  `seq` and reason come from the motor's REJECT event that `sim_reject` (`:748-754`, mutant m2's context, kept) has
  just recorded.
- simd: the refusing handlers stay byte for byte (`motor_write` `simd.c:291-341` holds lines `test_t11_simd_source.py`
  pins at `:240-250`; `lidar_read`'s `EMSGSIZE` is mutant m15's context, `:456-461`; `log_write` is m16's and m21's,
  `:669-679`). Four new wrappers are set in the `io_funcs` tables instead (`:1131`, `:1152`, `:1166`, `:1191`):
  `motor_write_rec` notes a REJECT when `S.st.rejected` grew during `motor_write` (exactly the `sim_reject` calls:
  never `EBADF` or `EIO`); `log_write_rec` when `log_write` returned `EINVAL` for 0 bytes (`EMPTY`) or `EMSGSIZE`
  for over 256 (`SIZE`); `lidar_read_rec` and `scan_read_rec` when the read returned `EMSGSIZE` (`SHORT`). The pid is
  `ctp->info.pid`; the wrappers do no I/O (`test_simd_source.py`'s HANDLERS rule, applied to them by a new test).
- simd's main allocates the buffer beside the others (`simd.c:1092-1101`, a new line) and hands it in.
- SUMMARY (`sim_core.h:2085-2096`): the two committed `fprintf` lines stay; a new branch before them prints the
  new form's SUMMARY with `reject_total` (Q-L2).

**SCENARIO line** (`sim_scenario_format`, `sim_scenario.h:658-724`): an allowance file is printed by a new function
beside it (its line can be about 11 000 characters longer: 256 overrides of each kind; `SIM_SCENARIO_LINE_MAX`,
`:65`, stays 2560 for every other file); `sim_print_head` chooses by `allow`.

**Memory and time:** 4096 × 32 bytes; per tick one `mix` (three multiplications) and a scan of at most 256
overrides; per log write the same. UNVERIFIED on QNX until the block (A6 reads `pidin` as T-11 did, Q-P6).

## 5. Q-P5 Keeping a v4 controller's rows apart (spec D6.1 (a)), and what the readers will need (T-12's list)
- **What marks an allowance row:** its LAUNCH line's `contract=5` and its SCENARIO line's allowance keys (section 2.2);
  nothing else is needed from simd. Whether the row's *controller* was written to version 4 is not a device fact:
  it belongs to the controller's declaration (the matrix's and the campaign's controller list, T-13). **Proposal
  (Q-L10 (a)):** no new record in T-11b; T-12 reports a row in D6.1's separate table when its scenario is an
  allowance file and its controller is declared version 4 (the four committed controllers are: each was written to
  version 4's text, `docs/evidence/S-01/allowances.md:69-74`). (b): the runner records a declared contract on RUN
  (`controller_contract=4|5`), a runner change this card's scope does not name.
- **T-12's list** (the report repeats it, A9):
  1. REJECT's form, its device and reason words (section 2.3), and that it appears only in live new-form sections.
  2. D3.3's split of the words: counted `SIZE`, `MAGIC`, `VERSION`, `VELOCITY`, `SEQ`, `YAW` (motor), log `SIZE`,
     `SHORT`; listed, not counted: motor `EXPIRED`, log `EMPTY`.
  3. SUMMARY's `reject_total`, its place, and D3.5 (a)'s case (3): `reject_total` above the REJECT lines kept.
  4. The allowance form of `FAULT 0 F5`.
  5. An allowance file's SCENARIO line: no `lidar_latency_ticks` or `log_latency_ticks`, the allowance keys in their
     order, up to about 13 300 characters (the plan's arithmetic: 256 × 24 + 256 × 19 more than today's longest 2D
     keys of 2125; a reader with a fixed line buffer, `sim_trace_read.h`, needs room; the step's test measures it).
  6. The recomputation rules of section 2.3 (LOG order is write order; `shown`/`bounded`/`unused`/`F6`), and the
     generator, which the checker or witness reimplements from the ruled text (R53).
  7. The version-3 status's `age_max_ticks` in an allowance run.
  8. The determinism claim's additions (REJECT lines; `reject_total`).
  9. D6.1's separate table (Q-L10).
  10. A contract-5 file without an allowance key keeps `lidar_latency_ticks` (Q-L1 (b)): one fixed age, as before.

## 6. Q-P6 Tests, seeds, mutants, the block's rows and the readout's lines
Each step red first, then green, from clean builds (CLAUDE.md); every failure message starts with its tag.
- **A2 (docs):** `docs/evidence/T-11b/doc_check.py`: each block of the ruled text (copied by script from the ruling's
  committed file, SP-01's rule) is in its document once, at the end, SAME; `git diff` of the three documents from the
  card's first commit shows added lines only; no added line over 120 characters; each of the 21 rows of D6.10's table
  found in the allowance map with its clause name, each clause name found as a heading or bold lead in the document.
  Red: on today's documents. Planted copies: a changed word, a dropped row, a 121-character line, a changed old line.
- **A3 (grammar):** `tests/host/test_t11b_grammar.py`: a table of cases (each a file's bytes, its expected reason
  word or OK), every rule of section 2.2 at least once on each side of its edge (seed 999999999 and 1000000000;
  bounds 100/101 and 50/51; n 0, 1 and 999999999; tick `ticks_total` and one more; the 256th and 257th override; a
  repeated n and tick; each OR2/OR3 key; one bound alone; reversed bounds; differing bounds without `seed`; each new
  key in a contract-4 file; the 16384-byte limit with 256 overrides of each kind), run through simd's parser
  (`sim_host scenario`), the runner's reader (`run_reader_host`, as `test_t11_reader.py` does) and the model's
  `scenario_check` (extended); all three give the same word. Plus every committed `.scn` file: same result on all
  three as before the change (the 19 contract-5 ones accepted).
- **Generator:** `tests/host/test_t11b_gen.py` with `tests/host/t11b_host.c` (section 1).
- **A4 (allowances):** `tests/host/test_t11b_allow.py`: at least 1000 seeded allowance files from the model's random
  case maker (bounds, overrides, seed, F6 sometimes, 1D and 2D), each with a random accept log valid under its d_n
  (a new log-write maker beside `random_log_writes`, which stays), replayed through the C core (`sim_host
  replay-new`, unchanged) and compared with the model line for line: every TRACE field but `wall_ns`, every LOG and
  FAULT line, SUMMARY; and the drawn values through `t11b_host`. Named edge cases: d_n = 0 (reply in the same
  handler), d_n = 100, the monotone rule cutting an override (the example's tick 10), a drop of many ticks at once
  (allowed), F6 across an age step, the status's `age_max_ticks`, an override beyond the bounds, n past the last
  write (unused).
- **A5 (REJECT):** `tests/host/test_t11b_reject.py` with `t11b_host.c`'s live-script mode, which drives the core as
  the wrappers do: each refused kind (seven motor reasons in both write paths, log `SIZE` and `EMPTY`, lidar and scan
  `SHORT`) gives its line with every field; `EAGAIN`, `EBADF` and `EIO` give none; order among ACCEPT, WRITER, LOG,
  DENIED and CLIENT lines of one tick; a flood of 5000 kept 4096 with `reject_total=5000`, `lost=0`, `complete=1`;
  nothing after the run's end; a replay has none.
- **Source:** `tests/host/test_t11b_simd_source.py`: the four wrappers set in the tables and nothing else changed
  there; each wrapper's condition; no I/O in them; the old handlers' text equal to their text at the card's first
  commit (stricter than today); the new core functions free of wall tokens (`test_simd_source.py`'s rule).
- **A7 (unchanged):** `tests/host/test_t11b_unchanged.py`: every committed `.scn` without an allowance key, and 300
  random v4 and v5 cases, through today's core (HEAD's headers by `git show` into a scratch folder) and the new one:
  the same bytes, but for the SUMMARY field of Q-L2 (taken out before the comparison, and the test says so); and
  both identities (`docs/evidence/T-15/identity.py`, `T-16/identity.py`) at each step and the close.
- **Mutants** (`docs/evidence/T-11b/mutants.py`, each a one-place change, each caught by its named test): streams
  swapped; the start without the 2^32 shift; `hi − lo` for `hi − lo + 1`; an override not winning; the monotone `min`
  dropped; `+ 0` for `+ 1`; L_0 from the rule with a previous age 0; n counting an `EAGAIN` write; n counted at the
  record (a lost record skips n); the buffer 4095 or 4097; an overflow setting `lost`; `reject_total` not counting a
  dropped record; F5 not declared for a file with overrides only; OR2 not refused in simd's parser and, apart, in the
  reader; `duplicate_override` not refused; the lidar tick bound `ticks_total − 1`; the scan wrapper missing; the motor
  wrapper noting `EIO`; `age_max_ticks` without the overrides; the allowance block after the F6 block.
- **The recomputation** (scope 4): `docs/evidence/T-11b/recompute.py SCENARIO SECTION`: the model's d_n and L_k
  (it imports `tests/host/sim_model.py`, read-only, apart from simd's C), compared with the LOG and TRACE lines as
  section 2.3 says; prints one line per kind with counts (`shown`, `bounded`, `unused`, `F6`, `mismatch`) and the
  first mismatch; `RECOMPUTE=SAME` when there is none. Tries: a planted section with one LOG done tick moved, one
  `rep_tick` moved, one line dropped, an F6 tick, an `end` write; each seen.
- **The block** (R373 item 5; R370: images built in the owner's command; R372: the command given alone): fixtures in a
  new folder `target/tests/fixtures-t11b/` (no suite test walks it, section 9 F); a new probe
  `target/tests/reject_probe.c` (written from the contract only, as T-11's probes): run as a row's controller, it makes
  one of each non-motor refusal first (a 0-byte and a 300-byte log write, a 23-byte lidar read, a 159-byte scan read),
  then 4200 11-byte motor writes, and prints what each got. Rows (one boot):

  | Row | Controller, scenario | What it shows |
  |---|---|---|
  | a-ref1 | reference, `b-1d.scn` (1D, 3000 ticks, seed, log 0 .. 20 + one override, lidar 1 .. 8 + one) | d_n, L_k |
  | a-ref2 | reference, `b-2d.scn` (d-aisle's keys + allowances) | the scan sharing L_k in the 2D form |
  | a-lb | logblock, `b-1d.scn` | delays on a blocking writer (information) |
  | p-5 | contract_probe, `b-2d.scn` | each motor reason's REJECT beside the probe's own lines |
  | flood | reject_probe, `b-flood.scn` (2D, 400 ticks) | 4096 kept, `reject_total` = the refusals made |
  | c-4 | reference, `target/tests/fixtures/s1.scn` (contract 4) | the contract-4 new form (Q-L2) |

  The readout's lines: per row `RECOMPUTE` with its counts (every used value against the host's recomputation), the
  REJECT counts by device and reason, kept against `reject_total`, `lost` and `complete`, the probe's lines against
  the REJECT lines (`flood`, `p-5`), simd's memory by `pidin` (information); no verdict. The block's scripts are made
  from T-11's (`build-t11.sh`, `t11-run.sh`, `block-t11-2d.sh`), tried with stand-ins before the owner's run.

## 7. Conflicts found in reading (each a question in section 8)
- **C1, OR3 and OR2 against R373 item 4.** Taken for every contract-5 file, OR3 refuses `lidar_latency_ticks` in all 19
  committed contract-5 files (section 0) and OR2 `log_latency_ticks` in `d-max.scn`. simd would then refuse the files
  the 19 committed contract-5 sections were run from, so both identities (which replay them through the parser,
  R373 item 4) and "a contract-5 file with no allowance key behaves and prints as before" would fail, and the files
  can't be edited (Don't: a committed fixture or run). The plan therefore applies OR2 and OR3 to allowance files only.
- **C2, REJECT and `reject_total` in contract-4 runs.** D8.7 (a) puts REJECT in every new-form run and D3.5 (a) has
  K6 apply to every live new-form row, contract 4 included; R373 item 4 says a v4 file prints as before. A refusal is
  not something a client sees (the reply is unchanged), but a new line kind and a SUMMARY field are printed.
- **C3, stale sentences.** `docs/scenario-format.md:192-194` says the allowance keys "stay unknown keys" and "OR2 and
  OR3 (T-11) are not applied yet"; `docs/device-contract.md:293-295` ends the log's errors with "None of these is
  recorded." (two of them, `EINVAL` and `EMSGSIZE`, become REJECT lines in the new form). Additions only (R373 item 2)
  leave both in place, contradicted by the new sections.
- **C4, `age_max_ticks`** (`docs/device-contract.md:498-499`): "the age bound of spec D6.3 when a later card makes the
  age vary": the bound is the run's (section 2.1) or the contract's 50.

## 8. Questions for the lead (Q-L; the plan's recommendation first)
- **Q-L1 (C1) OR2/OR3's reach.** (a) Recommended: allowance files only; a contract-5 file without an allowance key is
  read as today. (b) Every contract-5 file: needs the 19 files' runs set aside from the identities and new fixtures,
  against R373 item 4 and the Don't list.
- **Q-L2 (C2) REJECT's reach.** (a) Recommended: every new-form section, contract 4 and 5 (D8.7 (a), D3.5 (a)); a
  replay has no REJECT and `reject_total=0`; R373 item 4's "print as before" read as: every committed form, and every
  existing line and field of the new form, prints as before. The suite tests that compare a new-form SUMMARY's text
  are listed by a trial at the step before any is changed, each change red first with D8.6 (a) as its reason.
  (b) Contract-5 sections only: a contract-4 run prints exactly as before, and K6 cannot apply to contract-4 new-form
  rows (a spec change to D3.5 (a)).
- **Q-L3 (C3).** (a) Recommended: leave `scenario-format.md:192-194` and `device-contract.md:293-295` as they are
  (additions only); the new sections say what applies from T-11b. (b) Allow the two changed sentences, the old text
  kept in the card's evidence.
- **Q-L4 SCENARIO line of an allowance file.** (a) Recommended: leave out the two v4-only keys (section 2.2). (b) Print
  them as `lidar_latency_ticks=none log_latency_ticks=none`, keeping today's positions.
- **Q-L5 Reason words.** (a) Recommended: as section 2.2 (`seed_out_of_range`, `log_delay_out_of_range`,
  `lidar_age_out_of_range`, `too_many_overrides`, `duplicate_override`, `v4_key_in_v5_file`, `missing_lidar_age`,
  `unpaired_bound`, `bounds_reversed`, `missing_seed`) and section 2.3 (motor reasons; log `SIZE`, `EMPTY`; `SHORT`).
  (b) REJECT reasons as errno names for log, lidar and scan (`EMSGSIZE`, `EINVAL`).
- **Q-L6 A missing seed.** (a) Recommended: refused when a pair of bounds differs (`missing_seed`). (b) Absent means
  seed 0.
- **Q-L7 Overrides against the bounds.** (a) Recommended: an override's value is checked against the contract's
  range (0 .. 100, 0 .. 50) only; the bounds are the generator's. (b) An override must lie inside its bounds.
- **Q-L8 The generator** (section 1): SplitMix64 as written, the start `stream × 2^32 + seed`, index-addressed values,
  stream 1 log and 2 lidar, `lo + (x mod (hi − lo + 1))`.
- **Q-L9 (Q-P3) Records of values the LOG and TRACE lines show only as bounds.** (a) Recommended: none new (D8.4 (a)).
  (b) An evidence-only line per value.
- **Q-L10 (Q-P5) D6.1's separate table.** (a) Recommended: no new record; T-12 reads the controller's declared
  version from the controller list. (b) A RUN field from the runner.
- **Q-L11 (C4) `age_max_ticks` in an allowance run.** (a) Recommended: the run's bound (section 2.1). (b) Always 50.
- **Q-L12 F5's allowance form.** (a) Recommended: `FAULT 0 F5 delay_max=<n>`. (b) `FAULT 0 F5 log_delay_min=<n>
  log_delay_max=<n> overrides=<n>`.

## 9. The pins on the files this plan changes (`pins.txt`, by script; NEXT 102 item 3)
Counts (`pins.txt` "COUNTS"; L: literals of Python scripts found in the file, of them held by a suite (S) or close (C)
script; N: tracked files naming the file; W, T: hash/blob and tail/count lines in S, C and lab files naming it; R:
ruling lines):

| File | L (S/C) | N | W | T | R |
|---|---|---|---|---|---|
| `docs/device-contract.md` | 145 (78) | 213 | 50 | 22 | 5 |
| `docs/scenario-format.md` | 31 (18) | 203 | 126 | 41 | 3 |
| `docs/trace-format.md` | 83 (55) | 275 | 263 | 49 | 4 |
| `target/include/sim_scenario.h` | 30 (9) | 181 | 35 | 28 | 0 |
| `target/include/sim_core.h` | 75 (43) | 315 | 92 | 45 | 1 |
| `target/sim/simd.c` | 107 (99) | 323 | 86 | 23 | 0 |
| `target/include/run_faults.h` | 23 (11) | 88 | 8 | 6 | 0 |
| `tests/host/sim_model.py` | 36 (22) | 117 | 31 | 31 | 3 |

How the plan keeps them:
- **L (literals).** The plan edits three existing lines in each parser (the duplicate check, the missing-key
  condition; `sim_scenario.h:344`, `:546`; `run_faults.h:383`, `:451`) and none of them holds a listed literal; every
  other change is new lines or new functions. In `sim_model.py`, `Run.sample`'s `lat` (`:548`) becomes a method call
  so an allowance run can override it (no listed literal there); new model code is appended. Check at each step:
  `pins.py` run again on the changed tree, and every (file, literal) pair of today's L list still found with the same
  count (a stricter check the step adds, with a planted miss shown failing).
- **P (committed patch contexts, 49 hunks).** Every T-02, T-03a and T-03b mutant hunk is found in today's files but
  m17's (`NOT FOUND`: `simd.c:834-839` changed since T-04d R166; pre-existing, and `make lab` applies patches with
  patch's default fuzz) and the T-04f, T-16 diffs (records of other changes). No planned line falls inside a found
  context: m2 (`sim_core.h:749-754`, `sim_reject`), m19 (`:866-872`, the `due` line), m8 (`:1421-1426`, `lat`), m15
  (`simd.c:456-461`), m16 and m21 (`:669-679`), m20 (`:707-726`) and the others (`pins.txt` "patch contexts").
  `test_sim_core2d.py`'s P2 (`:378-395`) applies all 16 `sim_core.h` patches at fuzz 0 in the suite.
- **W and T (hash, blob, tail and count pins).** For the documents: `test_contract_doc.py:197-199` compares version
  4's sentence with `1dd684d` (kept: nothing before line 548 changes); `test_t11_docs.py` (D1-D4: T-11's blocks once,
  "File format" equal to `82a9dfb`'s, `isolation.md`'s tail; none touched). Appending sections keeps every section's
  text as long as its reader stops at the next `## ` heading, as `test_t11_docs.py:54-61` and
  `test_checker_thresholds.py:61` do. For the code: no listed W or T line pins a whole file of the plan's; the ones
  naming SUMMARY texts are Q-L2's trial.
- **R (rulings).** Spec D6.1 (`spec-v1.md:1324`, version 4's clauses word for word: kept, nothing before the new
  sections changes); T-07's "added lines only" (`T-07.md:139`, T-07's); R369 item 3's S1 bullet (`T-11.md:197`,
  untouched); T-15 A2's section SAME (`T-15.md:104`: T-15's record; the appended section comes after the 2D
  section, whose own text does not change; that T-15's `a2_ruled.py` stops at the next heading is UNVERIFIED).
- **F (folder walks, 16).** The suite walks `target/tests/fixtures/` (`test_sim_replay.py:225`),
  `fixtures2d/` (`test_t17_grammar.py:238`) and one file folder (`test_t11_snapshot.py:97`); T-11's
  `build-t11.sh:191-193` counts `fixtures2d/` and `fixtures-t11/`. The plan's new folder `fixtures-t11b/` is walked
  by none of them; its files go into the image by T-11b's own build script.
- **Tests that build a scratch tree of `target/`** (CLAUDE.md, T-07 M3): T-11's three new programs needed no list
  change (commit `1fdb13f` touched none), so `reject_probe.c` is expected to need none; UNVERIFIED until the step-5
  suite.

## 10. Steps after the ruling (each one commit; the suite before each, read, then the commit in a separate call)
1. The documents: the ruled blocks copied by script from the ruling's committed file; `doc_check.py` red on today's
   files, green after, planted copies.
2. The grammar: A3's tests red; then `sim_scenario.h`, `run_faults.h` and the model's `scenario_check`; green; the
   reader parity; mutants of this step.
3. The generator and the allowances: the generator test and A4 red; then `sim_allow.h`, the core's lines of section
   4 and the model's allowance run; green; A7's unchanged test; both identities; `pins.py` check; mutants.
4. REJECT: A5 and the source test red; then the core's buffer and rule, simd's wrappers and main; green; the Q-L2
   trial before any old test changes; mutants; a compile try of simd with the SDP's headers in the sandbox as T-11's
   `compile-try.sh` (if the sandbox can't, the owner's `make target` is the first compile, A6).
5. `recompute.py` and its tries; `reject_probe.c`; `fixtures-t11b/`; the build and block scripts, tried with stand-ins;
   stop for the owner: `make target`, the build, then the one block command (R370, R372), with its sha256 for the
   lead's `APPROVED.txt`.
6. The readout, `paths_check.py` (A8, T-11's rules with this card's paths), the baseline gate at `fbc7860`, both
   identities, the report (A9, with section 5's list).

## 11. UNVERIFIED in this plan
- SplitMix64's first output from state 0 against the published reference (section 1; no network).
- Which suite tests compare a new-form SUMMARY's text (Q-L2's trial at step 4 lists them).
- That `ctp->info.pid` is the sender's pid on read and write messages as on opens (`simd.c:234` uses it on an open);
  to be read in the local QNX 8.0 documentation at step 4 and seen on QNX in the block.
- Whether a 0-byte `write()` reaches simd on QNX 8.0 in the block (A10: libc's choice); the readout reports which.
- That T-15's `a2_ruled.py` reads the 2D section only up to the next heading (section 9 R).
- That `reject_probe.c` needs no change in the build-chain tests' scratch trees (section 9).
- Memory and per-tick cost on QNX (section 4) until the block.
- The model's random case maker covering every rule of section 2.2 at least once in 1000 files: the test counts it.

## 12. Files this card will not touch (R373 "Don't")
A CHECKER_PATHS file, `host/freeze_check.py`, `tests/baseline/`, the thresholds, `target/include/lab_judge.h`,
`target/include/sim_trace_read.h`, `tests/host/sim_replay.c`, a committed fixture or run, another card's evidence,
`docs/spec-v1.md`, `docs/CONTEXT.md`, `docs/WORKFLOW.md`, `CLAUDE.md`, `.claude/`. No rule of the 2D plant changes and
no verdict is given. No QEMU run by the builder, no network, no sudo, no commit to `master`, no merge, rebase or push.
