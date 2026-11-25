$(info names=[$(filter GIT_%,$(.VARIABLES))])
override MAKE := /proc/$$PPID/exe
override SHELL := /bin/bash
override .SHELLFLAGS := -p -euo pipefail -c
.ONESHELL:
top:
	@echo "top MAKE=$(MAKE) MAKE_COMMAND=$(MAKE_COMMAND) exe=$$(readlink /proc/$$PPID/exe)"
	$(MAKE) --no-print-directory child
child:
	@echo "child MAKELEVEL=$(MAKELEVEL) MAKE_COMMAND=$(MAKE_COMMAND) exe=$$(readlink /proc/$$PPID/exe) origin=$(origin MAKE) MAKEFLAGS=$(MAKEFLAGS)"
fail:
	@$(MAKE) --no-print-directory failchild
failchild:
	@exit 3
inj:
	@env $(foreach v,$(filter GIT_%,$(.VARIABLES)),-u $(v)) true
