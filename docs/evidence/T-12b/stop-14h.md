# T-12b stop 14h: block L's run path (R407 item 1) cannot run under run-block.sh

NEXT 129 item 1 (copy `docs/evidence/T-12b/next-129.txt`, sha256 212a74f0); R402 item 1; R407 items 1-4. Branch
plant-2d, master 2ac2596, HEAD a6c7b56 (the owner's R407 commit). Nothing under `target/`, `checker/`, `checker8/`,
`tools/loop/` or `host/` changed. This is engineering output, not published (R187).

This is a stop under R405 item 1, for two of its cases: "a ruling that cannot be followed as written" and "anything
under ... `tools/loop/`". I have not changed anything under tools/loop/, and no block is ready for `_lead/APPROVED.txt`.

## 1. The finding

R407 item 1 says each block boots its image through the lab's own `host/qemu-run.sh`, unchanged, in the scratch clone.
`tools/loop/run-block.sh` refuses a block that does this, by either of the two routes it allows:

- **With `host/qemu-run.sh` declared as a `uses` file.** blockcheck then reads its text and refuses three of its lines
  before anything runs:
  - **Line 155:** it runs `"$qemu_bin"`, and the file sources `/etc/os-release`, which could set that variable (R8).
  - **Line 183:** it runs `../../host/vmdk_extents.py` after `cd build/image`. That path is not a declared uses file;
    blockcheck does not follow the `cd`.
  - **Line 320:** it sources `/etc/os-release`, which is not a declared uses file. A uses file must be a repo path or a
    `~/` path, so `/etc/os-release` cannot be declared.
- **Without it declared.** The static check passes, because the run script starts qemu-run.sh after `env` and leaves it
  to run time. At run time, `tools/loop/execguard.py`'s rule B01 kills the boot the moment bash starts the undeclared
  script.

Every committed block so far (S-02, T-07, T-07b, T-11, T-11b) booted with its own copy of qemu-run.sh's QEMU command
line. None ran qemu-run.sh itself.

## 2. The facts, with the commands that produced them

`bash --norc docs/evidence/T-12b/step14h/guard_demo.sh > docs/evidence/T-12b/step14h/guard-demo.txt 2>&1` (script
sha256 fa16316f); the script's sha256 and every input's sha256 are in the record's first lines. Its last line is
`GUARD_DEMO=REFUSED_BOTH_WAYS (declared: 3 static refusals in host/qemu-run.sh; undeclared: refused at exec, rc 125)`.

- **Part 1:** `run-block.sh --check-only docs/evidence/T-12b/block-t12b-l1.sh` gives rc=1, with four `REFUSED` lines:
  - not in `_lead/APPROVED.txt`;
  - the three qemu-run.sh lines above.
- **Part 2:** the same block with only its `# uses: host/qemu-run.sh` line removed (the diff is in the record) gives
  rc=1 with one `REFUSED` line, not in APPROVED. The static check leaves qemu-run.sh's start to run time.
- **Part 3:** `execguard.py --block` on a two-line stand-in block. It starts `env -i ... /bin/bash --norc -p <script>`
  on an undeclared one-line script, the same way `t12b-l-run.sh` starts qemu-run.sh. The result is
  `execguard: REFUSED at run time: ... script build/t12b/l/guard-demo/inner.sh (sha256 900aece6...)`, rc 125, and the
  script did not run (`inner-ran` printed 0 times).

The try (section 3) shows the same three refusals for both blocks: `block_l1_check_only_refusals` and
`block_l2_check_only_refusals` each got 4 refusals where 1 was wanted.

**UNVERIFIED:** whether execguard would let the declared form run if blockcheck allowed it. execguard does not follow
`.`/`source`, and every script the chain starts with a script operand is declared, but I did not run it.

## 3. What is done (committed with this stop)

All of these follow R402 item 1 and R407 items 1-3 as written:

| File | sha256 | What it does |
|---|---|---|
| `build-t12b-l.sh` | 57cbd7d3 | `bash build-t12b-l.sh l1\|l2 <commit>`: clones HEAD to `~/t12b-scratch/block-<m>/clone` and runs the lab's own `make` there. L1: `make target`, `make image PROFILE=lab`. L2: `make target`, `make matrix-ctl CTRL=target/controllers/reference.c NAME=reference`, `make image PROFILE=matrix`. It checks the stamp, manifest, image files and traced rows against the lock (L2: the controller's blob against the T-04d reference run's). Last line `build_t12b_<m>=OK`. |
| `t12b-l-run.sh` | d3112590 | Checks the build record and the clone. Each of `host/qemu-run.sh`, `serial_dump.py`, `vmdk_extents.py`, `build_tools.py`, the lock, `locks/card` and `locks/accel` must be HEAD's blob in the clone. Then runs `host/qemu-run.sh --mode headless --accel tcg --runs-dir docs/evidence/T-12b/runs --suite lab\|matrix-reference --timeout 1200` with the Makefile's `CRASHLAB_MAKE_CMD`, finds the one new run folder, and runs the decode. |
| `t12b-l-decode.sh` | 3f39a5a0 | The Makefile's ktrace-decode recipe (Makefile:787-833, RUN= form) as a uses file: overall=OK, COMPLETE, `build_tools.py sdp-tool traceprinter`, each kev against its dump size and hash, `traceprinter` twice under `timeout 300`, `cmp`, decode.txt, `tilde-file`. |
| `block-t12b-l1.sh` | d9510646 | The `uses` lines are the six files above, by sha256. Timeout 3000. |
| `block-t12b-l2.sh` | d59e6e7d | The same form as L1, for L2. |
| `readout_l.py` | cf8b0596 | The readout for both boots. The plan's lines: `boot`, `LABROW <id> lab_test= committed= same=`, `TESTS`, `malformed=`, `a6=` (host/a6_forms8.py), `v8 <row> K1..K8` (checker8). Its first lines name the lab's own trace rows with R402 item 1. `--selftest` passes 5 of 5. |
| `l_try.py` | 8f784fd9 | The try's helper: the stand-in qemu-run.sh writes the committed run's file names with made-up content; plus the stand-in traceprinter, made-up decode records, and planted faults in copies. |
| `try-t12b-l.sh` | fd4dcdc1 (the record's first line says the same) | The try, under build/t12b/try-t12b-l. |

The try's record is `step14h/try-t12b-l.txt`: `TRY=FAIL (63 of 65 as wanted)`. The two that were not as wanted are this
stop's refusals. Its build records are `step14h/try-build-t12b-l1.txt` and `-l2.txt`.

**Part 1:** both builds ran whole in a trial clone with block C's SDP stand-ins. Each ends `build_t12b_<m>=OK`; L1's
manifest says `profile=lab ktrace_rows=C6 C7`, and L2's says `profile=matrix ktrace_rows=M5`, with the reference blob
5c510674.

**Part 2:** both runs ran whole, with a stand-in host/qemu-run.sh committed in the trial clone only.
- Each gives rc 0, `decode=OK` with the lock's rows, and `result status=COMPLETE`.
- Each run folder holds exactly the committed T-04d run's file names (R407 item 3).

**Part 3:** the readout on the two stand-in folders:
- `RUNGATE l1/l2 a6=FAIL`, because env.txt is made up;
- 20 `LABROW` lines and `DECODE=PASS` for both;
- `A6=FAIL (l1 run gate a6=FAIL; l2 run gate a6=FAIL)`, exit 1.

**Part 4:** the readout on the committed T-04d runs gives `A6=PASS malformed=0 inconclusive=0 differs=0`, with 20 `v8`
lines. Then one planted fault at a time in a copy of the committed lab run; each gives its own reason:
- no_test, malformed, inconclusive, differs, tests_line, result;
- a decode record without C7 gives `DECODE=FAIL l1`.

**Part 5:**
- each script stops at its first refusal;
- each block under `env -i` stops with "QNX_HOST is not set";
- the uses lines and hashes match;
- the owner's `~/t12b-scratch` listing is the same before and after.

**Not done:** both owner boots, the copies (R407 item 4) and the readout of real runs. Whether the images build and boot
is UNVERIFIED until the owner's build and run.

## 4. Q-14h-1: the run path for block L

Each option below names what it keeps and what it gives up.

**(a) The owner runs the run script outside run-block.**
- The owner's command for each block (L1 first, then L2 alone, R372), in the Ubuntu terminal with the SDP loaded:
  `bash docs/evidence/T-12b/build-t12b-l.sh l1 HEAD && timeout 3000 bash docs/evidence/T-12b/t12b-l-run.sh l1`
- **Keeps:**
  - the unchanged host/qemu-run.sh and the recipe's decode, as R407 items 1 and 2 rule;
  - every check the run script makes (build record, clone at HEAD and clean, the blobs, QEMU's hash against
    `locks/host-tools.lock`, no other QEMU running);
  - real `lab-` and `matrix-reference-` run folders. These are the same commands `make lab` and `make matrix` run,
    which is how the T-04d committed runs were made.
- **Gives up:**
  - blockcheck's static check;
  - execguard's trace of every program started, and its verdict;
  - run-block.sh's log under `runs/run-block/`.

  CLAUDE.md's base rule allows this route: when QEMU can't run in the sandbox, the owner is given the exact command.
  R405 item 5's `run-block.sh` form would not apply to these two boots. The two block files would then be unused.
- **Changes:** none to code; the stop's files stand.

**(b) A change to tools/loop/ (blockcheck), as its own card.**
- The change: blockcheck accepts a root-owned system file that a script sources (`/etc/os-release` links to
  `/usr/lib/os-release`, root's, mode 644), as execguard already does at run time. It follows `cd <dir> && python3
  ../../<file>`. `$qemu_bin` then no longer counts as possibly set by a sourced file.
- **Keeps:** R407 as written, and the blocks as committed.
- **Costs:** a card, red/green on the loop tools, and the owner's approval, before block L.

**(c) A change to host/qemu-run.sh** (the lab's runner; 12 host test modules name it, the owner's baseline does not).
- The change: read `/etc/os-release` as data instead of sourcing it, and start vmdk_extents.py by a repository path.
- **Costs:**
  - The runner is no longer the one the T-04d runs used. R407 item 1 says "unchanged".
  - It needs red/green and the suite.
  - I have not checked whether blockcheck would then pass lines 414 and 417. They are deferred for the same os-release
    reason.

**(d) T-11's form, as every committed block did.**
- The run script runs qemu-run.sh's headless QEMU command line itself, then cuts and decodes the traces.
- **Gives up:** R407 item 1's real `lab-` and `matrix-` runs. For the run gate to take the folder, the script would
  have to write qemu-run.sh's other files (commands.txt, env.txt, image-check.txt, dumps.txt, ktrace.txt) itself,
  which makes it a second runner.

**Builder's recommendation: (a).** It is the only option that follows R407 items 1-3 as written now, with no change to
lab or loop code. What it gives up is the guard's trace. R219 brought the guard in for QEMU command lines that the
builder writes. Here the command line is the lab's own runner, HEAD's blob, checked in the clone. Under (a) the next
step gives the owner the two commands and drops the two block files, or keeps them as this stop's record, whichever the
lead rules.

## 5. Lists, words, tests

- **Lists:** `docs/evidence/T-12/lists_search.py` over the stop's 18 files, record `step14h/lists.txt`. Only
  `host/a5-check.sh:76` takes them. I read every "read the call" listing and the six walkers that name runs (block C's
  six: `host/baseline_gate.py:386`, `test_markers`, `test_t04b_r141`, `test_t04d_r165`, `test_t04d_r166_decoder`,
  `test_t12b_doubts`). Each keys on `runs/` folders, `lab-` and `matrix-` names, `serial.log` or `ktrace/`. No file of
  this stop sits under a `runs/` folder.
- **Words:** `docs/evidence/T-12b/words_search.py` over the same list: `SEARCH_TOTAL hits=0`.
- **A5 in the sandbox:** `host/a5-check.sh` under `env -i`, record `step14h/a5-sandbox.txt`. Item 4 (no absolute
  paths, login name or e-mail) PASS. The FAILs are the sandbox's, as in step 14g's record: the status is not empty
  before the commit, and QNX_HOST is not set for the SDP-file check.
- **Fast set:** `test_a5_check test_t04c_r147 test_t12b_*` with `unittest -f`.
- **Full suite:** `docs/evidence/T-12b/suite-stop14h.txt`.

The commit message carries the results of all four, from their records.

## 6. Compactions and R339

Record `step14h/compactions.txt`, made by `docs/evidence/T-16/compactions.py`: 3 this session, all automatic. The
third, at 16:19:22Z, came during step 14h, while I was writing the try.

After it I worked from the summary. I re-read NEXT 129's copy, R407, R402 item 1 and the resume note's NOW section late,
at about 11:30 ET (16:30Z), after the try and the guard demonstration had run. I checked the files against the re-read
and nothing changed.

## Notes for the lead

1. **One script per role.** One build script and one run script serve both blocks, with a mode argument `l1|l2`. The
   two block files differ only in their mode and header text. The decode is its own uses file (`t12b-l-decode.sh`):
   - It is the recipe's lines, with make's `$$` written as `$` and `$(BUILD_PY)`/`$(BUILD_TOOL)` written out.
   - It runs from this repository by path, in the clone, under `env -i` with the SDP's variables, `ID` and `run`.
   - The recipe's RUN= form takes lab ids only, so the matrix run gets the same commands on its folder.
   - The RUN_DIR= form's one added check (`git ls-files` of each kev) is left out, because the run is not committed yet.
2. **Timeouts.** QEMU's timeout is qemu-run.sh's 1200 s, as the Makefile gives it. The block's timeout is 3000 s:
   1200 s for QEMU, four decode passes of 300 s, and the image copies.
3. **The `differs` count (stricter than the plan).** The readout's A6 line adds `differs=<n>`, and a row whose verdict
   is not the committed run's fails A6. The plan's line is `A6=<PASS|FAIL> malformed=0 inconclusive=0`. The red is the
   try's `red_differs`.
4. **The decode does not decide A6.** `DECODE=` is its own line (the try's `red_decode_missing_row`: DECODE=FAIL with
   A6=PASS). The plan's A6 names no decode condition. The lead may rule that it counts.
5. **The run gate on the try's inputs.** It refuses the stand-in folders for their made-up env.txt. It also refuses the
   planted copies of the committed lab run whose TEST lines change, for its own acceptance reason ("needs TESTS
   total=15 pass=15"). Each red still shows its own reason in the readout's A6 line.
6. **The block generator.** The block files were written by a generator under build/ (not committed). The blocks are
   the record.
