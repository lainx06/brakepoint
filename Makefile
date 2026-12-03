# Crash-Test Lab (working name): Makefile (T-01, T-01b, T-02, T-03a).
#
# Ruling R1 (extended by R32 Q14): the targets below that need the QNX toolchain or QEMU run OUTSIDE the sandbox,
# one approved prompt each:   target  image  deploy PROFILE=...  boot-test  features  sim [MUTANT=mN]  trace  secpol
#                             lab [MUTANT=mN] (T-03a)   ktrace-decode RUN=lab-<UTC> (T-05)
#                             matrix CTRL=<committed file.c> NAME=<id> (T-04b: the controller matrix, R135)
#                             qemu   (and `make -C build/clone2 target` for the second-clone check)
# These run inside the sandbox:   help  check-prereqs  host-test  hero-test  a5-check  a6-check  clean
#                                 matrix-judge RUN=matrix-<NAME>-<UTC> (T-04b: checker/check.py on a matrix run)
# T-02 retired target-test and the tests profile (R32 Q7): sim_motor is no longer built (R31b); simd and sim_test
# replace it.
#
# No recipe runs a network command. QEMU always runs with -nic none (see host/qemu-run.sh).
# No recipe reads ~/.qnx (qcc reads its own license; nothing here touches that folder).
# Every build is a clean build: build/target/ and build/image/ are removed first.

# T-01f (scope 1, ruling R286 A1): the make flags make-caller refuses are refused here as well, while make reads this
# Makefile and before any other line of it runs, with make's own error, so make stops with exit 2 whatever -i, -k, -n,
# -q or -t would do with a refused recipe (plan facts P1-P6). MAKEFLAGS is read unexpanded and before this Makefile adds
# its own words to it (P7); neither make shows a command-line variable's text in it here (P5). The letters and reasons
# are host/build_tools.py's REFUSED_LETTERS (test FA1l); make-caller keeps its own check.
override CRASHLAB_MK_FLAGS := $(value MAKEFLAGS)
ifeq ($(origin MAKEFLAGS),command line)
  $(error refusing: MAKEFLAGS is set on make's command line; make stopped while reading the Makefile (T-01f scope 1))
endif
override CRASHLAB_MK_WHY_e := lets the environment replace the Makefile's assignments
override CRASHLAB_MK_WHY_i := passes over a refused step and goes on
override CRASHLAB_MK_WHY_n := runs the recipes that hold $$(MAKE) without the build
override CRASHLAB_MK_WHY_q := runs the recipes that hold $$(MAKE) without the build
override CRASHLAB_MK_WHY_t := runs the recipes that hold $$(MAKE) without the build
override CRASHLAB_MK_WHY_p := prints every variable's value, the environment's included
override CRASHLAB_MK_LETTERS := $(patsubst -%,%,$(firstword -$(CRASHLAB_MK_FLAGS)))
override CRASHLAB_MK_REFUSED := $(strip $(foreach c,e i n q t p,$(if $(findstring $(c),$(CRASHLAB_MK_LETTERS)),$(c))))
ifneq ($(CRASHLAB_MK_REFUSED),)
  $(error refusing: $(foreach c,$(CRASHLAB_MK_REFUSED),the make flag -$(c) is refused: it $(CRASHLAB_MK_WHY_$(c));) make stopped while reading the Makefile (T-01f scope 1))
endif
ifneq ($(findstring -*-eval-flags-*-,$(CRASHLAB_MK_FLAGS)),)
  $(error refusing: the make flag --eval is refused: its text is the caller's make code; make stopped while reading the Makefile (T-01f scope 1))
endif
# (end of T-01f's parse-time block)

# T-01d (scope 1, plan 1.2; R276): what the caller set, read before any assignment. A command-line value's origin is
# "command line" only until an override assigns the name, and a value holding $ is make text that runs when it is first
# expanded (plan facts M1, M7). So the command-line names are listed here, and an input (or QNX_HOST / QNX_TARGET)
# whose text holds $ is emptied here, unexpanded. host/build_tools.py make-caller, the first command of every build and
# run recipe, refuses both; every other assignment below is an override, except the inputs.
override export CRASHLAB_MK_CALLER := $(sort $(foreach v,$(.VARIABLES),$(if $(filter command line,$(origin $(v))),$(v))))
override export CRASHLAB_MK_INPUTS := PROFILE MUTANT SECPOL_MODE CTRL NAME RUN RUN_DIR
override export CRASHLAB_MK_MAKE_TEXT := $(foreach v,$(CRASHLAB_MK_INPUTS) QNX_HOST QNX_TARGET,$(if $(findstring $$,$(value $(v))),$(v)))
$(foreach v,$(CRASHLAB_MK_MAKE_TEXT),$(eval override $(v) :=))
override export CRASHLAB_MK_ORIGINS := MAKE=$(origin MAKE) MAKE_COMMAND=$(origin MAKE_COMMAND) MAKE_VERSION=$(origin MAKE_VERSION)
override export CRASHLAB_MK_LIST = $(MAKEFILE_LIST)
# T-01e (scope 1, plan 1.1, R282): every $(MAKE) runs the file the parent make runs, /proc/<pid>/exe of the make whose
# recipe shell runs the line ($$PPID), never a name looked up on the caller's PATH (plan fact G1). MAKE's origin is read
# above, first. The recipes keep the text $(MAKE), so make still treats those lines as sub-makes.
override MAKE := /proc/$$PPID/exe
# T-01e (plan 1.4 row 1): make's CURDIR, for make-caller's check (through the environment, never pasted)
override export CRASHLAB_MK_CURDIR := $(CURDIR)

override SHELL       := /bin/bash
# T-01d (scope 2, plan 1.4): -p, bash's privileged mode, reads neither BASH_ENV nor ENV, imports no function and ignores
# SHELLOPTS, BASHOPTS, CDPATH and GLOBIGNORE (plan fact M8), in every recipe and in the $(shell) call below. The
# unexport line keeps them out of every recipe's children too (a bash script such as the SDP's mkqnximage).
# T-01e (R283 Q3): --norc, because bash runs /etc/bash.bashrc and ~/.bashrc for a -c command when it thinks rshd or
# sshd started it (SHLVL unset or 0, and stdin a socket or SSH_CLIENT set; -p does not stop that). bash accepts a long
# option only before the single-letter ones (`-p --norc` is refused: T-01e norc-probe.txt).
override .SHELLFLAGS := --norc -p -euo pipefail -c
unexport BASH_ENV ENV SHELLOPTS BASHOPTS CDPATH GLOBIGNORE $(filter BASH_FUNC_%,$(.VARIABLES))
.ONESHELL:
.DELETE_ON_ERROR:
override .DEFAULT_GOAL := help
override MAKEFLAGS   += --no-builtin-rules --no-print-directory

override BUILD     := build
override BIN       := $(BUILD)/target/x86_64
# R20: written by `make target` beside (not inside) the binaries; `make image` copies it into the manifest.
override STAMP     := $(BUILD)/target/build-stamp.txt
override IMAGE_DIR := $(BUILD)/image
override STAGE     := $(IMAGE_DIR)/stage
override MANIFEST  := $(BUILD)/deploy-manifest.txt
# T-02 (card scope 9, R32 Q8/Q9): the lab's locks live in locks/, independent of any card. locks/card names the
# current card (the lead changes it in each card commit); new run evidence goes to that card's folder. Neither is
# settable from the command line; host/qemu-run.sh checks both again.
override LOCKS     := locks
# (T-01d: GNU make 4.3 hands BASH_ENV to a $(shell) child even after unexport, plan fact M8b, so env removes it here)
# (and env, at its full path, gives cat the system folders as PATH: parse time has the caller's PATH, T-01c T16)
# T-01e (scope 3, plan 1.3): CARD is the card id host/build_tools.py card-id read from locks/card, or empty; no other
# byte of the file ever becomes a make value
override CARD := $(shell /usr/bin/env -u BASH_ENV -u ENV PATH=/usr/bin:/bin python3 -I host/build_tools.py card-id $(LOCKS)/card 2>/dev/null)
override RUNS_DIR := docs/evidence/$(CARD)/runs

override PROFILES  := none hello features sim lab trace secpol matrix
PROFILE   ?= none
# Mutants (R13, R16; T-02 scope 8; m14 from R36, m15 from R39): m1-m15, each docs/evidence/T-02/mutants/mN.patch
# against simd's sources. The T-01/T-01b patches (against target/motor/sim_motor.c, no longer built) stand at their
# commits. T-03a (card scope 7): the lab mutants m16-m21, each docs/evidence/T-03a/mutants/mN.patch against simd's
# sources or the runner. `make sim` takes m1-m15; `make lab` takes m1 (R35: the lab notices a broken lease) and m16-m21.
override MUTANTS   := m1 m2 m3 m4 m5 m6 m7 m8 m9 m10 m11 m12 m13 m14 m15 m16 m17 m18 m19 m20 m21 m22 m23 m24
override SIM_MUTANTS := m1 m2 m3 m4 m5 m6 m7 m8 m9 m10 m11 m12 m13 m14 m15
override LAB_MUTANTS := m1 m16 m17 m18 m19 m20 m21 m22 m23 m24
override T03A_MUTANTS := m16 m17 m18 m19 m20 m21
override T03B_MUTANTS := m22 m23 m24   # T-03b calibration: m22 policy-skip (C9), m23 controller-as-root (I1), m24 group-only cleanup (I2)
override mutant_patch  = docs/evidence/$(if $(filter $(T03B_MUTANTS),$(1)),T-03b,$(if $(filter $(T03A_MUTANTS),$(1)),T-03a,T-02))/mutants/$(1).patch
MUTANT    ?=
# R24 (replaces R2's KVM): KVM is not available on this machine, so every run uses TCG.
# Not overridable from the command line; host/qemu-run.sh also checks the lock file locks/accel.
override ACCEL := tcg

# The sim and lab profiles' fixtures (scenarios, accept logs, expected values): staged into the image, hashed in the
# manifest and blob-checked against HEAD like autorun.sh.
override FIXTURES  := target/tests/fixtures

override GROUPS    := hello features sim tests
# T-01c (scope 3, R268): the QNX tools come from $QNX_HOST, never from PATH, and a command-line value cannot replace
# them; host/build_tools.py sdp-tool checks each against the SDP's own package descriptors (plan 1.3). The *_RECORD
# forms are what the stamp and the manifest say (no home path there: T-02 plan F7). mkqnximage finds mkifs,
# mkqnx6fsimg, diskimage, mkfatfsimg and secpolcompile on its PATH, so it runs with MKQNXIMAGE_PATH.
override QCC        := $(QNX_HOST)/usr/bin/qcc
override QCC_RECORD          := <QNX_HOST>/usr/bin/qcc
override MKQNXIMAGE := $(QNX_HOST)/../../common/bin/mkqnximage
override MKQNXIMAGE_RECORD   := <QNX_HOST>/../../common/bin/mkqnximage
override MKQNXIMAGE_PATH := $(QNX_HOST)/usr/bin:/usr/bin:/bin
override MKQNXIMAGE_PATH_RECORD   := <QNX_HOST>/usr/bin:/usr/bin:/bin
override QCCFLAGS  := -Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror
# L2 (T-02 scope 9): the checkout's absolute path must not reach the binaries, so that a second clone in another folder
# builds identical ones (the second-clone check). -ffile-prefix-map maps it to "." in the debug info and __FILE__.
# The manifest records the flag with the placeholder <repo>: an absolute path there would break the manifest's hash
# cross-check after the $HOME scrub (plan fact F7) and fail A5.
override PATHMAP        := -ffile-prefix-map=$(CURDIR)=.
override PATHMAP_RECORD := -ffile-prefix-map=<repo>=.

# R8: security policies only in the secpol profile image. M5 pass 1: open (policy generation); later passes: the
# enforcing mode. The value below is QNX's literal mkqnximage option value, kept as-is.
SECPOL_MODE := secure
ifeq ($(PROFILE),secpol)
  override SECPOL_ARGS := --secpol=$(SECPOL_MODE) --policy=stage/policy.txt
else ifneq ($(filter $(PROFILE),lab matrix),)
  # T-03b (R85/R86): the lab image enforces the F4/isolation policy (target/secpol/lab-policy.txt). Pass 1 generates
  # the record -- `make lab SECPOL_MODE=open` -- and the default secure mode builds the enforcing image from it.
  # T-04b (R135): the matrix image is the lab's, with the same policy and user; `make matrix` refuses SECPOL_MODE=open.
  override SECPOL_ARGS := --secpol=$(SECPOL_MODE) --policy=stage/policy.txt
else
  override SECPOL_ARGS := --secpol=no --policy=none
endif
# T-03b (R86): the lab's controller under test runs as a dedicated non-root user (uid 1000). mkqnximage --users makes
# it (its passwd/group/shadow entry and a data home dir); the runner's getpwnam("ctl_user") resolves it, then spawns
# the controller with POSIX_SPAWN_SETCRED to that uid/gid so it cannot write the root-owned fixtures, out/ or records.
ifneq ($(filter $(PROFILE),lab matrix),)
  override LAB_USER_ARGS := --users=ctl_user   # mkqnximage parses --opt=value (one token, split on '='); a space form is ignored
else
  override LAB_USER_ARGS :=
endif
# T-03a: the lab's runner and controllers (target/runner/, target/controllers/)
override GROUPS    += runner controllers

override MKQNXIMAGE_ARGS := --noprompt --force --type=qemu --arch=x86_64 --ssh-ident=none --graphics=no --cpu=2 --ram=1G \
                   $(SECPOL_ARGS) $(LAB_USER_ARGS)

# T-01d (scope 1, plan 1.2; R276 Q1): the inputs make-caller checks, handed to it through the environment, never pasted
# into recipe text before it has checked them. SECPOL_MODE's two values are QNX's literal mkqnximage option values.
override SECPOL_MODES := secure open
override export CRASHLAB_MK_PROFILE := $(PROFILE)
override export CRASHLAB_MK_PROFILES := $(PROFILES)
override export CRASHLAB_MK_MUTANT := $(MUTANT)
override export CRASHLAB_MK_MUTANTS := $(MUTANTS)
override export CRASHLAB_MK_SECPOL_MODE := $(SECPOL_MODE)
override export CRASHLAB_MK_SECPOL_MODES := $(SECPOL_MODES)

# T-01d (L3, R276): the QEMU runner command has its own name, so RUN= is only ever a run id (ktrace-decode, matrix-judge)
override QEMU_RUNNER := host/qemu-run.sh --mode headless --accel $(ACCEL) --runs-dir $(RUNS_DIR)

# T-01b scope 1 (E-02): every git call names this repository explicitly, and only after host/src_stamp.py
# check-caller-env has refused any variable that redirects git (GIT_DIR, GIT_WORK_TREE, ...; see the script).
# (T-01c: $(GIT) is defined below, after STAMP_ENV.)
# R42/R43 (Codex round 2): src_stamp.py runs git only with every GIT_* variable removed (it refuses otherwise, and runs
# its own git calls with --no-replace-objects and no system or global config). git-guard first checks this make's
# real environment (src_stamp.py check-caller-env, T-01b scope 1) and prints the names; every src_stamp.py call then
# runs without them: the GIT_* variables from the environment or the command line.
override STAMP_GIT_NAMES := $(sort $(foreach v,$(filter GIT_%,$(.VARIABLES)),\
                     $(if $(filter environment command,$(firstword $(origin $(v)))),$(v))))
override STAMP_ENV := env $(foreach v,$(STAMP_GIT_NAMES),-u $(v))
override STAMP_PY := $(STAMP_ENV) python3 -I host/src_stamp.py
# T-01c (scopes 1 and 2, E2; R268): the Makefile's git is src_stamp.py's pinned git (locks/host-tools.lock): each recipe
# that uses $(GIT) starts with $(GIT_PIN), which refuses unless the lock's git checks out. It runs with
# --no-replace-objects, every GIT_* variable removed and no system or global config, as src_stamp.py's own git does.
# A command-line GIT= cannot replace it.
override GIT := $(STAMP_ENV) GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null "$$git" --no-replace-objects -C "$(CURDIR)"
override GIT_PIN  := git=$$($(STAMP_PY) git-path "$(CURDIR)")
override BUILD_PY := $(STAMP_ENV) python3 -I host/build_tools.py
# T-01c E1 (R268): the build recipes look tools up in the system folders only, never in a folder the caller put first
# on PATH (plan F1). The run targets (sim, lab, matrix, ...) keep the caller's PATH for host/qemu-run.sh and $(MAKE).
override BUILD_PATH := /usr/bin:/bin
target image matrix-ctl require-qnx git-guard: override export PATH := $(BUILD_PATH)

# T-01d (plan 1.3, R276): the caller check, the first command of every build and run recipe (host/build_tools.py
# make-caller). It runs with the system folders as PATH also where a run recipe keeps the caller's PATH.
override CALLER_CHECK := /usr/bin/env PATH=$(BUILD_PATH) python3 -I host/build_tools.py make-caller "$$PPID"
# T-01e: host/build_tools.py with the system folders as PATH and no pasted GIT_* name (STAMP_ENV)
override BUILD_TOOL := /usr/bin/env PATH=$(BUILD_PATH) python3 -I host/build_tools.py
# T-01e (scope 1, plan 1.1.3): a recipe that holds $(MAKE) exports the identity of the make running it (make-id's check),
# so each sub-make's make-caller refuses a make that is not that file. The plain assignment first: bash -e stops on it
# when make-parent refuses, and would not on export X=$$(...) (plan fact G4).
override define MAKE_PARENT
parent=$$($(BUILD_TOOL) make-parent "$$PPID")
export CRASHLAB_MK_PARENT_MAKE="$$parent"
endef
# T-01e (scope 3, plan 1.3.2): in every recipe that uses CARD or RUNS_DIR, in its own text (a prerequisite can be skipped)
override define CARD_CHECK
$(BUILD_TOOL) card-id $(LOCKS)/card > /dev/null || { echo "refusing: $(LOCKS)/card must hold one card id (T-01e scope 3)"; exit 1; }
[ -n "$(CARD)" ] || { echo "refusing: $(LOCKS)/card held no card id when make read the Makefile (T-01e scope 3)"; exit 1; }
endef
# T-01d (P1): require-qnx's and git-guard's checks, run inside target, image and matrix-ctl rather than as their
# prerequisites, which `make -o NAME` or `-W NAME` would skip (plan fact M3). `make require-qnx` and `make git-guard`
# run the same text.
override define REQUIRE_QNX
[ -n "$${QNX_HOST:-}" ] && [ -n "$${QNX_TARGET:-}" ] || { echo "Source qnxsdp-env.sh first (QNX_HOST/QNX_TARGET unset)"; exit 1; }
# T-01c (scope 3): qcc, mkqnximage and mkifs from $$QNX_HOST, each the file its SDP package descriptor lists
$(BUILD_PY) sdp-tool qcc mkqnximage mkifs > /dev/null
# T-01e (scope 5): QNX_TARGET is the target tree of the SDP of QNX_HOST (real paths compared)
$(BUILD_PY) sdp-target
endef
override define GIT_GUARD
python3 -I host/src_stamp.py check-caller-env
$(STAMP_PY) check-env "$(CURDIR)"
$(STAMP_PY) git-pin "$(CURDIR)" > /dev/null
endef
# T-01d (scope 4): a count line is there exactly once, and it is 0 ($(1) the key, $(2) the file)
override one_zero = [ "$$(grep -c '^$(1)=' $(2))" = 1 ] && grep -qx '$(1)=0' $(2)

.PHONY: help check-prereqs require-qnx git-guard card-check target image deploy boot-test features sim lab trace \
        secpol qemu host-test hero-test a5-check a6-check clean ktrace-decode matrix matrix-ctl matrix-judge

# T-01f (scope 2, R286 A2, R288 Q3): make-caller is the first command of every recipe (test FA2s)
help:
	@$(CALLER_CHECK)
	echo "Outside the sandbox (R1): target image deploy PROFILE=<$(PROFILES)> boot-test features sim lab"
	echo "                          trace secpol qemu      (sim takes MUTANT=<$(SIM_MUTANTS)>; lab takes <$(LAB_MUTANTS)>)"
	echo "                          ktrace-decode RUN=lab-<UTC>   (that lab run's kernel traces, into build/ktrace/)"
	echo "                          ktrace-decode RUN_DIR=docs/evidence/<card>/runs/<run>   (a committed lab or matrix run)"
	echo "                          matrix CTRL=<committed file.c> NAME=<id>   (T-04b: the controller matrix, rows M1-M5)"
	echo "Inside the sandbox:        check-prereqs host-test hero-test a5-check a6-check clean"
	echo "                          matrix-judge RUN=matrix-<NAME>-<UTC>   (checker/check.py on a matrix run, into build/matrix/)"
	$(CARD_CHECK)
	echo "Current card (locks/card): $(CARD); runs go to $(RUNS_DIR)"

# Print-only prerequisite checks. Installs nothing, changes nothing.
check-prereqs:
	@$(CALLER_CHECK)
	for t in qcc mkqnximage mkifs qemu-system-x86_64 python3 gcc sha256sum; do
	  printf '%-20s %s\n' "$$t" "$$(command -v $$t >/dev/null && echo found || echo MISSING)"
	done
	echo "QNX_HOST set:        $${QNX_HOST:+yes}"
	echo "QNX_TARGET set:      $${QNX_TARGET:+yes}"
	qemu-system-x86_64 --version 2>&1 | head -1 || true
	qcc -V 2>&1 | head -5 || true
	ls -l /dev/kvm 2>&1 || true
	df -h . | tail -1
	free -g | head -2

require-qnx:
	@$(CALLER_CHECK)
	$(REQUIRE_QNX)

# T-01b scope 1: refuse git-redirecting variables before any recipe asks git anything.
git-guard:
	@$(CALLER_CHECK)
	$(GIT_GUARD)

# T-02 scope 9: the runs folder comes from locks/card; refuse a missing or malformed card before any run.
card-check:
	@$(CALLER_CHECK)
	$(CARD_CHECK)
	[[ "$(CARD)" =~ ^T-[0-9]{2}[a-z]?$$ ]] || { echo "$(LOCKS)/card must hold one card id like T-02 (found '$(CARD)')"; exit 1; }
	[ -d "docs/evidence/$(CARD)" ] || { echo "no folder docs/evidence/$(CARD) for the card in $(LOCKS)/card"; exit 1; }

# Clean build of every target/<group>/<prog>.c into build/target/x86_64/<prog>.
# MUTANT=mN (R13, R16): build from a copy of a clean target/ with mN's patch applied (see MUTANTS above).
# T-01b scope 1: the stamp records the git blob of every file under the compiled tree (src_stamp.py tree), taken
# before and after compiling; the build is refused if the two differ. For a mutant, the copy must equal HEAD's
# target/ before the patch, and the patch file must equal HEAD's blob.
# T-01d: make-caller first, then require-qnx's and git-guard's checks (P1: in the recipe, not as prerequisites).
target:
	@$(CALLER_CHECK)
	$(REQUIRE_QNX)
	$(GIT_GUARD)
	src=target
	$(GIT_PIN)
	rm -rf $(BUILD)/target $(BUILD)/mutants
	mkdir -p $(BIN)
	# T-01c (scopes 1, 3, 4): the tools of this build, checked before anything is compiled
	{
	  $(BUILD_PY) make-id "$$PPID" "$(MAKE_VERSION)"
	  $(STAMP_PY) git-pin "$(CURDIR)"
	  $(BUILD_PY) qnx-host
	  $(BUILD_PY) sdp-tool qcc
	} > $(BUILD)/target/tools.txt
	patch_blob=none
	if [ -n "$(MUTANT)" ]; then
	  case " $(MUTANTS) " in *" $(MUTANT) "*) ;; *) echo "MUTANT must be one of: $(MUTANTS)"; exit 1;; esac
	  patch_file=$(call mutant_patch,$(MUTANT))
	  [ -s "$$patch_file" ] || { echo "missing or empty $$patch_file"; exit 1; }
	  $(GIT) diff --quiet HEAD -- target/ || { echo "target/ has uncommitted changes; mutants need a clean tree (R16)"; exit 1; }
	  [ -z "$$($(GIT) ls-files --others --exclude-standard -- target/)" ] || { echo "untracked files in target/ (R16)"; exit 1; }
	  $(STAMP_PY) staged "$(CURDIR)" "$$patch_file=$$patch_file" > $(BUILD)/target/patch-blob.txt
	  $(call one_zero,stage_blob_mismatches,$(BUILD)/target/patch-blob.txt) \
	    || { echo "$$patch_file differs from HEAD's blob; commit it first (R16)"; exit 1; }
	  patch_blob=$$(awk '$$1 == "stage_blob" {print $$2}' $(BUILD)/target/patch-blob.txt)
	  mkdir -p $(BUILD)/mutants/$(MUTANT)
	  cp -a target $(BUILD)/mutants/$(MUTANT)/target
	  $(STAMP_PY) tree "$(CURDIR)" target/ --dir $(BUILD)/mutants/$(MUTANT)/target > $(BUILD)/target/src-prepatch.txt
	  $(call one_zero,src_blob_mismatches,$(BUILD)/target/src-prepatch.txt) \
	    || { echo "the copy of target/ differs from HEAD before the patch (see $(BUILD)/target/src-prepatch.txt)"; exit 1; }
	  patch -p1 --batch --forward -d $(BUILD)/mutants/$(MUTANT) < "$$patch_file"
	  src=$(BUILD)/mutants/$(MUTANT)/target
	fi
	$(STAMP_PY) tree "$(CURDIR)" target/ --dir "$$src" > $(BUILD)/target/src-before.txt
	# T-01c (scope 2): a normal build refuses a tree whose files under target/ are not HEAD's blobs, before compiling
	# T-01d (scope 4): exactly one count line, and it is 0
	if [ -z "$(MUTANT)" ] && ! { $(call one_zero,src_blob_mismatches,$(BUILD)/target/src-before.txt); }; then
	  echo "refusing: $$(sed -n 's/^src_blob_mismatches=//p' $(BUILD)/target/src-before.txt) file(s) under target/ differ from HEAD's blobs (T-01c scope 2; $(BUILD)/target/src-before.txt):"
	  awk '$$1 == "src_blob" && $$4 != "ok" {print "  " $$3 " " $$4}' $(BUILD)/target/src-before.txt | head -20
	  exit 1
	fi
	# T-01d (scope 3): each source group is a plain name and a folder directly under the tree being built; each .c found
	# resolves inside that tree (a mutant patch can add a link, plan fact M10); each program name is plain and comes
	# from one source only. Checked before the first qcc.
	top=$$(realpath -e -- "$$src")
	progs=" "
	for g in $(GROUPS); do
	  [[ "$$g" =~ ^[a-z0-9_]+$$ ]] || { echo "refusing: the source group '$$g' is not a plain name (T-01d scope 3)"; exit 1; }
	  [ -d "$$src/$$g" ] && [ ! -L "$$src/$$g" ] \
	    || { echo "refusing: the source group $$g is not a folder directly under $$src (T-01d scope 3)"; exit 1; }
	  for c in "$$src/$$g"/*.c; do
	    [ -e "$$c" ] || [ -L "$$c" ] || continue
	    r=$$(realpath -e -- "$$c" 2>/dev/null) && [[ "$$r" == "$$top"/* ]] \
	      || { echo "refusing: $$c resolves outside $$src (T-01d scope 3)"; exit 1; }
	    p=$$(basename "$$c" .c)
	    [[ "$$p" =~ ^[a-z0-9][a-z0-9_-]*$$ ]] \
	      || { echo "refusing: $$c: its program name is not [a-z0-9][a-z0-9_-]* (T-01d scope 3)"; exit 1; }
	    case "$$progs" in *" $$p "*) echo "refusing: two sources make the program $$p (T-01d scope 3)"; exit 1;; esac
	    progs="$$progs$$p "
	  done
	done
	n=0
	for g in $(GROUPS); do
	  for c in "$$src/$$g"/*.c; do
	    [ -e "$$c" ] || continue
	    p=$$(basename "$$c" .c)
	    echo "QCC $$c -> $(BIN)/$$p"
	    $(QCC) $(QCCFLAGS) $(PATHMAP) -I"$$src/include" -o "$(BIN)/$$p" "$$c"
	    n=$$((n + 1))
	  done
	done
	[ "$$n" -gt 0 ] || { echo "no target sources found under $$src"; exit 1; }
	# T-01c (scope 3): every program built must be a QNX x86_64 executable (host/build_tools.py elf-check)
	$(BUILD_PY) elf-check $(BIN)/* > $(BUILD)/target/elf-check.txt || { cat $(BUILD)/target/elf-check.txt; exit 1; }
	$(STAMP_PY) tree "$(CURDIR)" target/ --dir "$$src" > $(BUILD)/target/src-after.txt
	cmp -s $(BUILD)/target/src-before.txt $(BUILD)/target/src-after.txt \
	  || { echo "refusing: $$src changed during the build (compare $(BUILD)/target/src-before.txt and src-after.txt)"; exit 1; }
	{
	  echo "mutant=$(or $(MUTANT),none)"
	  echo "git_commit=$$($(GIT) rev-parse HEAD)"
	  echo "git_modified_tracked_files=$$($(GIT) status --porcelain --untracked-files=no | wc -l)"
	  echo "git_untracked_target_files=$$($(GIT) ls-files --others --exclude-standard -- target/ | wc -l)"
	  echo "mutant_patch_blob=$$patch_blob"
	  if [ -n "$(MUTANT)" ]; then
	    # src_blob_* describe the copy before the patch (0 mismatches, checked above); mutant_src_blob lines name the
	    # files the patch changed.
	    cat $(BUILD)/target/src-prepatch.txt
	    awk '$$1 == "src_blob" && $$4 != "ok" {print "mutant_" $$0}' $(BUILD)/target/src-before.txt
	  else
	    cat $(BUILD)/target/src-before.txt
	  fi
	  cat $(BUILD)/target/tools.txt $(BUILD)/target/elf-check.txt
	} > $(STAMP)
	echo "built $$n program(s) from $$src; stamp:"
	grep -v '^src_blob .* ok$$' $(STAMP)

# Rebuild the QNX image from an empty build/image/ for one PROFILE, then write the deploy manifest.
# T-01b scope 1: the files staged from the repo (autorun.sh, post_start.custom, policy.txt) are hashed as staged and
# compared with HEAD's blobs (stage_blob lines and stage_blob_mismatches in the manifest).
image:
	@$(CALLER_CHECK)
	$(REQUIRE_QNX)
	$(GIT_GUARD)
	case " $(PROFILES) " in *" $(PROFILE) "*) ;; *) echo "PROFILE must be one of: $(PROFILES)"; exit 1;; esac
	$(GIT_PIN)
	ls $(BIN)/* >/dev/null 2>&1 || { echo "no binaries in $(BIN); run make target first"; exit 1; }
	[ -s $(STAMP) ] || { echo "missing $(STAMP); run make target first (R20)"; exit 1; }
	[ "$$(sed -n 's/^git_commit=//p' $(STAMP))" = "$$($(GIT) rev-parse HEAD)" ] \
	  || { echo "binaries were built at a different commit than HEAD; run make target again (R20)"; exit 1; }
	# T-01d (scope 6, check a): the programs in $(BIN) are exactly the stamp's program_sha256 list with those hashes,
	# before anything is removed or staged
	$(BUILD_PY) programs $(STAMP) $(BIN) > /dev/null
	# T-01e (scope 2, B2): no tracked file differs from HEAD now (src_stamp.py tracked hashes every file of HEAD's tree on
	# disk: neither the index nor an assume-unchanged or skip-worktree flag hides a change), before anything is staged
	$(STAMP_PY) tracked "$(CURDIR)" > $(BUILD)/image-tracked.txt
	if ! { $(call one_zero,tracked_blob_mismatches,$(BUILD)/image-tracked.txt); }; then
	  echo "refusing: $$(sed -n 's/^tracked_blob_mismatches=//p' $(BUILD)/image-tracked.txt) tracked file(s) differ from HEAD (T-01e scope 2; $(BUILD)/image-tracked.txt):"
	  awk '$$1 == "tracked_blob" {print "  " $$2 " " $$3}' $(BUILD)/image-tracked.txt | head -20
	  exit 1
	fi
	# T-01e (scope 5): the SDP's traceprinter, checked before anything is staged (a regular file listed in a package
	# descriptor, passing elf-check's rules)
	rm -f $(BUILD)/image-traceprinter.txt
	if [ "$(PROFILE)" = trace ]; then
	  $(BUILD_PY) sdp-target traceprinter > $(BUILD)/image-traceprinter.txt
	fi
	# T-07b (R346, design section (c)): HAM's three SDP files for the lab and matrix images, checked before anything is
	# staged (each listed by one package descriptor, passing elf-check's program or shared-library rules)
	rm -f $(BUILD)/image-ham.txt
	if [ "$(PROFILE)" = lab ] || [ "$(PROFILE)" = matrix ]; then
	  $(BUILD_PY) sdp-target ham hamctrl libham.so.2 > $(BUILD)/image-ham.txt
	  [ -s target/image/ham.conf ] || { echo "missing target/image/ham.conf"; exit 1; }
	fi
	for f in target/image/autorun.sh target/image/post_start.custom; do [ -s "$$f" ] || { echo "missing $$f"; exit 1; }; done
	rm -rf $(IMAGE_DIR) $(MANIFEST) $(MANIFEST).new $(MANIFEST).refused
	mkdir -p $(STAGE)/bin $(IMAGE_DIR)/local/snippets
	staged_programs=""
	if [ "$(PROFILE)" = matrix ]; then
	  # T-04b (R135): the matrix image holds only the lab programs a matrix row runs and the controller under test,
	  # named by the build stamp (`make matrix-ctl` wrote it there), never by this command line (as R20's mutant id)
	  ctl=$$(sed -n 's/^matrix_ctl_name=//p' $(STAMP))
	  [ "$$(grep -c '^matrix_ctl_name=' $(STAMP))" = 1 ] && [[ "$$ctl" =~ ^[a-z][a-z0-9-]{0,23}$$ ]] \
	    || { echo "$(STAMP) names no matrix controller; build with make matrix"; exit 1; }
	  # T-07: the hog (target/runner/hog.c), started by the runner; T-07b: HAM's set-up program and launcher
	  for b in simd runner lab_test hog ham_setup ham_launch "$$ctl"; do
	    [ -s "$(BIN)/$$b" ] || { echo "missing $(BIN)/$$b"; exit 1; }
	    cp -p "$(BIN)/$$b" $(STAGE)/bin/
	  done
	  printf '%s\n' "$$ctl" > $(STAGE)/matrix-ctl
	  staged_programs="simd runner lab_test hog ham_setup ham_launch $$ctl"
	else
	  cp -p $(BIN)/* $(STAGE)/bin/
	fi
	# T-01d (scope 6, check b): the staged copies, right after the copy (before traceprinter is added)
	$(BUILD_PY) programs $(STAMP) $(STAGE)/bin $$staged_programs > /dev/null
	if [ "$(PROFILE)" = trace ]; then
	  # R27: the SDP's traceprinter, staged like our binaries (hashed in the manifest, dump-checked on the target).
	  # It needs only libc.so.6 and libgcc_s.so.1, which the image already has.
	  [ -s "$(QNX_TARGET)/x86_64/usr/bin/traceprinter" ] || { echo "missing traceprinter in the SDP target tree"; exit 1; }
	  cp -p "$(QNX_TARGET)/x86_64/usr/bin/traceprinter" $(STAGE)/bin/traceprinter
	  # T-01e (scope 5): the staged copy is the file sdp-target checked
	  tp_sha=$$(sed -n 's/^traceprinter_sha256=//p' $(BUILD)/image-traceprinter.txt)
	  [ "$$(sha256sum $(STAGE)/bin/traceprinter | cut -d' ' -f1)" = "$$tp_sha" ] \
	    || { echo "refusing: the staged traceprinter is not the file sdp-target checked (T-01e scope 5)"; exit 1; }
	fi
	if [ "$(PROFILE)" = lab ] || [ "$(PROFILE)" = matrix ]; then
	  # T-07b (R346, design section (c)): HAM's files in stage/ham/ (stage/bin keeps the build's own programs), each the
	  # file sdp-target checked; the lab's HAM configuration as stage/ham.conf
	  mkdir -p $(STAGE)/ham
	  for spec in "ham sbin/ham" "hamctrl sbin/hamctrl" "libham lib/libham.so.2"; do
	    key=$${spec%% *}
	    rel=$${spec#* }
	    n=$${rel##*/}
	    cp -p "$(QNX_TARGET)/x86_64/usr/$$rel" "$(STAGE)/ham/$$n"
	    want=$$(sed -n "s/^$${key}_sha256=//p" $(BUILD)/image-ham.txt)
	    [ -n "$$want" ] && [ "$$(sha256sum "$(STAGE)/ham/$$n" | cut -d' ' -f1)" = "$$want" ] \
	      || { echo "refusing: the staged $$n is not the file sdp-target checked (T-07b)"; exit 1; }
	  done
	  cp -p target/image/ham.conf $(STAGE)/ham.conf
	fi
	cp -p target/image/autorun.sh $(STAGE)/autorun.sh
	printf '%s\n' "$(PROFILE)" > $(STAGE)/profile
	if [ "$(PROFILE)" = secpol ]; then
	  [ -s target/secpol/policy.txt ] || { echo "missing target/secpol/policy.txt"; exit 1; }
	  cp -p target/secpol/policy.txt $(STAGE)/policy.txt
	elif [ "$(PROFILE)" = lab ] || [ "$(PROFILE)" = matrix ]; then
	  # T-03b (R85): the lab's own F4/isolation policy, staged as stage/policy.txt (mkqnximage --policy expects that path)
	  [ -s target/secpol/lab-policy.txt ] || { echo "missing target/secpol/lab-policy.txt"; exit 1; }
	  cp -p target/secpol/lab-policy.txt $(STAGE)/policy.txt
	fi
	if [ "$(PROFILE)" = sim ] || [ "$(PROFILE)" = lab ] || [ "$(PROFILE)" = matrix ]; then
	  # T-02, T-03a: the fixtures sim_test, lab_test and simd read, as plain files (no subfolders)
	  ls $(FIXTURES)/* >/dev/null 2>&1 || { echo "no fixtures in $(FIXTURES)"; exit 1; }
	  mkdir -p $(STAGE)/fixtures
	  for f in $(FIXTURES)/*; do
	    [ -f "$$f" ] && [ ! -L "$$f" ] || { echo "$$f is not a plain file"; exit 1; }
	    cp -p "$$f" $(STAGE)/fixtures/
	  done
	fi
	ktrace_rows=none
	klock=$(LOCKS)/ktrace
	krows='C1..C8'
	ktrace_re='^(none|C[1-8]( C[1-8])*)$$'
	if [ "$(PROFILE)" = matrix ]; then
	  # T-04b (R135 Q8): the matrix's rows from $(LOCKS)/ktrace-matrix (one line: none, or rows M1 .. M5), checked and
	  # staged as the lab's are
	  klock=$(LOCKS)/ktrace-matrix
	  krows='M1..M5'
	  ktrace_re='^(none|M[1-5]( M[1-5])*)$$'
	fi
	if [ "$(PROFILE)" = lab ] || [ "$(PROFILE)" = matrix ]; then
	  # T-05 (R70 Q3): the rows whose kernel trace lab_test records, from $(LOCKS)/ktrace: one line, "none" or rows
	  # C1 .. C8 separated by single spaces. Staged like autorun.sh: blob-checked against HEAD, hashed in the manifest.
	  # Not settable from the command line, so "make lab" stays the whole command.
	  [ -f $$klock ] && [ ! -L $$klock ] || { echo "missing $$klock (the rows lab_test traces)"; exit 1; }
	  ktrace_rows=$$(cat $$klock)
	  [ "$$(wc -l < $$klock)" = 1 ] && [[ "$$ktrace_rows" =~ $$ktrace_re ]] \
	    || { echo "$$klock must hold one line: none, or rows $$krows separated by single spaces"; exit 1; }
	  [ "$$(printf '%s\n' $$ktrace_rows | sort | uniq -d | wc -l)" = 0 ] || { echo "$$klock names a row twice"; exit 1; }
	  if [ "$$ktrace_rows" != none ]; then
	    # the SDP's tracelogger, hashed below so the guest's own hash of /system/bin/tracelogger can be compared with it
	    [ -s "$(QNX_TARGET)/x86_64/usr/sbin/tracelogger" ] || { echo "missing tracelogger in the SDP target tree"; exit 1; }
	  fi
	  cp -p $$klock $(STAGE)/ktrace-rows
	fi
	cp -p target/image/post_start.custom $(IMAGE_DIR)/local/snippets/post_start.custom
	# data_files.custom: guest paths are relative to /data; host paths are relative to build/image/.
	{
	  echo '[uid=0 gid=0 type=dir dperms=755] crashlab'
	  echo '[uid=0 gid=0 type=dir dperms=755] crashlab/bin'
	  for f in $(STAGE)/bin/*; do
	    n=$$(basename "$$f")
	    echo "[uid=0 gid=0 perms=755] crashlab/bin/$$n = stage/bin/$$n"
	  done
	  echo '[uid=0 gid=0 perms=755] crashlab/autorun.sh = stage/autorun.sh'
	  echo '[uid=0 gid=0 perms=444] crashlab/profile = stage/profile'
	  if [ "$(PROFILE)" = sim ] || [ "$(PROFILE)" = lab ] || [ "$(PROFILE)" = matrix ]; then
	    echo '[uid=0 gid=0 type=dir dperms=755] crashlab/fixtures'
	    echo '[uid=0 gid=0 type=dir dperms=755] crashlab/out'
	    for f in $(STAGE)/fixtures/*; do
	      n=$$(basename "$$f")
	      echo "[uid=0 gid=0 perms=444] crashlab/fixtures/$$n = stage/fixtures/$$n"
	    done
	  fi
	  if [ "$(PROFILE)" = lab ] || [ "$(PROFILE)" = matrix ]; then
	    echo '[uid=0 gid=0 perms=444] crashlab/ktrace-rows = stage/ktrace-rows'
	    # T-07b: HAM's files and the lab's HAM configuration
	    echo '[uid=0 gid=0 type=dir dperms=755] crashlab/ham'
	    for f in $(STAGE)/ham/*; do
	      n=$$(basename "$$f")
	      echo "[uid=0 gid=0 perms=755] crashlab/ham/$$n = stage/ham/$$n"
	    done
	    echo '[uid=0 gid=0 perms=444] crashlab/ham.conf = stage/ham.conf'
	  fi
	  if [ "$(PROFILE)" = matrix ]; then   # T-04b: the controller under test's name, for autorun's lab_test --matrix
	    echo '[uid=0 gid=0 perms=444] crashlab/matrix-ctl = stage/matrix-ctl'
	  fi
	} > $(IMAGE_DIR)/local/snippets/data_files.custom
	# T-01c (scope 3): mkqnximage and the tools it runs, checked before it runs (host/build_tools.py sdp-tool)
	{
	  $(BUILD_PY) sdp-tool mkqnximage mkifs
	  $(BUILD_PY) sdp-tool --optional mkqnx6fsimg diskimage mkfatfsimg secpolcompile
	  echo "mkqnximage_tool_path=$(MKQNXIMAGE_PATH_RECORD)"
	  if [ "$(PROFILE)" = trace ]; then cat $(BUILD)/image-traceprinter.txt; fi   # T-01e: into the manifest
	} > $(BUILD)/image-tools.txt
	( cd $(IMAGE_DIR) && PATH="$(MKQNXIMAGE_PATH)" "$(MKQNXIMAGE)" $(MKQNXIMAGE_ARGS) ) 2>&1 | tee $(BUILD)/mkqnximage.log
	for f in $(IMAGE_DIR)/output/ifs.bin $(IMAGE_DIR)/output/disk-qemu.vmdk; do
	  [ -s "$$f" ] || { echo "image build produced no $$f"; exit 1; }
	done
	# Fix a: the .vmdk is a descriptor; hash the disk data file(s) it names as well.
	extents=$$(cd $(IMAGE_DIR) && python3 -I ../../host/vmdk_extents.py output/disk-qemu.vmdk)
	[ -n "$$extents" ] || { echo "disk descriptor names no data file"; exit 1; }
	staged="stage/autorun.sh=target/image/autorun.sh local/snippets/post_start.custom=target/image/post_start.custom"
	if [ "$(PROFILE)" = secpol ]; then staged="$$staged stage/policy.txt=target/secpol/policy.txt"; fi
	if [ "$(PROFILE)" = lab ] || [ "$(PROFILE)" = matrix ]; then staged="$$staged stage/policy.txt=target/secpol/lab-policy.txt"; fi
	if [ "$(PROFILE)" = sim ] || [ "$(PROFILE)" = lab ] || [ "$(PROFILE)" = matrix ]; then
	  for f in $(STAGE)/fixtures/*; do n=$$(basename "$$f"); staged="$$staged stage/fixtures/$$n=$(FIXTURES)/$$n"; done
	fi
	if [ "$(PROFILE)" = lab ] || [ "$(PROFILE)" = matrix ]; then staged="$$staged stage/ktrace-rows=$$klock"; fi
	if [ "$(PROFILE)" = lab ] || [ "$(PROFILE)" = matrix ]; then staged="$$staged stage/ham.conf=target/image/ham.conf"; fi
	( cd $(IMAGE_DIR) && $(STAMP_ENV) python3 -I ../../host/src_stamp.py staged "$(CURDIR)" $$staged ) > $(BUILD)/stage-blobs.txt
	{
	  echo "profile=$(PROFILE)"
	  cat $(STAMP)
	  echo "qcc_flags=$(QCCFLAGS) $(PATHMAP_RECORD)"
	  echo "mkqnximage_cmd=cd $(IMAGE_DIR) && PATH=$(MKQNXIMAGE_PATH_RECORD) $(MKQNXIMAGE_RECORD) $(strip $(MKQNXIMAGE_ARGS))"
	  cat $(BUILD)/image-tools.txt
	  echo "# git blobs of the files staged from the repo (paths relative to $(IMAGE_DIR)/), compared with HEAD"
	  cat $(BUILD)/stage-blobs.txt
	  if [ "$(PROFILE)" = lab ] || [ "$(PROFILE)" = matrix ]; then
	    # T-05: the rows lab_test traces, and the SDP tracelogger whose hash the guest's must equal
	    echo "ktrace_rows=$$ktrace_rows"
	    if [ "$$ktrace_rows" != none ]; then
	      echo "sdp_tracelogger_sha256=$$(sha256sum "$(QNX_TARGET)/x86_64/usr/sbin/tracelogger" | cut -d' ' -f1)"
	    fi
	    cat $(BUILD)/image-ham.txt   # T-07b: HAM's three SDP files (sdp-target's lines)
	  fi
	  echo "# sha256, paths relative to $(IMAGE_DIR)/"
	  ( cd $(IMAGE_DIR) && sha256sum stage/bin/* stage/autorun.sh stage/profile $$(ls stage/policy.txt 2>/dev/null) \
	      $$(ls stage/ktrace-rows 2>/dev/null) $$(ls stage/matrix-ctl 2>/dev/null) \
	      $$(ls stage/ham.conf stage/ham/* 2>/dev/null) \
	      $$(ls stage/fixtures/* 2>/dev/null) local/snippets/* output/ifs.bin output/disk-qemu.vmdk $$extents )
	} > $(MANIFEST).new
	# T-01d (scope 4 and scope 6 check c; R276 Q5): the manifest is checked under a temporary name (no key twice, no two
	# hash lines for one path, each staged program's hash line the stamp's) and moved into place only when it passes,
	# so a refused manifest never reaches host/qemu-run.sh, which writes the run's deploy-manifest.sha256
	if ! $(BUILD_PY) manifest-check $(MANIFEST).new $(STAMP) $(if $(filter trace,$(PROFILE)),--extra "traceprinter=$$tp_sha") \
	     $$staged_programs > /dev/null; then
	  mv -f -- $(MANIFEST).new $(MANIFEST).refused
	  echo "refusing: the manifest failed its check (T-01d scope 4); kept as $(MANIFEST).refused"
	  exit 1
	fi
	mv -f -- $(MANIFEST).new $(MANIFEST)
	echo "wrote $(MANIFEST)"

deploy:
	@$(CALLER_CHECK)
	$(MAKE_PARENT)
	$(MAKE) target
	$(MAKE) image PROFILE=$(PROFILE)

# Headless runs: each deploys its own profile from a clean build, then boots once.
# Timeouts are 2x the KVM-era values for TCG (R24): boot-test 300 -> 600 s; the others 600 -> 1200 s.
boot-test features sim lab trace secpol qemu matrix matrix-judge: card-check

boot-test:
	@$(CALLER_CHECK)
	$(CARD_CHECK)
	$(MAKE_PARENT)
	[ -z "$(MUTANT)" ] || { echo "MUTANT is only for sim and lab"; exit 1; }
	$(MAKE) deploy PROFILE=hello
	CRASHLAB_MAKE_CMD="make boot-test" $(QEMU_RUNNER) --suite boot-test --timeout 600

features:
	@$(CALLER_CHECK)
	$(CARD_CHECK)
	$(MAKE_PARENT)
	[ -z "$(MUTANT)" ] || { echo "MUTANT is only for sim and lab"; exit 1; }
	$(MAKE) deploy PROFILE=features
	CRASHLAB_MAKE_CMD="make features" $(QEMU_RUNNER) --suite features --timeout 1200

# T-02: sim_test (T00-T14, S1-S6) on simd; MUTANT=mN builds simd from a clean copy with mN's patch (R16).
sim:
	@$(CALLER_CHECK)
	$(CARD_CHECK)
	$(MAKE_PARENT)
	suite=sim$(if $(MUTANT),-$(MUTANT))
	[ -z "$(MUTANT)" ] || case " $(SIM_MUTANTS) " in *" $(MUTANT) "*) ;; *) echo "sim takes MUTANT=<$(SIM_MUTANTS)>"; exit 1;; esac
	$(MAKE) deploy PROFILE=sim MUTANT=$(MUTANT)
	CRASHLAB_MAKE_CMD="make sim$(if $(MUTANT), MUTANT=$(MUTANT))" $(QEMU_RUNNER) --suite "$$suite" --timeout 1200

# T-03a: lab_test (C1-C8, L1-L3, D1) runs the runner, simd and the controllers; MUTANT=mN builds from a clean copy with
# mN's patch (R16), mN in LAB_MUTANTS.
lab:
	@$(CALLER_CHECK)
	$(CARD_CHECK)
	$(MAKE_PARENT)
	suite=lab$(if $(MUTANT),-$(MUTANT))
	[ -z "$(MUTANT)" ] || case " $(LAB_MUTANTS) " in *" $(MUTANT) "*) ;; *) echo "lab takes MUTANT=<$(LAB_MUTANTS)>"; exit 1;; esac
	$(MAKE) deploy PROFILE=lab MUTANT=$(MUTANT)
	CRASHLAB_MAKE_CMD="make lab$(if $(MUTANT), MUTANT=$(MUTANT))" $(QEMU_RUNNER) --suite "$$suite" --timeout 1200

# T-04b (R135): the controller matrix. CTRL, one committed .c file of this repository, is built as one binary NAME with
# the lab's flags and run through lab_test's rows M1-M5 (lab_test --matrix) under the enforcing lab policy, as
# default__ctl, uid 1000, in an image that holds only simd, runner, lab_test and NAME. Before anything is built: the
# inputs (host/matrix_input.py) and the freeze check (host/freeze_check.py: once LAB_FREEZE is recorded no lab file may
# differ from it; once a checker tag reaches HEAD, no checker file may differ from the newest one, T-04d R165). The run goes to $(RUNS_DIR)/matrix-<NAME>-<UTC>;
# `make matrix-judge RUN=<that id>` judges it with checker/check.py.
CTRL ?=
NAME ?=
# never pasted into a recipe's shell text: the recipes read them as quoted shell variables, checked first
export CTRL NAME
matrix: git-guard
	@$(CALLER_CHECK)
	$(CARD_CHECK)
	$(MAKE_PARENT)
	[ -z "$(MUTANT)" ] || { echo "MUTANT is not for the matrix: CTRL names the controller's own source"; exit 1; }
	[ "$(SECPOL_MODE)" = secure ] || { echo "the matrix runs under the enforcing lab policy only (SECPOL_MODE=secure)"; exit 1; }
	$(STAMP_ENV) python3 -I host/matrix_input.py "$(CURDIR)" "$$CTRL" "$$NAME" > /dev/null \
	  || { $(STAMP_ENV) python3 -I host/matrix_input.py "$(CURDIR)" "$$CTRL" "$$NAME"; exit 1; }
	$(STAMP_ENV) python3 -I host/freeze_check.py "$(CURDIR)" "$(CARD)"
	$(MAKE) target
	$(MAKE) matrix-ctl CTRL="$$CTRL" NAME="$$NAME"
	$(MAKE) image PROFILE=matrix
	CRASHLAB_MAKE_CMD="make matrix CTRL=$$CTRL NAME=$$NAME" $(QEMU_RUNNER) --suite "matrix-$$NAME" --timeout 1200

# T-04b: the matrix controller's build, after `make target` (a step of `make matrix`, not run alone). The same compile
# command the lab's own programs get, on CTRL only, with the lab's headers only (R135 Q7). CTRL must be HEAD's blob
# (src_stamp.py staged, R16's rule for mutant patches) and must not change during the build. The lines it appends to
# the build stamp go into the manifest (matrix_ctl_*, the freeze check's), where the evidence check reads them.
matrix-ctl:
	@$(CALLER_CHECK)
	$(CARD_CHECK)
	$(REQUIRE_QNX)
	$(GIT_GUARD)
	[ -s $(STAMP) ] || { echo "missing $(STAMP); make matrix runs make target first"; exit 1; }
	$(GIT_PIN)
	[ "$$(sed -n 's/^git_commit=//p' $(STAMP))" = "$$($(GIT) rev-parse HEAD)" ] \
	  || { echo "binaries were built at a different commit than HEAD; run make matrix again (R20)"; exit 1; }
	! grep -q '^matrix_ctl_' $(STAMP) || { echo "$(STAMP) already names a matrix controller; make matrix builds from clean"; exit 1; }
	$(STAMP_ENV) python3 -I host/matrix_input.py "$(CURDIR)" "$$CTRL" "$$NAME" > $(BUILD)/target/matrix-input.txt \
	  || { cat $(BUILD)/target/matrix-input.txt; exit 1; }
	$(STAMP_PY) staged "$(CURDIR)" "$$CTRL=$$CTRL" > $(BUILD)/target/matrix-blob.txt
	$(call one_zero,stage_blob_mismatches,$(BUILD)/target/matrix-blob.txt) \
	  || { echo "$$CTRL is not HEAD's blob; commit it first (R16; T-04b)"; exit 1; }
	blob=$$(awk '$$1 == "stage_blob" {print $$2}' $(BUILD)/target/matrix-blob.txt)
	$(STAMP_ENV) python3 -I host/freeze_check.py "$(CURDIR)" "$(CARD)" > $(BUILD)/target/freeze-check.txt \
	  || { cat $(BUILD)/target/freeze-check.txt; exit 1; }
	before=$$(sha256sum "$$CTRL" | cut -d' ' -f1)
	[ "$$before" = "$$(sed -n 's/^matrix_ctl_src_sha256=//p' $(BUILD)/target/matrix-input.txt)" ] \
	  || { echo "refusing: $$CTRL changed since its check"; exit 1; }
	echo "QCC $$CTRL -> $(BIN)/$$NAME"
	$(QCC) $(QCCFLAGS) $(PATHMAP) -I"target/include" -o "$(BIN)/$$NAME" "$$CTRL"
	[ "$$(sha256sum "$$CTRL" | cut -d' ' -f1)" = "$$before" ] || { echo "refusing: $$CTRL changed during the build"; exit 1; }
	# T-01c (scope 3): the controller must be a QNX x86_64 executable too
	$(BUILD_PY) elf-check "$(BIN)/$$NAME" > $(BUILD)/target/matrix-elf-check.txt \
	  || { cat $(BUILD)/target/matrix-elf-check.txt; exit 1; }
	# T-01g (scope 1, R316): the controller's program line for the stamp, from the elf-check that checked it. The
	# calibration build (CTRL the lab program NAME's own source, target/<group>/NAME.c, built by make target) adds none:
	# matrix-program refuses unless the rebuilt binary's SHA-256 is the stamp's one line for NAME (the lab's own binary)
	$(BUILD_PY) matrix-program $(STAMP) "$$NAME" "$$CTRL" $(BUILD)/target/matrix-elf-check.txt $(GROUPS) \
	  > $(BUILD)/target/matrix-program.txt
	{
	  cat $(BUILD)/target/matrix-input.txt
	  echo "matrix_ctl_src_blob=$$blob"
	  echo "matrix_ctl_bin_sha256=$$(sha256sum "$(BIN)/$$NAME" | cut -d' ' -f1)"
	  echo "matrix_ctl_cmd=$(QCC_RECORD) $(QCCFLAGS) $(PATHMAP_RECORD) -Itarget/include -o $(BIN)/$$NAME $$CTRL"
	  echo "matrix_ctl_elf_check=ok"
	  # T-01d (scope 6): the controller's program line, from the elf-check that checked it, so make image ties it too
	  # (none for the calibration build: T-01g)
	  cat $(BUILD)/target/matrix-program.txt
	  cat $(BUILD)/target/freeze-check.txt
	} >> $(STAMP)
	[ -s $(BUILD)/target/matrix-program.txt ] \
	  || echo "the calibration build: $$NAME is the lab's own binary (the stamp's program line for it); no second line"
	echo "built the matrix controller $$NAME from $$CTRL; its stamp lines:"
	grep -E '^(matrix_|lab_freeze|checker_v[0-9]+)' $(STAMP)

# T-04b: checker/check.py on one matrix run of the current card (inside the sandbox; it writes under build/ only).
matrix-judge:
	@$(CALLER_CHECK)
	$(CARD_CHECK)
	run_re='^matrix-[a-z][a-z0-9-]{0,23}-[0-9]{8}T[0-9]{6}Z$$'
	# T-01d (P4): RUN is read as a quoted shell variable (exported), never pasted into this text
	[[ "$$RUN" =~ $$run_re ]] || { echo "RUN must be a matrix run id of the current card, like RUN=matrix-reference-20261120T120000Z"; exit 1; }
	[ -d "$(RUNS_DIR)/$$RUN" ] || { echo "no run folder $(RUNS_DIR)/$$RUN"; exit 1; }
	out=$(BUILD)/matrix/$$RUN
	rm -rf -- "$${out:?}"
	mkdir -p "$$out"
	python3 -I checker/check.py matrix "$(RUNS_DIR)/$$RUN" --rows M1,M2,M3,M4,M5 --out "$$out" | tee "$$out/console.txt"
	echo "verdicts: $$out (not tracked; the builder copies them into the card's evidence folder)"

trace:
	@$(CALLER_CHECK)
	$(CARD_CHECK)
	$(MAKE_PARENT)
	[ -z "$(MUTANT)" ] || { echo "MUTANT is only for sim and lab"; exit 1; }
	$(MAKE) deploy PROFILE=trace
	CRASHLAB_MAKE_CMD="make trace" $(QEMU_RUNNER) --suite trace --timeout 1200

secpol:
	@$(CALLER_CHECK)
	$(CARD_CHECK)
	$(MAKE_PARENT)
	[ -z "$(MUTANT)" ] || { echo "MUTANT is only for sim and lab"; exit 1; }
	$(MAKE) deploy PROFILE=secpol
	CRASHLAB_MAKE_CMD="make secpol" $(QEMU_RUNNER) --suite secpol --timeout 1200

# Interactive console on the image already built (no rebuild). The owner runs this in their own terminal.
# Leave the console with Ctrl-a x.
qemu:
	@$(CALLER_CHECK)
	$(CARD_CHECK)
	CRASHLAB_MAKE_CMD="make qemu" host/qemu-run.sh --mode interactive --accel $(ACCEL) --runs-dir $(RUNS_DIR) --suite qemu --timeout 3600

# T-05 (rulings R66, R70): decode the kernel traces of one traced lab run of the current card with the SDP's host
# traceprinter. It needs the QNX license, so this runs outside the sandbox. For every row of the run's ktrace.txt
# whose dump is the file lab_test hashed (match=yes), <runs>/<RUN>/ktrace/<row>.kev must exist, be non-empty and have
# the size and SHA-256 ktrace.txt records. Each is decoded twice into build/ktrace/<RUN>/; both passes must be
# non-empty and identical. decode.txt records the tool's SHA-256, the first lines it prints (its versions), each
# command, and the size and SHA-256 of every input and output, with the home folder as ~. Nothing under docs/ is
# written: the builder copies what the card commits.
RUN ?=
RUN_DIR ?=
# T-01d (P4): read by ktrace-decode and matrix-judge as quoted shell variables, as CTRL and NAME are
export RUN RUN_DIR
ktrace-decode: require-qnx git-guard card-check
	@$(CALLER_CHECK)
	$(CARD_CHECK)
	run_re='^lab-[0-9]{8}T[0-9]{6}Z$$'
	$(GIT_PIN)
	# T-04c (plan.md 2.2): RUN_DIR=docs/evidence/<card>/runs/<lab-... or matrix-...> decodes a committed run of any
	# card (every file of its ktrace/ folder tracked); RUN= keeps its meaning (a lab run of the current card)
	# T-01d (P4): RUN and RUN_DIR are read as quoted shell variables (exported), never pasted into this text
	if [ -n "$$RUN_DIR" ]; then
	  [ "$(origin RUN)" != "command line" ] || { echo "give RUN or RUN_DIR, not both"; exit 1; }
	  dir_re='^docs/evidence/T-[0-9]{2}[a-z]?/runs/(lab|matrix-[a-z][a-z0-9-]{0,23})-[0-9]{8}T[0-9]{6}Z$$'
	  [[ "$$RUN_DIR" =~ $$dir_re ]] || { echo "RUN_DIR must be docs/evidence/<card>/runs/<lab- or matrix- run id>"; exit 1; }
	  $(GIT) ls-files --error-unmatch -- "$$RUN_DIR/ktrace.txt" > /dev/null 2>&1 || { echo "$$RUN_DIR/ktrace.txt is not a committed file"; exit 1; }
	  run=$$RUN_DIR
	else
	  [[ "$$RUN" =~ $$run_re ]] || { echo "RUN must be a lab run id of the current card, like RUN=lab-20261114T120000Z"; exit 1; }
	  run=$(RUNS_DIR)/$$RUN
	fi
	id=$${run##*/}
	out=$(BUILD)/ktrace/$$id
	[ -s "$$run/ktrace.txt" ] || { echo "no $$run/ktrace.txt (not a traced lab run)"; exit 1; }
	grep -qx 'overall=OK' "$$run/ktrace.txt" || { echo "$$run/ktrace.txt does not say overall=OK"; exit 1; }
	grep -qx 'status=COMPLETE' "$$run/result.txt" || { echo "$$run is not a COMPLETE run"; exit 1; }
	tp="$(QNX_HOST)/usr/bin/traceprinter"
	[ -f "$$tp" ] && [ -x "$$tp" ] || { echo "no traceprinter in the SDP host tree"; exit 1; }
	# T-01e (R282 Q8): the host traceprinter is the file an SDP package descriptor lists, as the build's tools are
	$(BUILD_PY) sdp-tool traceprinter > /dev/null
	rows=$$(sed -n 's/^row=\([A-Za-z0-9-]*\) .* match=yes .*$$/\1/p' "$$run/ktrace.txt")
	[ -n "$$rows" ] || { echo "$$run/ktrace.txt has no row with match=yes"; exit 1; }
	rm -rf -- "$${out:?}"
	mkdir -p "$$out"
	{
	  echo "run=$$id"
	  echo "traceprinter=$$tp"
	  echo "traceprinter_sha256=$$(sha256sum "$$tp" | cut -d' ' -f1)"
	} > "$$out/decode.txt"
	for r in $$rows; do
	  kev="$$run/ktrace/$$r.kev"
	  [ -s "$$kev" ] || { echo "missing or empty $$kev"; exit 1; }
	  [ -z "$$RUN_DIR" ] || $(GIT) ls-files --error-unmatch -- "$$kev" > /dev/null 2>&1 || { echo "$$kev is not a committed file"; exit 1; }
	  want=$$(sed -n "s/^row=$$r .* dump_bytes=\([0-9]*\) dump_sha256=\([0-9a-f]*\) .*/\1 \2/p" "$$run/ktrace.txt")
	  got="$$(wc -c < "$$kev" | tr -d ' ') $$(sha256sum "$$kev" | cut -d' ' -f1)"
	  [ "$$got" = "$$want" ] || { echo "$$kev ($$got) is not the file ktrace.txt records ($$want)"; exit 1; }
	  for pass in 1 2; do
	    timeout 300 "$$tp" -f "$$kev" -o "$$out/$$r.pass$$pass.txt" < /dev/null > "$$out/$$r.pass$$pass.console" 2>&1 \
	      || { echo "traceprinter failed on $$kev (pass $$pass; see $$out/$$r.pass$$pass.console)"; exit 1; }
	    [ -s "$$out/$$r.pass$$pass.txt" ] || { echo "traceprinter wrote no text for $$kev (pass $$pass)"; exit 1; }
	  done
	  cmp -s "$$out/$$r.pass1.txt" "$$out/$$r.pass2.txt" || { echo "two decodes of $$kev differ"; exit 1; }
	  mv "$$out/$$r.pass1.txt" "$$out/$$r.txt"
	  rm -f -- "$${out:?}/$$r.pass2.txt"
	  {
	    echo "row=$$r usable=$$(sed -n "s/^row=$$r .* usable=\(yes\|no\)$$/\1/p" "$$run/ktrace.txt")"
	    echo "kev=$$kev kev_bytes=$${got% *} kev_sha256=$${got#* }"
	    text_sha=$$(sha256sum "$$out/$$r.txt" | cut -d' ' -f1)
	    echo "text=$$out/$$r.txt text_bytes=$$(wc -c < "$$out/$$r.txt" | tr -d ' ') text_sha256=$$text_sha second_pass=identical"
	    echo "command=timeout 300 $$tp -f $$kev -o $$out/$$r.txt"
	    echo "text_head=$$(head -2 "$$out/$$r.txt" | tr '\n' '|')"
	    echo "console_bytes=$$(cat "$$out/$$r.pass1.console" "$$out/$$r.pass2.console" | wc -c | tr -d ' ')"
	  } >> "$$out/decode.txt"
	done
	# T-01e (R282 Q5): the home folder written as ~ by a step that reads HOME as data, never as program text
	$(BUILD_TOOL) tilde-file "$$out/decode.txt"
	cat "$$out/decode.txt"
	echo "decoded rows: $$(echo $$rows); record: $$out/decode.txt"

# Host-only tests (inside the sandbox). Never runs QNX code.
host-test:
	@$(CALLER_CHECK)
	mkdir -p $(BUILD)/host
	if [ -e tests/host/contract_layout.c ]; then
	  gcc -std=c11 -Wall -Wextra -Werror -Itarget/include -o $(BUILD)/host/contract_layout tests/host/contract_layout.c
	  $(BUILD)/host/contract_layout
	fi
	python3 -I tests/host/run.py tests/host
	# T-04b (R136, plan N10): a card's tools kept outside the frozen lab paths (docs/evidence/<card>/tools/, built after
	# LAB_FREEZE) have their tests run here too, so they are part of the full suite
	for d in docs/evidence/*/tools; do
	  [ -d "$$d" ] || continue
	  python3 -I tests/host/run.py "$$d" "host-test ($$d)"
	done

# T-05 (ruling R78, Q78-4): the hero page's own script, run under nodejs by tests/hero. Not part of host-test, which
# stays Python-only. A missing nodejs is a FAIL here, never a skip: the page's script was not run.
hero-test:
	@$(CALLER_CHECK)
	node=$$(command -v nodejs || command -v node || true)
	if [ -z "$$node" ]; then echo "hero-test: FAIL, nodejs not found (the page's script was not run)"; exit 1; fi
	echo "hero-test: nodejs $$("$$node" --version)"
	HERO_NODE="$$node" python3 -I tests/host/run.py tests/hero hero-test

# T-01b scope 7 (lead note L4): A5 and A6 write their reports under build/ (ignored), never into a tracked file, so
# running a check can't change what A5 checks. The owner copies an outside-sandbox result into the card's evidence
# folder by hand.
a5-check:
	@$(CALLER_CHECK)
	mkdir -p $(BUILD)/a5
	echo "report: $(BUILD)/a5/a5.txt (not tracked; copy it into the card's evidence folder by hand)"
	host/a5-check.sh 2>&1 | tee $(BUILD)/a5/a5.txt

a6-check:
	@$(CALLER_CHECK)
	$(CARD_CHECK)
	mkdir -p $(BUILD)/a6
	echo "report: $(BUILD)/a6/a6.txt (not tracked; copy it into the card's evidence folder by hand)"
	python3 -I host/a6_check.py $(RUNS_DIR) 2>&1 | tee $(BUILD)/a6/a6.txt

clean:
	@$(CALLER_CHECK)
	rm -rf $(BUILD)
