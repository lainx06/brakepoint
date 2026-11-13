# Crash-Test Lab (working name): Makefile (T-01, T-01b, T-02, T-03a).
#
# Ruling R1 (extended by R32 Q14): the targets below that need the QNX toolchain or QEMU run OUTSIDE the sandbox,
# one approved prompt each:   target  image  deploy PROFILE=...  boot-test  features  sim [MUTANT=mN]  trace  secpol
#                             lab [MUTANT=mN] (T-03a)
#                             qemu   (and `make -C build/clone2 target` for the second-clone check)
# These run inside the sandbox:   help  check-prereqs  host-test  a5-check  a6-check  clean
# T-02 retired target-test and the tests profile (R32 Q7): sim_motor is no longer built (R31b); simd and sim_test
# replace it.
#
# No recipe runs a network command. QEMU always runs with -nic none (see host/qemu-run.sh).
# No recipe reads ~/.qnx (qcc reads its own license; nothing here touches that folder).
# Every build is a clean build: build/target/ and build/image/ are removed first.

SHELL       := /bin/bash
.SHELLFLAGS := -euo pipefail -c
.ONESHELL:
.DELETE_ON_ERROR:
.DEFAULT_GOAL := help
MAKEFLAGS   += --no-builtin-rules --no-print-directory

BUILD     := build
BIN       := $(BUILD)/target/x86_64
# R20: written by `make target` beside (not inside) the binaries; `make image` copies it into the manifest.
STAMP     := $(BUILD)/target/build-stamp.txt
IMAGE_DIR := $(BUILD)/image
STAGE     := $(IMAGE_DIR)/stage
MANIFEST  := $(BUILD)/deploy-manifest.txt
# T-02 (card scope 9, R32 Q8/Q9): the lab's locks live in locks/, independent of any card. locks/card names the
# current card (the lead changes it in each card commit); new run evidence goes to that card's folder. Neither is
# settable from the command line; host/qemu-run.sh checks both again.
LOCKS     := locks
override CARD := $(shell cat $(LOCKS)/card 2>/dev/null)
override RUNS_DIR := docs/evidence/$(CARD)/runs

PROFILES  := none hello features sim lab trace secpol
PROFILE   ?= none
# Mutants (R13, R16; T-02 scope 8; m14 from R36, m15 from R39): m1-m15, each docs/evidence/T-02/mutants/mN.patch
# against simd's sources. The T-01/T-01b patches (against target/motor/sim_motor.c, no longer built) stand at their
# commits. T-03a (card scope 7): the lab mutants m16-m21, each docs/evidence/T-03a/mutants/mN.patch against simd's
# sources or the runner. `make sim` takes m1-m15; `make lab` takes m1 (R35: the lab notices a broken lease) and m16-m21.
MUTANTS   := m1 m2 m3 m4 m5 m6 m7 m8 m9 m10 m11 m12 m13 m14 m15 m16 m17 m18 m19 m20 m21
SIM_MUTANTS := m1 m2 m3 m4 m5 m6 m7 m8 m9 m10 m11 m12 m13 m14 m15
LAB_MUTANTS := m1 m16 m17 m18 m19 m20 m21
T03A_MUTANTS := m16 m17 m18 m19 m20 m21
mutant_patch  = docs/evidence/$(if $(filter $(T03A_MUTANTS),$(1)),T-03a,T-02)/mutants/$(1).patch
MUTANT    ?=
# R24 (replaces R2's KVM): KVM is not available on this machine, so every run uses TCG.
# Not overridable from the command line; host/qemu-run.sh also checks the lock file locks/accel.
override ACCEL := tcg

# The sim and lab profiles' fixtures (scenarios, accept logs, expected values): staged into the image, hashed in the
# manifest and blob-checked against HEAD like autorun.sh.
FIXTURES  := target/tests/fixtures

GROUPS    := hello features sim tests
QCC       := qcc
QCCFLAGS  := -Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror
# L2 (T-02 scope 9): the checkout's absolute path must not reach the binaries, so that a second clone in another folder
# builds identical ones (the second-clone check). -ffile-prefix-map maps it to "." in the debug info and __FILE__.
# The manifest records the flag with the placeholder <repo>: an absolute path there would break the manifest's hash
# cross-check after the $HOME scrub (plan fact F7) and fail A5.
PATHMAP        := -ffile-prefix-map=$(CURDIR)=.
PATHMAP_RECORD := -ffile-prefix-map=<repo>=.

# R8: security policies only in the secpol profile image. M5 pass 1: open (policy generation); later passes: the
# enforcing mode. The value below is QNX's literal mkqnximage option value, kept as-is.
SECPOL_MODE := secure
ifeq ($(PROFILE),secpol)
  SECPOL_ARGS := --secpol=$(SECPOL_MODE) --policy=stage/policy.txt
else
  SECPOL_ARGS := --secpol=no --policy=none
endif
# T-03a: the lab's runner and controllers (target/runner/, target/controllers/)
GROUPS    += runner controllers

MKQNXIMAGE_ARGS := --noprompt --force --type=qemu --arch=x86_64 --ssh-ident=none --graphics=no --cpu=2 --ram=1G \
                   $(SECPOL_ARGS)

RUN := host/qemu-run.sh --mode headless --accel $(ACCEL) --runs-dir $(RUNS_DIR)

# T-01b scope 1 (E-02): every git call names this repository explicitly, and only after host/src_stamp.py
# check-caller-env has refused any variable that redirects git (GIT_DIR, GIT_WORK_TREE, ...; see the script).
GIT      := git -C "$(CURDIR)"
# R42/R43 (Codex round 2): src_stamp.py runs git only with every GIT_* variable removed (it refuses otherwise, and runs
# its own git calls with --no-replace-objects and no system or global config). git-guard first checks this make's
# real environment (src_stamp.py check-caller-env, T-01b scope 1) and prints the names; every src_stamp.py call then
# runs without them: the GIT_* variables from the environment or the command line.
STAMP_GIT_NAMES := $(sort $(foreach v,$(filter GIT_%,$(.VARIABLES)),\
                     $(if $(filter environment command,$(firstword $(origin $(v)))),$(v))))
STAMP_ENV := env $(foreach v,$(STAMP_GIT_NAMES),-u $(v))
STAMP_PY := $(STAMP_ENV) python3 -I host/src_stamp.py

.PHONY: help check-prereqs require-qnx git-guard card-check target image deploy boot-test features sim lab trace \
        secpol qemu host-test a5-check a6-check clean

help:
	@echo "Outside the sandbox (R1): target image deploy PROFILE=<$(PROFILES)> boot-test features sim lab"
	echo "                          trace secpol qemu      (sim takes MUTANT=<$(SIM_MUTANTS)>; lab takes <$(LAB_MUTANTS)>)"
	echo "Inside the sandbox:        check-prereqs host-test a5-check a6-check clean"
	echo "Current card (locks/card): $(CARD); runs go to $(RUNS_DIR)"

# Print-only prerequisite checks. Installs nothing, changes nothing.
check-prereqs:
	@for t in qcc mkqnximage mkifs qemu-system-x86_64 python3 gcc sha256sum; do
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
	@[ -n "$${QNX_HOST:-}" ] && [ -n "$${QNX_TARGET:-}" ] || { echo "Source qnxsdp-env.sh first (QNX_HOST/QNX_TARGET unset)"; exit 1; }
	command -v $(QCC) >/dev/null || { echo "qcc not on PATH"; exit 1; }
	command -v mkqnximage >/dev/null || { echo "mkqnximage not on PATH"; exit 1; }

# T-01b scope 1: refuse git-redirecting variables before any recipe asks git anything.
git-guard:
	@python3 -I host/src_stamp.py check-caller-env
	@$(STAMP_PY) check-env "$(CURDIR)"

# T-02 scope 9: the runs folder comes from locks/card; refuse a missing or malformed card before any run.
card-check:
	@[[ "$(CARD)" =~ ^T-[0-9]{2}[a-z]?$$ ]] || { echo "$(LOCKS)/card must hold one card id like T-02 (found '$(CARD)')"; exit 1; }
	[ -d "docs/evidence/$(CARD)" ] || { echo "no folder docs/evidence/$(CARD) for the card in $(LOCKS)/card"; exit 1; }

# Clean build of every target/<group>/<prog>.c into build/target/x86_64/<prog>.
# MUTANT=mN (R13, R16): build from a copy of a clean target/ with mN's patch applied (see MUTANTS above).
# T-01b scope 1: the stamp records the git blob of every file under the compiled tree (src_stamp.py tree), taken
# before and after compiling; the build is refused if the two differ. For a mutant, the copy must equal HEAD's
# target/ before the patch, and the patch file must equal HEAD's blob.
target: require-qnx git-guard
	@src=target
	rm -rf $(BUILD)/target $(BUILD)/mutants
	mkdir -p $(BIN)
	patch_blob=none
	if [ -n "$(MUTANT)" ]; then
	  case " $(MUTANTS) " in *" $(MUTANT) "*) ;; *) echo "MUTANT must be one of: $(MUTANTS)"; exit 1;; esac
	  patch_file=$(call mutant_patch,$(MUTANT))
	  [ -s "$$patch_file" ] || { echo "missing or empty $$patch_file"; exit 1; }
	  $(GIT) diff --quiet HEAD -- target/ || { echo "target/ has uncommitted changes; mutants need a clean tree (R16)"; exit 1; }
	  [ -z "$$($(GIT) ls-files --others --exclude-standard -- target/)" ] || { echo "untracked files in target/ (R16)"; exit 1; }
	  $(STAMP_PY) staged "$(CURDIR)" "$$patch_file=$$patch_file" > $(BUILD)/target/patch-blob.txt
	  grep -qx 'stage_blob_mismatches=0' $(BUILD)/target/patch-blob.txt \
	    || { echo "$$patch_file differs from HEAD's blob; commit it first (R16)"; exit 1; }
	  patch_blob=$$(awk '$$1 == "stage_blob" {print $$2}' $(BUILD)/target/patch-blob.txt)
	  mkdir -p $(BUILD)/mutants/$(MUTANT)
	  cp -a target $(BUILD)/mutants/$(MUTANT)/target
	  $(STAMP_PY) tree "$(CURDIR)" target/ --dir $(BUILD)/mutants/$(MUTANT)/target > $(BUILD)/target/src-prepatch.txt
	  grep -qx 'src_blob_mismatches=0' $(BUILD)/target/src-prepatch.txt \
	    || { echo "the copy of target/ differs from HEAD before the patch (see $(BUILD)/target/src-prepatch.txt)"; exit 1; }
	  patch -p1 --batch --forward -d $(BUILD)/mutants/$(MUTANT) < "$$patch_file"
	  src=$(BUILD)/mutants/$(MUTANT)/target
	fi
	$(STAMP_PY) tree "$(CURDIR)" target/ --dir "$$src" > $(BUILD)/target/src-before.txt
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
	} > $(STAMP)
	echo "built $$n program(s) from $$src; stamp:"
	grep -v '^src_blob .* ok$$' $(STAMP)

# Rebuild the QNX image from an empty build/image/ for one PROFILE, then write the deploy manifest.
# T-01b scope 1: the files staged from the repo (autorun.sh, post_start.custom, policy.txt) are hashed as staged and
# compared with HEAD's blobs (stage_blob lines and stage_blob_mismatches in the manifest).
image: require-qnx git-guard
	@case " $(PROFILES) " in *" $(PROFILE) "*) ;; *) echo "PROFILE must be one of: $(PROFILES)"; exit 1;; esac
	ls $(BIN)/* >/dev/null 2>&1 || { echo "no binaries in $(BIN); run make target first"; exit 1; }
	[ -s $(STAMP) ] || { echo "missing $(STAMP); run make target first (R20)"; exit 1; }
	[ "$$(sed -n 's/^git_commit=//p' $(STAMP))" = "$$($(GIT) rev-parse HEAD)" ] \
	  || { echo "binaries were built at a different commit than HEAD; run make target again (R20)"; exit 1; }
	for f in target/image/autorun.sh target/image/post_start.custom; do [ -s "$$f" ] || { echo "missing $$f"; exit 1; }; done
	rm -rf $(IMAGE_DIR) $(MANIFEST)
	mkdir -p $(STAGE)/bin $(IMAGE_DIR)/local/snippets
	cp -p $(BIN)/* $(STAGE)/bin/
	if [ "$(PROFILE)" = trace ]; then
	  # R27: the SDP's traceprinter, staged like our binaries (hashed in the manifest, dump-checked on the target).
	  # It needs only libc.so.6 and libgcc_s.so.1, which the image already has.
	  [ -s "$(QNX_TARGET)/x86_64/usr/bin/traceprinter" ] || { echo "missing traceprinter in the SDP target tree"; exit 1; }
	  cp -p "$(QNX_TARGET)/x86_64/usr/bin/traceprinter" $(STAGE)/bin/traceprinter
	fi
	cp -p target/image/autorun.sh $(STAGE)/autorun.sh
	printf '%s\n' "$(PROFILE)" > $(STAGE)/profile
	if [ "$(PROFILE)" = secpol ]; then
	  [ -s target/secpol/policy.txt ] || { echo "missing target/secpol/policy.txt"; exit 1; }
	  cp -p target/secpol/policy.txt $(STAGE)/policy.txt
	fi
	if [ "$(PROFILE)" = sim ] || [ "$(PROFILE)" = lab ]; then
	  # T-02, T-03a: the fixtures sim_test, lab_test and simd read, as plain files (no subfolders)
	  ls $(FIXTURES)/* >/dev/null 2>&1 || { echo "no fixtures in $(FIXTURES)"; exit 1; }
	  mkdir -p $(STAGE)/fixtures
	  for f in $(FIXTURES)/*; do
	    [ -f "$$f" ] && [ ! -L "$$f" ] || { echo "$$f is not a plain file"; exit 1; }
	    cp -p "$$f" $(STAGE)/fixtures/
	  done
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
	  if [ "$(PROFILE)" = sim ] || [ "$(PROFILE)" = lab ]; then
	    echo '[uid=0 gid=0 type=dir dperms=755] crashlab/fixtures'
	    echo '[uid=0 gid=0 type=dir dperms=755] crashlab/out'
	    for f in $(STAGE)/fixtures/*; do
	      n=$$(basename "$$f")
	      echo "[uid=0 gid=0 perms=444] crashlab/fixtures/$$n = stage/fixtures/$$n"
	    done
	  fi
	} > $(IMAGE_DIR)/local/snippets/data_files.custom
	( cd $(IMAGE_DIR) && mkqnximage $(MKQNXIMAGE_ARGS) ) 2>&1 | tee $(BUILD)/mkqnximage.log
	for f in $(IMAGE_DIR)/output/ifs.bin $(IMAGE_DIR)/output/disk-qemu.vmdk; do
	  [ -s "$$f" ] || { echo "image build produced no $$f"; exit 1; }
	done
	# Fix a: the .vmdk is a descriptor; hash the disk data file(s) it names as well.
	extents=$$(cd $(IMAGE_DIR) && python3 -I ../../host/vmdk_extents.py output/disk-qemu.vmdk)
	[ -n "$$extents" ] || { echo "disk descriptor names no data file"; exit 1; }
	staged="stage/autorun.sh=target/image/autorun.sh local/snippets/post_start.custom=target/image/post_start.custom"
	if [ "$(PROFILE)" = secpol ]; then staged="$$staged stage/policy.txt=target/secpol/policy.txt"; fi
	if [ "$(PROFILE)" = sim ] || [ "$(PROFILE)" = lab ]; then
	  for f in $(STAGE)/fixtures/*; do n=$$(basename "$$f"); staged="$$staged stage/fixtures/$$n=$(FIXTURES)/$$n"; done
	fi
	( cd $(IMAGE_DIR) && $(STAMP_ENV) python3 -I ../../host/src_stamp.py staged "$(CURDIR)" $$staged ) > $(BUILD)/stage-blobs.txt
	{
	  echo "profile=$(PROFILE)"
	  cat $(STAMP)
	  echo "qcc_flags=$(QCCFLAGS) $(PATHMAP_RECORD)"
	  echo "mkqnximage_cmd=cd $(IMAGE_DIR) && mkqnximage $(strip $(MKQNXIMAGE_ARGS))"
	  echo "# git blobs of the files staged from the repo (paths relative to $(IMAGE_DIR)/), compared with HEAD"
	  cat $(BUILD)/stage-blobs.txt
	  echo "# sha256, paths relative to $(IMAGE_DIR)/"
	  ( cd $(IMAGE_DIR) && sha256sum stage/bin/* stage/autorun.sh stage/profile $$(ls stage/policy.txt 2>/dev/null) \
	      $$(ls stage/fixtures/* 2>/dev/null) local/snippets/* output/ifs.bin output/disk-qemu.vmdk $$extents )
	} > $(MANIFEST)
	echo "wrote $(MANIFEST)"

deploy:
	@$(MAKE) target
	$(MAKE) image PROFILE=$(PROFILE)

# Headless runs: each deploys its own profile from a clean build, then boots once.
# Timeouts are 2x the KVM-era values for TCG (R24): boot-test 300 -> 600 s; the others 600 -> 1200 s.
boot-test features sim lab trace secpol qemu: card-check

boot-test:
	@[ -z "$(MUTANT)" ] || { echo "MUTANT is only for sim and lab"; exit 1; }
	$(MAKE) deploy PROFILE=hello
	CRASHLAB_MAKE_CMD="make boot-test" $(RUN) --suite boot-test --timeout 600

features:
	@[ -z "$(MUTANT)" ] || { echo "MUTANT is only for sim and lab"; exit 1; }
	$(MAKE) deploy PROFILE=features
	CRASHLAB_MAKE_CMD="make features" $(RUN) --suite features --timeout 1200

# T-02: sim_test (T00-T14, S1-S6) on simd; MUTANT=mN builds simd from a clean copy with mN's patch (R16).
sim:
	@suite=sim$(if $(MUTANT),-$(MUTANT))
	[ -z "$(MUTANT)" ] || case " $(SIM_MUTANTS) " in *" $(MUTANT) "*) ;; *) echo "sim takes MUTANT=<$(SIM_MUTANTS)>"; exit 1;; esac
	$(MAKE) deploy PROFILE=sim MUTANT=$(MUTANT)
	CRASHLAB_MAKE_CMD="make sim$(if $(MUTANT), MUTANT=$(MUTANT))" $(RUN) --suite "$$suite" --timeout 1200

# T-03a: lab_test (C1-C8, L1-L3, D1) runs the runner, simd and the controllers; MUTANT=mN builds from a clean copy with
# mN's patch (R16), mN in LAB_MUTANTS.
lab:
	@suite=lab$(if $(MUTANT),-$(MUTANT))
	[ -z "$(MUTANT)" ] || case " $(LAB_MUTANTS) " in *" $(MUTANT) "*) ;; *) echo "lab takes MUTANT=<$(LAB_MUTANTS)>"; exit 1;; esac
	$(MAKE) deploy PROFILE=lab MUTANT=$(MUTANT)
	CRASHLAB_MAKE_CMD="make lab$(if $(MUTANT), MUTANT=$(MUTANT))" $(RUN) --suite "$$suite" --timeout 1200

trace:
	@[ -z "$(MUTANT)" ] || { echo "MUTANT is only for sim and lab"; exit 1; }
	$(MAKE) deploy PROFILE=trace
	CRASHLAB_MAKE_CMD="make trace" $(RUN) --suite trace --timeout 1200

secpol:
	@[ -z "$(MUTANT)" ] || { echo "MUTANT is only for sim and lab"; exit 1; }
	$(MAKE) deploy PROFILE=secpol
	CRASHLAB_MAKE_CMD="make secpol" $(RUN) --suite secpol --timeout 1200

# Interactive console on the image already built (no rebuild). The owner runs this in their own terminal.
# Leave the console with Ctrl-a x.
qemu:
	@CRASHLAB_MAKE_CMD="make qemu" host/qemu-run.sh --mode interactive --accel $(ACCEL) --runs-dir $(RUNS_DIR) --suite qemu --timeout 3600

# Host-only tests (inside the sandbox). Never runs QNX code.
host-test:
	@mkdir -p $(BUILD)/host
	if [ -e tests/host/contract_layout.c ]; then
	  gcc -std=c11 -Wall -Wextra -Werror -Itarget/include -o $(BUILD)/host/contract_layout tests/host/contract_layout.c
	  $(BUILD)/host/contract_layout
	fi
	python3 -I tests/host/run.py tests/host

# T-01b scope 7 (lead note L4): A5 and A6 write their reports under build/ (ignored), never into a tracked file, so
# running a check can't change what A5 checks. The owner copies an outside-sandbox result into the card's evidence
# folder by hand.
a5-check:
	@mkdir -p $(BUILD)/a5
	echo "report: $(BUILD)/a5/a5.txt (not tracked; copy it into the card's evidence folder by hand)"
	host/a5-check.sh 2>&1 | tee $(BUILD)/a5/a5.txt

a6-check:
	@mkdir -p $(BUILD)/a6
	echo "report: $(BUILD)/a6/a6.txt (not tracked; copy it into the card's evidence folder by hand)"
	python3 -I host/a6_check.py $(RUNS_DIR) 2>&1 | tee $(BUILD)/a6/a6.txt

clean:
	rm -rf $(BUILD)
