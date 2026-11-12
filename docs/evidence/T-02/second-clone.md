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

## Green: with the path map
After the L2 patch commit: R34 runs 21 and 22.
