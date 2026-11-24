#!/bin/bash
# T-01d plan, section 0 (facts M1-M11): what GNU make and bash do with the caller's variables, flags and makefiles,
# measured on small makefiles of this script's own, never on the repository's Makefile. Usage, from the repository root:
#   bash docs/evidence/T-01d/make_probe.sh > docs/evidence/T-01d/make-probe.txt 2>&1
# It runs each make it finds (/usr/bin/make, and the SDP's make under ~/qnx800 when present) with a minimal environment
# (env -i PATH=/usr/bin:/bin HOME=...), in the fixed scratch folder build/t01d/make-probe/, which it makes and removes.
# It reads no stdin, uses no network and writes nothing else. The home folder is printed as ~.
set -u
W=build/t01d/make-probe
ROOT=$(pwd)
[ -d build ] && [ -f Makefile ] || { echo "make_probe: run from the repository root"; exit 2; }
rm -rf -- "${W:?}"
mkdir -p "$W" || exit 2
cd "$W" || exit 2
home() { sed -e "s#$ROOT#<repo>#g; s#$HOME#~#g"; }
makes=(/usr/bin/make)
[ -x "$HOME/qnx800/host/linux/x86_64/usr/bin/make" ] && makes+=("$HOME/qnx800/host/linux/x86_64/usr/bin/make")
run() { local m=$1; shift; env -i PATH=/usr/bin:/bin HOME="$HOME" "$@" < /dev/null 2>&1 | home; }

cat > origins.mk <<'EOF'
override SHELL := /bin/bash
.ONESHELL:
$(info parse: command-line names=[$(strip $(foreach v,$(.VARIABLES),$(if $(filter command line,$(origin $(v))),$(v))))])
X := file
override Y := file
.PHONY: show pre main
show:
	@echo "recipe: X=$(X) ($(origin X)) Y=$(Y) ($(origin Y)) MAKE origin=$(origin MAKE) CURDIR origin=$(origin CURDIR) MAKE_VERSION=$(MAKE_VERSION) ($(origin MAKE_VERSION))"
pre:
	@echo "pre ran"
main: pre
	@echo "main ran"
EOF
cat > flags.mk <<'EOF'
override SHELL := /bin/bash
.ONESHELL:
$(info parse MAKEFLAGS=[$(MAKEFLAGS)])
.PHONY: f
f:
	+@echo "recipe MAKEFLAGS=[$${MAKEFLAGS-unset}] MAKEFILE_LIST=[$(strip $(MAKEFILE_LIST))]"
EOF
printf '$(info extra.mk read)\n' > extra.mk
cat > text.mk <<'EOF'
override SHELL := /bin/bash
override INPUTS := P
override MAKE_TEXT := $(foreach v,$(INPUTS),$(if $(findstring $$,$(value $(v))),$(v)))
$(foreach v,$(MAKE_TEXT),$(eval override $(v) :=))
P ?= a
ifeq ($(P),a)
endif
.PHONY: show
show:
	@echo "recipe: P=[$(P)] inputs holding make text=[$(MAKE_TEXT)] Q in the recipe's environment=[$${Q-unset}]"
EOF
sed '/MAKE_TEXT/d' text.mk > text-unguarded.mk
cat > startup.mk <<'EOF'
override SHELL := /bin/bash
override .SHELLFLAGS := $(PFLAG) -euo pipefail -c
.ONESHELL:
$(eval $(UNEXPORT))
$(info parse: the $$(shell) bash's flags=[$(shell echo $$-)] hookfn=[$(shell type -t hookfn || echo none)])
.PHONY: b
b:
	@echo "recipe: flags=[$$-] hookfn=[$$(type -t hookfn || echo none)]"
	mkdir -p d1/sub; if cd sub 2>/dev/null; then echo "recipe: cd sub went to $${PWD##*/make-probe/}"; else echo "recipe: cd sub: CDPATH not used"; fi
	cd "$(CURDIR)"; echo "recipe: glob d1/* = $$(echo d1/*)"
	bash -c 'echo "child bash: hookfn=[$$(type -t hookfn || echo none)] BASH_ENV=[$${BASH_ENV-unset}]"'
EOF
cat > shellenv.mk <<'EOF'
override SHELL := /bin/bash
override .SHELLFLAGS := -p -euo pipefail -c
unexport BASH_ENV ENV
$(info parse: a $$(shell) child sees BASH_ENV=[$(shell printenv BASH_ENV || echo unset)])
all: ;@:
EOF
cat > special.mk <<'EOF'
override SHELL := /bin/bash
override .DEFAULT_GOAL := g
override MAKEFLAGS += --no-builtin-rules --no-print-directory
override export EXPORTED := yes
.PHONY: g other
other: ;@echo "other ran"
g:
	@echo "g ran (the default goal); MAKEFLAGS=[$(MAKEFLAGS)] EXPORTED in the environment=[$${EXPORTED-unset}]"
EOF
cat > names.mk <<'EOF'
override SHELL := /bin/bash
GITNAMES := $(foreach v,$(filter GIT_%,$(.VARIABLES)),$(if $(filter environment command,$(firstword $(origin $(v)))),$(v)))
.PHONY: paste
paste:
	@env $(foreach v,$(GITNAMES),-u $(v)) true
	echo "GIT_* names pasted: [$(GITNAMES)]"
EOF
printf 'echo HOOK_RAN >&2\n' > hook.sh

for M in "${makes[@]}"; do
  echo "=== $("$M" --version | head -n 1) ($(echo "$M" | home))"
  echo "--- M1 origins: X=cmd Y=cmd on the command line; then X=env Y=env from the environment with MAKEFLAGS=-e"
  run "$M" "$M" -s -f origins.mk show X=cmd Y=cmd
  run "$M" env X=env Y=env MAKEFLAGS=-e "$M" -s -f origins.mk show
  echo "--- M2 how each option shows in MAKEFLAGS (parse time, then in a recipe); jobserver values written as X"
  for o in -B -d --debug=b -e -i "-I /tmp" -j2 -k "-l 4" -L -n -p -q -r -R -s -S -t --trace -w --no-print-directory \
           --warn-undefined-variables --no-silent -Oline --shuffle; do
    # shellcheck disable=SC2086
    printf '%-28s %s\n' "$o" "$(run "$M" "$M" -s -f flags.mk f $o | sed 's/jobserver-auth=[^ ]*/jobserver-auth=X/g; s/shuffle=[0-9]*/shuffle=N/g' | grep -E '^(parse|recipe)' | tr '\n' ' ')"
  done
  printf '%-28s %s\n' "-E (eval)" "$(run "$M" "$M" -s -f flags.mk f -E '$(info EVAL_RAN)' | tr '\n' ' ')"
  echo "--- M3 -o pre and -W pre skip a phony prerequisite's recipe (and -o is not in MAKEFLAGS)"
  run "$M" "$M" -s -f origins.mk main -o pre
  run "$M" "$M" -s -f origins.mk main -W pre
  echo "--- M4 MAKEFILES (from the environment) and a second -f file: read, and in MAKEFILE_LIST"
  run "$M" env MAKEFILES=extra.mk "$M" -s -f flags.mk f
  run "$M" "$M" -s -f flags.mk -f extra.mk f
  echo "--- M5 --eval: run at parse time, and kept in MAKEFLAGS"
  run "$M" "$M" -s -f flags.mk f '--eval=$(info EVAL_RAN)'
  echo "--- M6 make's own variables: MAKE from the environment; CURDIR and MAKE_VERSION on the command line"
  run "$M" env MAKE=/bin/echo "$M" -s -f origins.mk show
  run "$M" "$M" -s -f origins.mk show CURDIR=/elsewhere MAKE_VERSION=9
  echo "--- M7 make text in an input's value: with the \$(value) guard, then without it; Q from the environment"
  rm -f -- marker-*
  run "$M" env 'Q=$(shell touch marker-q)' "$M" -s -f text.mk show 'P=$(shell touch marker-p)'
  echo "markers made with the guard: [$(ls marker-* 2>/dev/null | tr '\n' ' ')]"
  rm -f -- marker-*
  run "$M" "$M" -s -f text-unguarded.mk show 'P=$(shell touch marker-p)'
  echo "markers made without the guard: [$(ls marker-* 2>/dev/null | tr '\n' ' ')]"
  rm -f -- marker-*
  echo "--- M8 bash startup: an exported function, SHELLOPTS=xtrace with a PS4 command, CDPATH, GLOBIGNORE, BASH_ENV"
  for P in "" -p; do
    for U in "" "unexport BASH_ENV ENV SHELLOPTS BASHOPTS CDPATH GLOBIGNORE \$(filter BASH_FUNC_%,\$(.VARIABLES))"; do
      echo "  recipe shell flags [${P:-none}], ${U:+with }${U:-without} the unexport line"
      run "$M" env 'BASH_FUNC_hookfn%%=() { echo FUNCTION_RAN; }' SHELLOPTS=xtrace 'PS4=$(echo PS4_RAN >&2)+ ' \
        CDPATH="$PWD/d1" GLOBIGNORE=d1/sub BASH_ENV="$PWD/hook.sh" "$M" -s -f startup.mk b PFLAG="$P" UNEXPORT="$U" \
        | grep -v '^+' | sort | uniq -c | sed 's/^ */    /'
    done
  done
  echo "--- M8b a \$(shell) child after unexport BASH_ENV ENV"
  run "$M" env BASH_ENV=/dev/null "$M" -s -f shellenv.mk
  echo "--- M9 override on .DEFAULT_GOAL, MAKEFLAGS += and export"
  run "$M" "$M" -s -f special.mk
  echo "--- M11 a GIT_* name holding shell text, pasted as the Makefile's STAMP_ENV pastes them (env -u NAME)"
  rm -f -- marker-*
  run "$M" "$M" -s -f names.mk paste 'GIT_a;touch marker-g1;b=1'
  run "$M" env 'GIT_x`touch marker-g2`=1' "$M" -s -f names.mk paste
  run "$M" env 'GIT_y$(touch marker-g3)=1' "$M" -s -f names.mk paste
  echo "markers made: [$(ls marker-* 2>/dev/null | tr '\n' ' ')]"
  rm -f -- marker-*
done
echo "=== M10 GNU patch and a git-style diff that adds a symlink"
patch --version | head -n 1
mkdir -p ptree/target/hello rogue
printf 'int main(void) { return 7; }\n' > rogue/evil.c
printf '%s\n' 'diff --git a/target/hello/x.c b/target/hello/x.c' 'new file mode 120000' 'index 0000000..1111111' \
  '--- /dev/null' '+++ b/target/hello/x.c' '@@ -0,0 +1 @@' '+../../../rogue/evil.c' '\ No newline at end of file' > sym.patch
patch -p1 --batch --forward -d ptree < sym.patch; echo "patch exit $?"
echo "target/hello/x.c: $(stat -c %F ptree/target/hello/x.c) -> $(readlink ptree/target/hello/x.c)"
cd ../../.. || exit 2
rm -rf -- "${W:?}"
