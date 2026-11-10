# Crash-Test Lab (working name): T-01 Makefile.
#
# Ruling R1: the targets below that need the QNX toolchain or QEMU run OUTSIDE the sandbox, one approved
# prompt each:   target  image  deploy PROFILE=...  boot-test  features  target-test  trace  secpol  qemu
# These run inside the sandbox:   help  check-prereqs  host-test  a5-check  a6-check  clean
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
EVIDENCE  := docs/evidence/T-01
# T-01b: new run evidence goes to this card's folder (CLAUDE.md); the locks (accel, host-tools.lock) stay in
# $(EVIDENCE) (ruling R28 Q5). Not settable from the command line; host/qemu-run.sh also checks the form.
override RUNS_DIR := docs/evidence/T-01b/runs

PROFILES  := none hello features tests trace secpol
PROFILE   ?= none
# Mutants (R13, R16): m1-m5 from T-01 in docs/evidence/T-01/mutants/, m6-m7 from T-01b scope 6 in
# docs/evidence/T-01b/mutants/. Each patch is read from the folder of the list it is in.
MUTANTS_T01  := m1 m2 m3 m4 m5
MUTANTS_T01B := m6 m7
MUTANTS      := $(MUTANTS_T01) $(MUTANTS_T01B)
mutant_patch  = $(if $(filter $(1),$(MUTANTS_T01B)),docs/evidence/T-01b/mutants,$(EVIDENCE)/mutants)/$(1).patch
MUTANT    ?=
# R24 (replaces R2's KVM): KVM is not available on this machine, so every run of this card uses TCG.
# Not overridable from the command line; host/qemu-run.sh also checks the lock file docs/evidence/T-01/accel.
override ACCEL := tcg

GROUPS    := hello features motor tests
QCC       := qcc
QCCFLAGS  := -Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror

# R8: security policies only in the secpol profile image. M5 pass 1: open (policy generation); later passes: the
# enforcing mode. The value below is QNX's literal mkqnximage option value, kept as-is.
SECPOL_MODE := secure
ifeq ($(PROFILE),secpol)
  SECPOL_ARGS := --secpol=$(SECPOL_MODE) --policy=stage/policy.txt
else
  SECPOL_ARGS := --secpol=no --policy=none
endif
MKQNXIMAGE_ARGS := --noprompt --force --type=qemu --arch=x86_64 --ssh-ident=none --graphics=no --cpu=2 --ram=1G \
                   $(SECPOL_ARGS)

RUN := host/qemu-run.sh --mode headless --accel $(ACCEL) --runs-dir $(RUNS_DIR)

# T-01b scope 1 (E-02): every git call names this repository explicitly, and only after host/src_stamp.py
# check-env has refused any variable that redirects git (GIT_DIR, GIT_WORK_TREE, ...; see the script).
GIT      := git -C "$(CURDIR)"
STAMP_PY := python3 -I host/src_stamp.py

.PHONY: help check-prereqs require-qnx git-guard target image deploy boot-test features target-test trace secpol \
        qemu host-test a5-check a6-check clean

help:
	@echo "Outside the sandbox (R1): target image deploy PROFILE=<$(PROFILES)> boot-test features target-test"
	echo "                          trace secpol qemu      (target-test also takes MUTANT=<$(MUTANTS)>)"
	echo "Inside the sandbox:        check-prereqs host-test a5-check a6-check clean"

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
	@$(STAMP_PY) check-env "$(CURDIR)"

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
	    $(QCC) $(QCCFLAGS) -I"$$src/include" -o "$(BIN)/$$p" "$$c"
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
	( cd $(IMAGE_DIR) && python3 -I ../../host/src_stamp.py staged "$(CURDIR)" $$staged ) > $(BUILD)/stage-blobs.txt
	{
	  echo "profile=$(PROFILE)"
	  cat $(STAMP)
	  echo "qcc_flags=$(QCCFLAGS)"
	  echo "mkqnximage_cmd=cd $(IMAGE_DIR) && mkqnximage $(strip $(MKQNXIMAGE_ARGS))"
	  echo "# git blobs of the files staged from the repo (paths relative to $(IMAGE_DIR)/), compared with HEAD"
	  cat $(BUILD)/stage-blobs.txt
	  echo "# sha256, paths relative to $(IMAGE_DIR)/"
	  ( cd $(IMAGE_DIR) && sha256sum stage/bin/* stage/autorun.sh stage/profile $$(ls stage/policy.txt 2>/dev/null) \
	      local/snippets/* output/ifs.bin output/disk-qemu.vmdk $$extents )
	} > $(MANIFEST)
	echo "wrote $(MANIFEST)"

deploy:
	@$(MAKE) target
	$(MAKE) image PROFILE=$(PROFILE)

# Headless runs: each deploys its own profile from a clean build, then boots once.
# Timeouts are 2x the KVM-era values for TCG (R24): boot-test 300 -> 600 s; the others 600 -> 1200 s.
boot-test:
	@[ -z "$(MUTANT)" ] || { echo "MUTANT is only for target-test"; exit 1; }
	$(MAKE) deploy PROFILE=hello
	CRASHLAB_MAKE_CMD="make boot-test" $(RUN) --suite boot-test --timeout 600

features:
	@[ -z "$(MUTANT)" ] || { echo "MUTANT is only for target-test"; exit 1; }
	$(MAKE) deploy PROFILE=features
	CRASHLAB_MAKE_CMD="make features" $(RUN) --suite features --timeout 1200

target-test:
	@suite=target-test$(if $(MUTANT),-$(MUTANT))
	$(MAKE) deploy PROFILE=tests MUTANT=$(MUTANT)
	CRASHLAB_MAKE_CMD="make target-test$(if $(MUTANT), MUTANT=$(MUTANT))" $(RUN) --suite "$$suite" --timeout 1200

trace:
	@[ -z "$(MUTANT)" ] || { echo "MUTANT is only for target-test"; exit 1; }
	$(MAKE) deploy PROFILE=trace
	CRASHLAB_MAKE_CMD="make trace" $(RUN) --suite trace --timeout 1200

secpol:
	@[ -z "$(MUTANT)" ] || { echo "MUTANT is only for target-test"; exit 1; }
	$(MAKE) deploy PROFILE=secpol
	CRASHLAB_MAKE_CMD="make secpol" $(RUN) --suite secpol --timeout 1200

# Interactive console on the image already built (no rebuild). The owner runs this in their own terminal.
# Leave the console with Ctrl-a x.
qemu:
	@CRASHLAB_MAKE_CMD="make qemu" host/qemu-run.sh --mode interactive --accel $(ACCEL) --runs-dir $(RUNS_DIR) --suite qemu --timeout 3600

# Host-only tests (inside the sandbox). Never runs the step-4 tests.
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
