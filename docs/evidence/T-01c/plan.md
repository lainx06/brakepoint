# T-01c plan (builder, Opus 5.5 / xhigh)

Status: plan for the lead's review. Base `9fcfc82` (HEAD at the start of this session). Nothing is changed but this
plan and its suite record (`suite-plan.txt`, written after the suite ran). `locks/card` still reads `T-04e` (Q6).
Paths under the home folder are written with `~`.

## 0. Facts found while planning
Each fact is a read-only command run in the builder's sandbox on 2026-11-23, unless it says otherwise.

| # | Fact | Command | Consequence |
|---|---|---|---|
| F1 | PATH puts three user-writable folders (`~/.local/bin`, `~/.nvm/versions/node/v22.23.5/bin`, `~/.cargo/bin`) before `/usr/bin`. Every build tool resolves to `/usr/bin` today. `~/.local/bin` holds a file named `env`, mode `-rw-r--r--`, so PATH lookup skips it (`type -a env`: `/usr/bin/env`, `/bin/env`). | `echo $PATH`; `command -v git python3 make env sha256sum ...`; `ls -l ~/.local/bin/env`; `type -a env` | R229's planting place exists: one `chmod +x` in a user folder puts a tool ahead of the system's. |
| F2 | git: `/usr/bin/git`, a regular file of 4,066,232 bytes, `git version 2.43.0`, SHA-256 `eb54b535467e0975c1284d4c4d08eea779aeb248a5d34b02e2ee171382e22201`. | `ls -l /usr/bin/git`; `git --version`; `sha256sum /usr/bin/git` | The values for the lock's `git` line (1.1). |
| F3 | `qnxsdp-env.sh` line 28 sets `PATH=$QNX_HOST/usr/bin:$QNX_BASE/host/common/bin:$PATH`, and line 27 sets `MAKEFLAGS=-I$QNX_BASE/target/qnx/usr/include` (both exported at line 36). `$QNX_HOST/usr/bin/make` exists (GNU Make 4.4.1); the system's is `/usr/bin/make` (GNU Make 4.3). | `grep -n PATH ~/qnx800/qnxsdp-env.sh`; a two-line scratch Makefile run by both makes | With the SDP loaded, `make` is the SDP's make (R28/R29). |
| F4 | A recipe can name the make running it: `readlink /proc/$PPID/exe` printed `/usr/bin/make` (version 4.3) and `~/qnx800/host/linux/x86_64/usr/bin/make` (version 4.4.1) in the sandbox. | scratch Makefile: `@echo "exe=$$(readlink /proc/$$PPID/exe) version=$(MAKE_VERSION)"` | The method for 1.4. |
| F5 | `qcc` and `mkifs` are in `$QNX_HOST/usr/bin`. `mkqnximage` is not: it is a bash script, `$QNX_BASE/host/common/bin/mkqnximage` (that is `$QNX_HOST/../../common/bin`). It puts its own `TOOL_DIR` (`~/qnx800/host/common/mkqnximage`) first on PATH (line 924), and its scripts call `mkifs` (6 places), `mkqnx6fsimg` (7), `diskimage` (14), `mkfatfsimg` (1) and `secpolcompile` (2) by name. | `ls -l`, `file`; `grep -n PATH` in mkqnximage; `grep -rhno` over `host/common/mkqnximage` | Our Makefile never calls `mkifs`: mkqnximage finds it on the caller's PATH. Item 3 for `mkifs` means giving mkqnximage a PATH that starts at `$QNX_HOST/usr/bin` (1.3). |
| F6 | qcc's configuration names the assembler and linker as `$(QNX_HOST)/usr/bin/x86_64-pc-nto-qnx8.0.0-as` and `-ld`, and `cc1` through `prefix=$(QNX_HOST)/usr/lib/gcc/...` (`etc/qcc/gcc/12.2.0/gcc_ntox86_64.conf` lines 37, 55, 68, 73). | `grep -n` on that file | qcc's own tools come from `$QNX_HOST` by its configuration. That qcc never uses PATH is UNVERIFIED (not shown by a run). |
| F7 | The SDP records every installed file: `~/qnx800/.packages/metadata/<package>/<version>/AssetDescriptor.json` lists each file with `digestSHA512` (base64). All nine tools checked match their descriptor, each listed in exactly one package: qcc (`com.qnx.qnx800.host.linux.x86_64.qcc 8.0.0.00121T202510081309L`), mkifs (`...mkifs 1.2.2.00014T202605190942L`), mkqnximage (`com.qnx.qnx800.host.mkqnximage 0.5.0.00132T202605281115L`), mkqnx6fsimg and mkfatfsimg (`...mkxfs 1.2.1.00014T202605190942L`), diskimage (`...fsutils 0.1.0.00132T202605281115L`), secpolcompile (`...secpol 0.5.0.00132T202605281115L`), the SDP's make (`...build.thirdparty 0.0.1.00282T202404151301L`), gcc (`...gcc 12.2.0.00500T202604231841L`). | a stdlib Python reading the descriptors and hashing the files (no SDP tool was run) | A version for each SDP tool, read without running it and without a licence check (1.3). |
| F8 | The 24 programs of the owner's last build (`build/target/x86_64/`, stamp `git_commit=644b86e`) and the SDP's `traceprinter` are all ELFCLASS64, little-endian, OS/ABI 0, type ET_DYN (PIE), machine 62 (x86-64), with program interpreter `/usr/lib/ldqnx-64.so.2`. The host's `/usr/bin/true` differs only in its interpreter (`/lib64/ld-linux-x86-64.so.2`); the host's `qcc` also in type (ET_EXEC). The SDP's `ntox86_64-readelf -h -l` agrees for `simd`. | a stdlib Python ELF header reader (scratchpad, not committed); `file`; `ntox86_64-readelf` | The executable check of 1.3 and what tells a QNX x86_64 program from a host one. |
| F9 | `target/` at HEAD equals `target/` at `644b86e` (`git diff --quiet 644b86e HEAD -- target/` exit 0). T-04d's committed `runs/sim-20261119T174932Z/deploy-manifest.txt` (built at 644b86e) lists the SHA-256 of all 24 `stage/bin` programs. | `git diff --quiet`; `grep -c '  stage/bin/'` | A2 can compare the new build's programs with those hashes (4). |
| F10 | Three readers of `locks/host-tools.lock`, all taking only lines that start `qemu-system-x86_64 ` and needing exactly one: `host/evidence.py` `read_locks()` (297-302, frozen), `host/qemu-run.sh` (135-148), `tools/loop/execguard.py` `pinned_qemu_sha256()` (302-311). | reading the three | A `git` line is not read by any of them (1.5). |
| F11 | What the frozen readers take from a build stamp (copied into the manifest by `make image`): `evidence.kv()` (first occurrence wins; `#` lines skipped); `mutant=` lines (exactly 1); `git_modified_tracked_files`, `git_untracked_target_files`, `src_blob_mismatches`, `stage_blob_mismatches`, `src_blob_files`; `<64 hex>  stage/bin/<name>` and `<64 hex>  output/<file>` lines; in a6, `git_commit=`, `matrix_ctl_*` (exactly one line each), `lab_freeze*`, every `checker_vN` key, and `matrix_ctl_cmd=` judged by its tail only (S1, a6 1488-1492). | reading `host/evidence.py` 230-261, 420-436 and `host/a6_check.py` 1335-1525 | New stamp keys must not start with any of these, nor take either hash-line form (1.5). |
| F12 | `host/a6_check.py` (frozen) imports `src_stamp` for `git_env_names()` and `git_run_env()` only, and `freeze_check` for `CARD_RE`, `FREEZE_RE`, `NO_TAG_KEY`, `LAB_PATHS`, `CHECKER_PATHS` and the pure `newest_checker_tag()`. It never calls `src_stamp.git()`; its git calls are its own (`"git"` from PATH, 371, 377, 1391). | `grep -n` in a6 | A pinned `src_stamp.git()` does not change a6, as long as the lock is read only when `git()` runs, never at import. |
| F13 | `src_stamp.git()` is also used by `host/verify_report.py` (123-134: the report-generator clone), which `verify.sh` runs as its step 4 (verify.sh 143) on judges' machines. | `grep -n src_stamp host/*.py`; `grep -n '\.py' verify.sh` | A git pinned by this machine's hash would refuse on every other machine and break `verify.sh` for judges (1.1, Q1). |
| F14 | 8 test files build in the scratch repository (`tests/host/scratch_repo.py`), whose fake `qcc` and `mkqnximage` sit in a folder first on PATH: test_a5_check, test_git_guard, test_matrix_target, test_ktrace_decode, test_l2_patch, test_mutants, test_sim_image, test_t04c_r147. Two tests in `test_git_guard.py` (`test_assume_unchanged_edit_is_counted` 281-288, `test_ignored_extra_source_is_counted` 290-) expect `make target` to exit 0 with `src_blob_mismatches=1`. | `grep -l`, `grep -c` | Item 2 changes those two expectations (2.3); the helper changes for item 3 (2.2). |
| F15 | Today `src_stamp.py tree` over `target/`: `src_blob_files=67`, `src_blob_mismatches=0`; no ignored or untracked file under `target/`. | `git status --ignored --porcelain -- target/`; `src_stamp.py tree` (GIT_* removed) | Item 2's refusal does not stop an honest build of today's tree. |
| F16 | The sandbox: TMPDIR, the repository and `/` are one ext4 file system (913 G free); 18.9 G memory available, 8 G swap; open files limit 1,048,576; user processes 79,974; 10 CPUs. `.git` is 125 M (2 packs, 747 loose objects). | `df`, `free -m`, `ulimit -n -u`, `nproc`, `git count-objects -vH` | At rest, nothing near a limit (5). |
| F17 | `locks/card` reads `T-04e`. The card's header asks for `T-01c` "in this card's commit"; the lead's commit `8b44c09` did not change it (last change `0d09ab8`, T-04e step 2, R263 Q6). | `git log -- locks/card` | Q6. |
| F18 | `host/` and the Makefile are LAB_PATHS, not CHECKER_PATHS: like T-04e (plan F7), T-01c's changes land in the next lab freeze record (LAB_FREEZE-4, R176, R229). `freeze_check.py . T-01c` reads no freeze record of T-01c, so A4's check is `checker_v7_changed_files=0`. | `host/freeze_check.py` 46-49; T-04e plan F7 | No freeze record is written by this card. |

## 1. Design

### 1.1 git (scope 1)
- **The rule.** `locks/host-tools.lock` gets one line `git path=/usr/bin/git sha256=<64 hex> version=git version
  2.43.0` (F2), and its header comment describes it. The lock is the pin: a new git needs the lead's OK, as the
  QEMU line does.
- **`host/src_stamp.py`.** A new `pinned_git()` reads the lock beside the script (`<script folder>/../locks/
  host-tools.lock`, never the ROOT argument, so a clone or a scratch folder is checked against this repository's
  lock). It refuses, naming the lock and the reason, unless there is exactly one well-formed `git` line, its path is
  absolute and a regular file (not a link), the file's SHA-256 is the line's (checked before it is ever run), and the
  first line of `<path> --version` is the line's version. The result is kept for the process. `git()` runs that path
  instead of `"git"`. The lock is read only when `git()` runs (F12).
- **New subcommands:** `git-pin ROOT` prints `git_path=`, `git_sha256=`, `git_version=`; `git-path ROOT` prints the
  path only. Both run `check_env` first.
- **The Makefile.** `override GIT` becomes `"$$git" --no-replace-objects -C "$(CURDIR)"`; each recipe that uses it
  starts with `git=$$($(STAMP_PY) git-path "$(CURDIR)")` (`target`, `image`, `matrix-ctl`), and `ktrace-decode`'s two
  bare `git ls-files` calls use it too. `override` makes `make target GIT=...` refused by make itself (a
  command-line value cannot replace it). The stamp gets the three `git-pin` lines.
- **`freeze_check.py`** and `matrix_input.py` run git only through `src_stamp.git()`, so they get the pinned git
  with no change to them.
- **The judge path (F13, Q1).** `host/verify_report.py` keeps today's behaviour, git from PATH with
  `--no-replace-objects` and `git_run_env()`, through an explicit second function `src_stamp.path_git()` (today's
  `git()` body, unchanged). A test lists every caller of `path_git` in `host/`, `checker/`, `tools/` and the Makefile
  and fails on any but `verify_report.py`.
- **E2 (stricter, Q2):** the Makefile's own git calls run as `src_stamp.git()`'s do: every GIT_* variable removed
  (`$(STAMP_ENV)`) and `GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null`, so no global config (for example a
  `core.fsmonitor`) can make `git status` in the stamp report nothing.

### 1.2 Replace refs and mismatches (scope 2)
- `GIT` gets `--no-replace-objects` (1.1).
- A normal build refuses right after `src-before.txt` is written, before anything is compiled, when
  `src_blob_mismatches` is not 0: `refusing: <n> file(s) under target/ differ from HEAD's blobs: <path> <DIFF|EXTRA|
  MISSING|SYMLINK> ...` (up to 20 named, then the count). A mutant build keeps its existing pre-patch refusal.
- So A3's staged change, an assume-unchanged edit, an ignored extra source and Codex's D02 replace ref all stop the
  build and name the file.

### 1.3 QNX tools (scope 3)
- **Paths.** `override QCC := $(QNX_HOST)/usr/bin/qcc` and `override MKQNXIMAGE :=
  $(QNX_HOST)/../../common/bin/mkqnximage` (F5). `require-qnx` checks `QNX_HOST` and `QNX_TARGET` are set and
  absolute and `QNX_HOST` ends in `/host/linux/x86_64`, never `command -v`. `make target QCC=...` cannot replace them.
- **mkifs and mkqnximage's other tools.** mkqnximage runs as `PATH="$(QNX_HOST)/usr/bin:/usr/bin:/bin"
  "$(MKQNXIMAGE)" ...`. mkqnximage then puts its own folder first (F5), so `mkifs`, `mkqnx6fsimg`, `diskimage`,
  `mkfatfsimg` and `secpolcompile` come from the SDP or the system folders, never from a folder the caller put first.
- **The check and the version (stricter than asked, Q2).** A new stdlib script, `host/build_tools.py sdp-tool NAME
  ...`, takes each tool from `$QNX_HOST` (`$QNX_BASE` is `$QNX_HOST` without `/host/linux/x86_64`), requires a regular
  executable file, and requires its SHA-512 to be the `digestSHA512` that exactly one of the SDP's package
  descriptors lists for that path (F7). It prints `<name>_path=<QNX_HOST>/usr/bin/<name>` (the placeholder, so no
  home path reaches the manifest: T-02 plan F7), `<name>_sha256=` and `<name>_package=<package> <version>`. A
  refusal names the tool and the reason. `qnx_host=<QNX_HOST with the home folder as ~>` is printed once. The stamp
  gets qcc's lines (`make target`); the manifest gets mkqnximage's and those of the five tools of F5 (`make image`).
- **The executable check.** `host/build_tools.py elf-check FILE ...` (our own stdlib code; reads bytes only) passes a
  file when: ELF magic; ELFCLASS64; little-endian; ELF version 1; machine 62 (x86-64); type ET_EXEC or ET_DYN; the
  program-header table inside the file; exactly one PT_INTERP, whose string is `/usr/lib/ldqnx-64.so.2`; at least
  one PT_LOAD with the execute flag (F8). It prints `elf_check <program> ok` or `elf_check <program> <reason>` (no
  `=` in these lines, so `evidence.kv()` skips them), then `elf_check_programs=<n>` and `elf_check_failures=<m>`.
  `make target` runs it on every program it built, refuses when `elf_check_failures` is not 0, naming the programs,
  and copies the lines into the stamp. `matrix-ctl` checks its one program and appends `matrix_ctl_elf_check=ok`.
- **What the check does not show:** that a program runs on QNX, or that qcc made it. It reads headers. The SDP's
  `ntox86_64-readelf -h -l` is a cross-check in A2's evidence, not part of the gate. The method stays UNVERIFIED on
  this card's code until A2's build.
- **Records of commands.** `matrix_ctl_cmd=` and `mkqnximage_cmd=` name the tool as `<QNX_HOST>/usr/bin/qcc` and
  `<QNX_HOST>/../../common/bin/mkqnximage` (the reason for changed expectations, 2.3). a6's S1 judges only the tail of
  `matrix_ctl_cmd` (F11).

### 1.4 The SDP's make on PATH (scope 4): recorded and checked; a planted make deferred
- **Covered:** `make target` records the make running it: `build_tools.py make-id "$$PPID" "$(MAKE_VERSION)"` reads
  `/proc/<pid>/exe` (F4) and prints `make_path=`, `make_sha256=`, `make_version=`, `make_source=system` or `make_source=
  sdp <package> <version>`. It refuses any make but `/usr/bin/make` or `$QNX_HOST/usr/bin/make` matching its SDP
  descriptor (F3, F7), and refuses if `/proc/<pid>/exe` can't be read.
- **Deferred, with the reason:** a planted make is the program that reads the Makefile, so it can drop or rewrite any
  check the Makefile holds. No Makefile line can refuse it. The check above catches an honest mistake (the wrong make
  first on PATH), not a planted one. A defence needs something outside the Makefile (the owner's shell, or a wrapper
  that execs a fixed make); this card does not build it.

### 1.5 The frozen readers (scope 5)
- **The lock:** the new `git` line starts with `git `, so `evidence.read_locks()`, `qemu-run.sh` and `execguard.py`
  see the same one `qemu-system-x86_64` line as before (F10). Shown by host tests on copies (2.1 T17).
- **The stamp:** every new key is new (`git_path`, `git_sha256`, `git_version`, `make_*`, `qnx_host`, `qcc_*`,
  `elf_check_*`, `matrix_ctl_elf_check`, and the manifest's `mkqnximage_*`, `mkifs_*`, `mkqnx6fsimg_*`, `diskimage_*`,
  `mkfatfsimg_*`, `secpolcompile_*`). None starts with a key of F11 or takes either hash-line form. The only changed
  value a frozen reader reads is `matrix_ctl_cmd`'s head, and S1 reads its tail.
- **Shown by host tests on copies (T17):** a copy of a committed matrix run and of a committed lab run, each first
  copied unchanged (the control: same result as the committed folder, so the copying is not the finding), then with
  the new stamp lines inserted where `make image` puts them and the copy's `deploy-manifest.sha256` and `env.txt`
  `manifest_sha256` updated. `evidence.run_problems()` with a copy of the new `locks/`, and a6's checks of that run,
  must give the same result as on the committed folder. The new lines come from a scratch build by the new Makefile,
  not typed by hand.
- **Only a lab run can show** that `qemu-run.sh`, `evidence.py` and a6 accept a manifest the new Makefile wrote end
  to end (UNVERIFIED). The run that would show it: one `make lab` (or `make matrix`) at the green commit, judged by
  `make a6-check` and `evidence.py check-run`. The lead writes that block if one is wanted (Q8).

### 1.6 E1 (stricter, Q2): a fixed PATH for the build recipes
`target image matrix-ctl require-qnx git-guard: export PATH := /usr/bin:/bin` (target-specific, `override`). Then
`python3`, `env`, `sha256sum`, `awk`, `grep`, `cmp`, `patch` and the rest of those recipes come from the system
folders, never from a folder put first on PATH; F1's folders are no longer looked in. The run targets (`sim`, `lab`,
`matrix`, ...) keep the caller's PATH for `qemu-run.sh` and for finding `$(MAKE)`, so no lab run's environment
changes. Without E1, a planted `python3` or `env` could still forge the stamp (6).

## 2. Tests (scope 6): red on the base commit, then green
New file `tests/host/test_t01c_build_chain.py`; the tag first in every failure message (T-04c lesson).

### 2.1 The tests
| Test | What | Red on the base because |
|---|---|---|
| T1 D01 | A fake `git` first on PATH forwards to `/usr/bin/git`, forges `ls-tree` (the changed file's blob) and `status` (empty), and appends to a log. With `target/sim/simd.c` changed: exit not 0, the output names `target/sim/simd.c`, the log is empty. | exit 0, `src_blob_mismatches=0`, the log has lines |
| T2 | The lock: no `git` line, two, a malformed one, a relative path, a link, a wrong SHA-256, a wrong version: each refused by `src_stamp.py git-pin`, the message naming the reason. | no `git-pin`; base ignores the lock |
| T3 | Honest build: the stamp's `git_path`, `git_sha256`, `git_version` are the scratch lock's. | no such lines |
| T4 D02 | Codex's replace ref (changed simd.c committed, reset, `git replace HEAD <changed>`, changed file on disk and staged): exit not 0, naming `target/sim/simd.c`. | exit 0 |
| T5 D02, mutant path | The same replace ref with `MUTANT=m1`: the refusal is `target/ has uncommitted changes` (GIT with `--no-replace-objects` sees the change). | the later refusal `the copy of target/ differs from HEAD before the patch` |
| T6 A3 form | One tracked target source changed and staged; then an untracked extra source: each exit not 0, naming the file and DIFF or EXTRA. | exit 0 |
| T7 D03 | The SDP's own `qcc` (listed in the scratch descriptor) writes text: exit not 0, naming each program as not a QNX x86_64 executable. | exit 0, `built 2 program(s)` |
| T8 | qcc writes a copy of `/usr/bin/true` (a Linux x86-64 ELF): refused, naming the interpreter. | exit 0 |
| T9 | A planted `qcc` first on PATH (writes text, logs); the SDP's qcc honest: exit 0, the log empty, `qcc_path=<QNX_HOST>/usr/bin/qcc`, `qcc_package=` the descriptor's. | the planted qcc ran |
| T10 | `make target QCC=<planted>` and `GIT=<planted>`: the planted tools never run. | they run |
| T11 | `$QNX_HOST/usr/bin/qcc` whose SHA-512 no descriptor lists: refused, naming qcc. | exit 0 |
| T12 | A planted `mkqnximage` first on PATH: `make image` runs the SDP's (the planted log empty); the manifest names `mkqnximage_path` and `_package`. | the planted one ran |
| T13 | A planted `mkifs` first on PATH; the SDP's fake mkqnximage calls `mkifs` by name, as the real one does: the planted log empty; the manifest names `mkifs_path`. | the planted mkifs ran |
| T14 | Honest build passes: `make target` and `make image` exit 0; the stamp has the git, make, qcc and `elf_check` lines (`elf_check_failures=0`), `src_blob_mismatches=0`; the manifest has the mkqnximage and mkifs lines. | the lines are missing |
| T15 | A copy of `/usr/bin/make` in a scratch folder runs the Makefile: refused, naming its path; `/usr/bin/make`: `make_path=/usr/bin/make`, `make_source=system`. | no check, no lines |
| T16 E1 | Planted `python3`, `env` and `grep` first on PATH, each logging then running the system's: `make target` runs none of them. | they run |
| T17 | Item 5 on copies (1.5): the three lock readers on a copy of the new lock; `evidence.run_problems()` and a6 on the copied runs with the new lines; controls first. | the lock copy has no `git` line, and base writes no new lines |
| T18 | `freeze_check.py` and `matrix_input.py` on a scratch repository with a logging fake `git` first on PATH: the log stays empty. | they run PATH's git |
| T19 | `path_git` has one caller, `host/verify_report.py` (1.1). | no `path_git` |
| T20 | The committed lock's `git` line matches this machine's `/usr/bin/git` (hash and version). It fails after a git upgrade until the lead approves a new line, which is the intent. | no `git` line |

### 2.2 The scratch helper (`tests/host/scratch_repo.py`)
- Fakes move into an SDP layout under the scratch root: `sdp/host/linux/x86_64/usr/bin/` (qcc, mkifs) and
  `sdp/host/common/bin/mkqnximage`, with `sdp/.packages/metadata/<fake package>/<version>/AssetDescriptor.json`
  listing their SHA-512s, rewritten whenever a fake changes. PATH is `<plants>:<sdp usr/bin>:<sdp common/bin>:<the
  caller's PATH>`, the order `qnxsdp-env.sh` makes plus one planted folder in front.
- `tool()` writes the SDP's copy (what an honest build uses); a new `plant()` writes the folder in front.
- The fake qcc writes a QNX-form ELF header (built by the helper: the F8 fields, PT_INTERP and one PT_LOAD with the
  execute flag) followed by the source, so tests that look for source text in an output still find it. The fake
  mkqnximage calls `mkifs` by name to write `output/ifs.bin`.
- The scratch lock is the committed lock's `qemu-system-x86_64` line plus a `git` line computed from `/usr/bin/git`
  when the test runs (T20 checks the committed line separately). `host/build_tools.py` is copied in only when it
  exists, so the helper works on the base commit.
- This keeps the base Makefile working in every existing scratch test (it still finds both fakes on PATH, through the
  SDP folders), so on the red commit only the new tests and the changed expectations of 2.3 fail.

### 2.3 Expectations that change, with the reason
- `test_git_guard.py` `test_assume_unchanged_edit_is_counted` and `test_ignored_extra_source_is_counted`: exit 0
  becomes exit not 0 with the file named (scope 2). The stamp is not written, so its assertions move to the refusal
  message and `build/target/src-before.txt`.
- Any test asserting an exact `matrix_ctl_cmd=` or `mkqnximage_cmd=` value: the tool's name becomes its
  `<QNX_HOST>` path (1.3).
- `test_l2_patch.py`'s logging fake qcc also writes the ELF header (a fixture tool, not an expected output).
- Any other change found when the suite runs on the red commit is listed in the red record with its reason before it
  is made. These changes go in the red commit, so each is shown red on the base and green after.

## 3. Sequencing and commits
1. This plan; the suite (`make host-test`, then `make hero-test`); `suite-plan.txt`; commit both by path. Wait.
2. After the OK: `locks/card` = `T-01c` (Q6); the tests and the helper (2); on a clean clone of that commit, the new
   tests and the 8 helper-using files (`red.txt`: each new test failing for its row's reason, every other test
   passing); the full suite; commit. Then items 1-5 and E1/E2 if accepted; the same tests on a clean clone of that
   commit (`green.txt`); A3, A4 and A6 in the sandbox (A3 runs `make target` in a scratch clone of the repository with
   `QNX_HOST` set to the SDP: the refusal comes before qcc is ever run); R265's sandbox loop (5); the full suite;
   commit. Commit at each of these steps, suite first, commit as a separate step.
3. **Stop for the owner (A2, 4)**, then the report (A7) with the owner's baseline steps.

## 4. A2: the owner's build (Ubuntu terminal app, SDP loaded)
At the stop, the builder commits a script `docs/evidence/T-01c/a2.sh` and gives the exact lines, in this form:
```
cd <the repository>
source ~/qnx800/qnxsdp-env.sh
bash docs/evidence/T-01c/a2.sh
```
`a2.sh` refuses to start if any GIT_* variable is set or the tree is not clean, then runs `make target` (exit status
taken on the next line), copies the stamp, lists each program's `ntox86_64-readelf -h -l` lines, and compares each
program's SHA-256 with T-04d's committed sim manifest (F9). Equal hashes would show an honest build compiles the same
programs; if they differ, it compares the stripped code sections, as CLAUDE.md's T-01 M4 lesson asks, and the report
says which. It ends with `make image PROFILE=sim` (no QEMU) for mkqnximage's and mkifs's lines on the real SDP
(A2b, Q8). All output under `build/t01c/a2/`; the builder copies it into `docs/evidence/T-01c/a2/` after the owner's
run.

## 5. R265: the P01c-W1 diagnosis
**What is known (read-only).**
- Both failures were the same test, `RealTree.test_a_file_in_a_run_subfolder_is_hashed_and_guarded`, the first RealTree
  test in name order, so the first gate calls after `setUpClass` cloned the repository and committed a baseline.
- In T-04e's case the test's first gate call passed (`assertEqual(rc, 0, out)` held) and its second, seconds later,
  failed in the clone. No commit was made in between (`suite-red-host.txt` 1501-1506; test body 1036-1052).
- Both named objects are large blobs: `8ceea1fc...` (9,399,175 bytes, `docs/evidence/T-04d/scope2/timeline/
  matrix-logblock-20261119T175705Z/M5.filtered.txt`) and `7c24fc51...` (9,079,565 bytes, `docs/evidence/T-05/
  timeline/lab-20261114T043339Z/C6.filtered.txt`), ranks 5 and 9 of 8,250 objects by size at 9fcfc82 (10 are 8 MB or
  more). Whether size matters is UNVERIFIED.
- At rest the sandbox is far from its limits (F16).

**Hypotheses, each with the record that would tell.** All UNVERIFIED.
- H1, a passing resource limit in the sandbox (memory, descriptors, processes, disk): the limits at the failure
  compared with those recorded before each iteration.
- H2, a second writer in the scratch tree's objects while the gate clones it (a detached auto gc or maintenance
  after the test's commits): `gc.pid` or `gc.log` in the kept tree, its pack count, git processes at the failure.
- H3, a damaged object store in the scratch tree: `git fsck --full` of the kept tree, and the exact clone re-run on it.
  T-04e's passing first call argues against H3.
- H4, something in the sandbox's process confinement during the pack transfer: the owner's loop outside the sandbox,
  and whether the re-run clone on the kept tree passes.

**The loops** (scripts under `docs/evidence/T-01c/w1/`, written after the OK):
- `one.py --base DIR` runs that one test once, in a fresh process (`python3 -I -B`), with `TMPDIR=DIR/tmp`, so the
  scratch tree and the gate's `baseline-gate-*` folder are made under DIR. To keep both on a failure without changing
  the test or the gate: the test's `shutil.rmtree` becomes a recorder in that process, and the gate's call runs through
  `w1/gate_keep.py`, which turns the gate's own `rmtree` into a recorder, then runs the gate unchanged with
  `runpy.run_path`. Those are the only differences, and the report states them as limits of the loop.
- After a pass, DIR is removed (`rm -rf -- "${dir:?}"` form). After a failure, DIR is kept and `failure.txt` records:
  the failure text; `ps` lines of git processes; for the scratch tree, `git fsck --full` (exit status and output),
  `count-objects -v`, `gc.pid` and `gc.log` (present or not), the pack listing, and the named object's size and path;
  the gate's snapshot folder listing; the exact gate clone (`git --no-replace-objects -C <tree> clone -q --bare
  --no-local <tree> <new folder>`, GIT_* removed, `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`) re-run 3
  times, each exit status and stderr; and the limits (`free -m`, `ulimit -n -u`, the visible process count, the
  harness's open descriptors, `df` of DIR).
- `loop.sh --runs N --label L --base DIR` runs `timeout 1200 python3 -I -B one.py` N times, one log line per
  iteration (number, start UTC, seconds, result, exit status), with the limits before each. It needs no
  sandbox-only variable: the base folder is given.
- **Sandbox:** 30 iterations with `--base "$TMPDIR/t01c-w1/sandbox"` (where the suite's `mkdtemp` folders are made),
  started with the tool's background option under `timeout`, at the green commit, with no file edited while it runs.
  **Owner:** the same 30 at the same commit at stop 3, with `--base /tmp/t01c-w1-owner`. One iteration's time is
  measured by the first (UNVERIFIED; in P-01c the whole `test_checker_baseline_gate` module, 63 tests, took 98.5 s, so
  about 30 minutes for each loop is a guess). One iteration makes the scratch tree and two gate snapshots, each about
  0.6 GB (F16's sizes: an estimate), so about 1.9 GB. A passed iteration's folder is removed before the next starts,
  and the loop stops after 3 kept failures, so kept folders stay under 6 GB (the 20 GB scratch cap).
- Logs and `failure.txt` files are copied into `docs/evidence/T-01c/w1/<label>/` after the loop; kept trees stay
  under their base folders (sizes and paths recorded, not committed).
- **Limits of the loop:** one test, not the whole suite (both failures came inside a full suite), and the cleanup
  recorders. If no failure appears, the report gives the counts (for example 0 of 30 and 0 of 30) and P01c-W1 stays
  open with the watch rule. Any change to the test or the gate is proposed with the evidence and ruled first.
- **In this step's suite** (NEXT step 3): if the clone fault appears, the test's and the gate's own cleanup has already
  removed the trees. What can be kept is the failure text and the limits read right after the suite, which the suite
  record holds (`free -m`, `df`, the visible process count, before and after).

## 6. What this plan does not cover
- A planted make (1.4), and a planted `python3`, `env` or coreutils if E1 is cut.
- Other git callers: `host/baseline_gate.py` (the owner's copy from the baseline commit), `host/a6_check.py`
  (frozen), `host/verify_compare.py`, `verify.sh` and `host/verify_report.py` (the judge path, PATH git by design),
  `host/a5-check.sh` (its own `command git`).
- PATH lookups outside the build recipes: the Makefile's parse-time `$(shell cat locks/card)`, `host-test`'s gcc and
  python3, `hero-test`'s nodejs, `check-prereqs` (print only).
- `QNX_HOST` itself: the stamp names it (`qnx_host=`); nothing checks that it is the owner's SDP. A fake SDP with its
  own descriptors passes 1.3. The descriptors' `package.sig` signatures are not checked.
- The files mkqnximage sources from its `TOOL_DIR`, and any SDP tool its scripts call that F5's grep did not list.
- Whether a tool with the pinned hash behaves as its version says; the SDP, the C library and QEMU (the card's own
  list).

## 7. Questions for the lead
- **Q1** `host/verify_report.py` (the judge path) keeps PATH git through `src_stamp.path_git()`, with T19 holding it
  to that one caller (F13). OK? T-04g changes verify files next; this is a rename of 4 calls there.
- **Q2** The stricter extras, each with tests: E1 (fixed PATH for the build recipes, 1.6), E2 (the Makefile's git
  without GIT_* or global config, 1.1), the SDP descriptor check (1.3). Recommendation: all three.
- **Q3** Scope 4: record and allow-list the make (1.4), and defer a planted make for the reason given. Or record
  only?
- **Q4** R265's loops at the green commit, both at stop 3 (one stop). The other order runs the sandbox loop right
  after the OK on this commit, and the owner's loop at the same commit before step 2 (an extra stop).
- **Q5** A2's comparison with T-04d's committed program hashes (F9) as evidence beside A2. It is not an acceptance
  line.
- **Q6** `locks/card` = `T-01c` in the step-2 red commit, as T-04e did (R263 Q6)?
- **Q7** Item 2 refuses a normal build only on `src_blob_mismatches`, as the card says. `git_modified_tracked_files`
  (files outside `target/`) stays recorded, and evidence.py refuses such runs later (R21).
- **Q8** A2b, `make image PROFILE=sim` by the owner (no QEMU), for mkqnximage and mkifs on the real SDP. A lab run for
  1.5's end-to-end part needs a block from the lead, if one is wanted.

## 8. UNVERIFIED (not run or not checked)
- Everything in sections 1-5 that is not a fact of section 0: no code is written yet.
- That qcc uses no PATH lookup (F6 is from its configuration).
- The executable check on this card's code, until A2; the readelf cross-check and the hash comparison, until A2.
- Whether the new build's programs equal T-04d's (F9).
- That mkqnximage, run with the fixed PATH, builds the same image (A2b, if run).
- Every hypothesis of section 5, and one loop iteration's duration.
- That the SDP descriptors' SHA-512 values are the SDP vendor's (their signatures are not checked).
