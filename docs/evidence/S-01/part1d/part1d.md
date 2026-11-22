# S-01 part 1d: the R217 carry-over, prepared under P-01 item 5 (pre-run record)

Written and committed before any run. No QEMU has run for part 1d. Its first chance was P-01 item 5. The builder can't
run it: the sandbox refuses Unix sockets (the QEMU monitor), writes to `~/s01-scratch/`, and the SDP's traceprinter
license check (`~/.qnx` is read-denied). CLAUDE.md says that QEMU that can't start inside the sandbox goes to the
owner, so this is **one owner block**, ready to paste.

## What it runs (R217)
One shift-2 snapshot recording on the qcow2 copy, `Sn2q`. Then its health, its replay `Qn2q`, `compare Sn2q Qn2q`,
`decode Sn2q`, and `G Sn2q` (the reverse step).
- These are part 1c's F3 steps (`Snautoq`, `Qnautoq`, `G Snautoq`), with the shift 2 instead of `auto`.
- G's pass rule is R213's: after reverse-continue from hit 2, rip = `on_tick` and the instruction count equals hit 1's.
- No `sleep` option appears on any QEMU line.

## Files (this folder, docs/evidence/S-01/part1d/)
| File | SHA-256 | What |
|---|---|---|
| `s01-rr-1d.sh` | `b990699c…` | the new throwaway copy of `scratch-copies/s01-rr-1c.sh` (`d338fc19…`) |
| `diff-1c-1d.txt` | `74c51616…` | `diff -u` 1c → 1d (19 changed lines) |
| `block-1d.sh` | `707ec1ea…` (full in `trial-1d.txt` §4) | the owner block, also a run-block.sh block file (timeout, uses, icount-ref, icount-var) |
| `refuse-1b-block.sh` | `2e3dd7e5…` | a negative test only: a block naming part 1b's `s01-rr-1b.sh` (sleep=off), never to be approved |
| `trial-1d.sh` | `9b431f9e…` | the sandbox trial: dry runs only, no QEMU started |
| `trial-1d.txt` | | its output |

What changed from 1c (the diff):
- Two step lines: `Sn2q` (record, 3600 s cap, `snap=init`) and `Qn2q` (replay of Sn2q, 7200 s cap).
- G accepts only `Sn2q`, since G Snautoq ran in part 1c.
- The base-image choice matches `*autoq|*n2q`. Without that change, Sn2q would have run on the vmdk, which can't hold
  a snapshot (part 1b).
- `SELF` names the 1d copy.
- One message: `chain`'s refusal used to spell the sleep option. run-block.sh's check refuses that text anywhere, so
  the message says "the sleep option" instead. The trial found this (below).
- Header comments for all of the above.

## The sandbox trial (`bash docs/evidence/S-01/part1d/trial-1d.sh > build/p01/trial-1d.txt`, copied here)
- **§2, dry runs:** Sn2q, Qn2q, `G Sn2q`, compare, decode and health each print their lines and exit 0, creating
  nothing. `Snautoq` refuses, because its folder exists. `G Snautoq` refuses with "G replays the snapshot recording
  Sn2q (part 1d)".
- **§3, the QEMU lines word by word** against part 1c's committed `Snautoq/command.txt`, `Qnautoq/command.txt` and
  the QEMU line in `G-Snautoq/cmds.gdb.txt`, with the folder names mapped. In each of the three, the one differing
  word is `-icount`'s value, and it differs only in `shift=auto` → `shift=2`.
- **§4, run-block.sh `--check-only`** with a scratch APPROVED.txt listing the block:
  - `block-1d.sh`: `blockcheck: PASS`. That covers the two `icount=` assignments matching the references except
    `shift`, the two `-icount "$icount"` pass-throughs, and no sleep option.
  - `refuse-1b-block.sh`: `REFUSED` on s01-rr-1b.sh lines 374, 375 and 417 (the sleep=off lines). This is R216's
    correction applied mechanically to the very script that carried the mistake.
- **The first trial refused `block-1d.sh` for two reasons:**
  - 1d line 270 (inherited from 1c) holds the refusal message with the option spelled out. That was fixed in the 1d
    copy.
  - s01-1b.py line 377 has a Python format string containing `icount=%d`. s01-1b.py starts no QEMU, so it is no
    longer a `uses` file. Its hash is still checked by the block and by s01-rr-1d.sh's `TOOL_SHA`.
  - The checker was not loosened.

## Time and limits (UNVERIFIED until the run)
- The block's timeout is 10800 s (3 h): that is the binding cap. The script's own caps are larger (3600 s record,
  7200 s replay, 10800 s G).
- Expected about 25-30 minutes, from part 1c's shift-2 timings: Rn2 recorded in 133 s, Pn2 replayed in 654 s, and
  G at `auto` took 488 s against a 436 s replay.
- Under run-block.sh (R218), the block starts only between 06:00 and 20:39 New York time, because 10800 s plus the
  60 s grace must end by 23:40.
- Disk: a few hundred MB (part 1c's recordings were 242-294 MB). Memory: one QEMU, about 0.5 GB.

## Owner block (Ubuntu terminal app, repository root, outside the sandbox)
Check first:
```
cd ~/dev/crashlab
git log -1 --format=%h; git status --short | head
env | grep -o '^GIT_[^=]*'
pgrep -a qemu-system
ls -d ~/s01-scratch/runs/Sn2q ~/s01-scratch/runs/Qn2q ~/s01-scratch/runs/G-Sn2q 2>&1
sha256sum docs/evidence/S-01/part1d/s01-rr-1d.sh docs/evidence/S-01/part1d/block-1d.sh ~/s01-scratch/bin/s01-1b.py
```
- **Expect:**
  - the commit that holds this file;
  - nothing from `git status`, the GIT_* grep or `pgrep`;
  - three "No such file or directory" lines;
  - `b990699c…` for s01-rr-1d.sh, `707ec1ea…` for block-1d.sh, and `2958bd0a…` for s01-1b.py.
- **Stop if** anything differs.

The run, either way (one paste):
```
cd ~/dev/crashlab; bash docs/evidence/S-01/part1d/block-1d.sh 2>&1 | tee ~/s01-scratch/console-block-1d.txt
```
or, once the lead has listed block-1d.sh's SHA-256 in `_lead/APPROVED.txt` and `~/.crashlab-loop.conf` names the
mirror:
```
cd ~/dev/crashlab; tools/loop/run-block.sh docs/evidence/S-01/part1d/block-1d.sh
```
The block ends with one line per step: Sn2q, Qn2q and G-Sn2q (each summary's first line), then health, compare,
decode and the `reverse_step=` line. A6 asks for the reverse_step line plus the compare line.

## After the run (builder)
- Read the new folders. Copy the small records to `docs/evidence/S-01/part1d/` as in part 1c.
- The R212 driver on Sn2q and Qn2q, labelled "checker-v7 rules, run gate not run".
- Report against R213's G pass rule. The result is added to S-01's evidence (R217).
