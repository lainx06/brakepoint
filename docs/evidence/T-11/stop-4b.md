# T-11 stop 4b: the Requirement 6.A block cannot run `make matrix` inside a guarded block as planned (NEXT 99 item 3)

Builder stop note, at the owner's R369 commit `82a9dfb`. NEXT 99 item 1 holds:
- branch plant-2d;
- master `2ac2596`;
- HEAD `82a9dfb`, with R369 read.

No step-4 code is committed. While this stop waits, the rest of step 4 (as R366 and R369 rule it) is drafted under
`build/t11/`. Nothing below was run; each claim names the file and line it was read from, at `82a9dfb`.

## What differs
- **The plan** (`docs/evidence/T-11/plan.md:444-450`): "Block `block-t11-6a.sh` ...: five `make matrix` runs at the
  commit, the same make target that made the committed runs, `CTRL` and `NAME` as their manifests record", with
  "Block timeout 7800 s (5 x 1200 s plus the builds ...)". The builds were planned to run inside the block.
- **The block runner.** Every block runs under `tools/loop/execguard.py` (`tools/loop/run-block.sh:11-13`, `:72`). Its
  rule B01 (`tools/loop/execguard.py:16-18`) refuses a shell or Python program with a script operand unless that
  script's SHA-256 is the block's or a declared `# uses:` file's. The one exception is a script that, with its folder,
  is neither owned nor writable by the user. A shell started with `-c` (`:19-22`) has its command string read by
  blockcheck's reader, and anything that reader refuses or cannot read is refused.
- **What `make matrix` starts** (`Makefile:655-667`, with `.ONESHELL` at `:69` and `SHELL := /bin/bash` at `:60`):
  - `python3 -I host/matrix_input.py` and `python3 -I host/freeze_check.py`.
  - Three sub-makes (`target`, `matrix-ctl`, `image PROFILE=matrix`), whose recipes start more `host/*.py` scripts.
  - The SDP's `mkqnximage` (`Makefile:120`), a 1393-line bash script owned by the user under
    `~/qnx800/host/common/bin/`.
    Makefile:63 says it is a bash script; I checked its first line, `#!/bin/bash`, and its owner.
  - Finally `host/qemu-run.sh`.

  Under the guard, each script would need a `uses:` line. Each recipe also reaches the guard as one `bash -c` text,
  which blockcheck's reader must accept whole.
- **No committed block has run `make`.** Of the 16 committed files with a `# timeout:` line, none has a `make` line.
  T-07 and T-07b built in the owner's command before `run-block.sh`, outside the guard
  (`docs/evidence/T-07b/block-t07b.sh:5-7`, `bash docs/evidence/T-07b/build-t07b.sh HEAD &&
  tools/loop/run-block.sh ...`). Inside the block they only booted the built images, through a declared run script
  with the matrix's QEMU command line (`docs/evidence/T-07b/t07b-run.sh:2-9`).
- Whether the guard would pass `make matrix` with every script declared is UNVERIFIED. The sandbox has neither the
  SDP nor the guard's run-time path. A refusal would first show in the owner's run.

## Options for the lead
- **(a) Recommended: T-07's pattern, as the plan already uses for the 2D block.**
  - `build-t11.sh` (the owner's command, outside the guard) also builds the five matrix images. Each is built in its
    own clone at the commit by `make matrix`'s three build steps, `make target`, `make matrix-ctl CTRL=<c> NAME=<n>`
    and `make image PROFILE=matrix`, with `CTRL` and `NAME` as the committed runs' manifests record. Each manifest goes
    into the build record, as `build-t07b.sh` did for `reference`.
  - `block-t11-6a.sh` boots each image once through the declared run script `t11-run.sh`. The QEMU command line is
    the matrix's (`host/qemu-run.sh`'s headless form, from a committed run's `commands.txt`), with only the paths
    changed, and its word diff against that line is printed before each boot (R223). Timeout 1200 s, as `make
    matrix`'s.
  - The image's own autorun runs `lab_test`'s M1-M5, M5 kernel-traced as `locks/ktrace-matrix` says, which is what
    the matrix image does today. The traced row is decoded as `t07b-run.sh` decodes.
  - Run folders go under `~/t11-scratch/runs/`. The readout copies what it reads into `docs/evidence/T-11/runs/`.
  - What changes against the plan's words: the QEMU boot is the run script's, not `make matrix`'s last recipe line.
    The builds are `make matrix`'s own steps, and the image and its autorun are the matrix image's.
- **(b)** `block-t11-6a.sh` runs `make matrix` itself, with `mkqnximage` and every `host/` script it starts declared
  on `uses:` lines. The guard's reader has never read the Makefile's recipes, so a refusal would cost the owner's run
  (UNVERIFIED).
- **(c)** Another way the lead names.

## Step 4 meanwhile
Drafted under `build/t11/`, nothing committed until this ruling:
- `fixtures-t11/` (R369 item 1);
- the policy part with T-07b's test bounded and the new T-11 part test (R369 item 2);
- the doc changes (R369 item 3);
- `contract_probe`, `steer_probe` and `mono_ns`;
- `build-t11.sh`, `t11-run.sh`, `t11_autorun.sh` and the two block files.

Step 4 stays one commit (NEXT 99 item 2).
