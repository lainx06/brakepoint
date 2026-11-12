# T-02 L2: the same binaries from two build paths (card scope 9, plan section 6.1)

Each build is `make target`, which is a clean build (it removes `build/target` and `build/mutants` first). Each ran
outside the sandbox as one approved command, wrapped as `timeout --kill-after=30 1500 make ... >
build/console/<name>.txt 2>&1`. The second clone was made in the sandbox with `git clone -q --no-hardlinks .
build/clone2` (local, no network) at the same commit as the first build. Free disk and memory before each run, the
console output (`$HOME` replaced by `~`) and both hash lists are in `second-clone/`. The comparison is
`second-clone/compare.sh A B`: it first checks that both folders exist, list the same names and hold no empty file,
then compares every file's SHA-256 (exit 0 only if every file is identical).

## Red: without the path map (R34 runs 1 and 2, commit `10d904f`)
| Run | Command | Build stamp | Output |
|---|---|---|---|
| 1 | `make target` | `git_commit=10d904f`, modified 0, untracked 0, `src_blob_mismatches=0` (37 files) | 14 programs, rc 0 (`r01-target.txt`) |
| 2 | `make -C build/clone2 target` | the same | 14 programs, rc 0 (`r02-clone2-target.txt`) |

`red-compare.txt`: the same 14 names on both sides, no empty file; **14 of 14 differ** (`files=14 same=0
differ=14`, rc 1). Every file of run 2 is 8 to 16 bytes larger; its build path is 13 characters longer.

Where the difference comes from (sandbox, after the runs, on `simd`): each binary holds its own build directory once
(`strings -a <bin> | grep -cx <dir>` is 1 for `<repo>` in run 1's and for `<repo>/build/clone2` in run 2's), and the
GNU build IDs differ (`ntox86_64-readelf -n`: `418744f3215cc256c7089c6438826b7c` and
`78075675f4f42249c00fd94d711c0145`). Copies stripped with `ntox86_64-objcopy --strip-debug` still differ, in 16 bytes
(`cmp -l | wc -l`), the size of the build ID. This is T-01 lesson M4.

Result: **red as expected**: without `-ffile-prefix-map` the two builds differ (R34's stop condition "run 2 is NOT
red" did not occur).

Both builds are also the first `qcc -Werror` builds of `simd`, `sim_test`, `sim_client` and `prio_break` (rc 0).

## Green: with the path map (R34 runs 21 and 22, commit `2eaa949`)
`2eaa949` applies the reviewed `l2-prefix-map.patch` and nothing else (`apply-check.txt`: the commit's Makefile equals
the original with the patch applied, `cmp` identical, sha256 `5c5be20a…93299`). Before run 22 the clone was brought to
the same commit in the sandbox: `git -C build/clone2 fetch -q origin && git -C build/clone2 merge -q --ff-only
origin/master` (local; HEAD `2eaa949`, clean, `git diff --quiet 2eaa949 HEAD`).

| Run | Command | Build stamp | Output |
|---|---|---|---|
| 21 | `make target` | `git_commit=2eaa949`, modified 0, untracked 0, `src_blob_mismatches=0` (37 files) | 14 programs, rc 0 (`r21-target.txt`) |
| 22 | `make -C build/clone2 target` | the same | 14 programs, rc 0 (`r22-clone2-target.txt`) |

`green-compare.txt`: the same 14 names on both sides, no empty file; **14 of 14 identical** (`files=14 same=14
differ=0`, rc 0). Every file is 16 to 24 bytes smaller than at `10d904f` (for example `simd` 127080 bytes against
127096 in run 1), and the two sides now have the same size.

Checked in the sandbox after the runs, on `simd`: neither build holds the checkout's absolute path any more
(`strings -a <bin> | grep -c <repo>` is 0), and both have the same GNU build ID `2f4ff22e12869411165f72b95e06860a`.
The binaries the acceptance runs deployed are these bytes: `simd`, `sim_test`, `sim_client` and `prio_break` from run 21
each match a hash in `runs/sim-20261112T153241Z/deploy-manifest.txt`, and `hello` (`69acb4522b21…`) matches the boot
test's dump in `runs/boot-test-20261112T153808Z`.

Result: **green**: with `-ffile-prefix-map=$(CURDIR)=.` the two builds are byte-identical (R34's stop condition "runs
21/22 differ" did not occur). This also settles review.md's UNVERIFIED item on `qcc`: it passes the flag on to gcc,
since with it the checkout's path is gone from the binaries and the two builds are identical. All 18 T-02 run manifests
record `qcc_flags=... -ffile-prefix-map=<repo>=.` (the placeholder, no absolute path).
