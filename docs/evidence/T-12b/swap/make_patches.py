#!/usr/bin/env python3
"""T-12b step 15 (plan section 6: "one patch per test file whose expected text changes"): writes the swap's patches
from a work clone. The work clone is a scratch `git clone --shared` to which swap.sh was applied (its commit BASE, the
state after swap.sh's moves, merge and the patches then present) and in which the further edits were made by hand
and by the committed edit scripts (test_paths.py, doc_edit.py).

    python3 -I -B make_patches.py WORK BASE OUT

For every path that differs between BASE and WORK's working files (tracked or staged-new; docs/verify-v8/ and
tests/baseline/ left out: those are the owner's baseline step, dryrun.sh's stand-in in a dry run), writes
OUT/<NN>-<name>.diff with GNU `diff -u` and the labels a/<path>, b/<path> (--- /dev/null for a new file), so that
`git apply --index` applies it after swap.sh's earlier steps. NN orders them: 20 the rules document, 30 host/, 40
verify.sh and its planted list, 50 tests and the plant copy script, 60 target/, 70 the README and the guide, 80 a
file of another card's evidence (named `80-other-card-...`, so that the lead can rule on it by itself). A file
whose name is taken by an existing patch of another path is refused. Prints one line per patch.
"""
import os
import subprocess
import sys
import tempfile

LEFT_OUT = ("docs/verify-v8/", "tests/baseline/")


def number(path):
    if path == "docs/checker-rules.md":
        return 20
    if path.startswith("host/"):
        return 30
    if path in ("verify.sh", "docs/verify-planted.txt"):
        return 40
    if path.startswith(("tests/", "docs/evidence/T-12b/")):
        return 50
    if path.startswith("docs/evidence/"):
        return 80           # another card's evidence: one patch, for the lead to rule on (the step's record)
    if path.startswith("target/"):
        return 60
    if path in ("README.md", "docs/controller-guide.md"):
        return 70
    raise SystemExit("make_patches: no place for %s" % path)


def git(work, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    p = subprocess.run(["git", "-C", work] + list(args), capture_output=True, env=env, stdin=subprocess.DEVNULL)
    if p.returncode != 0:
        raise SystemExit("make_patches: git %s: %s" % (args[0], p.stderr.decode()[:200]))
    return p.stdout


def main(argv):
    work, base, out = argv
    names = git(work, "diff", "--name-status", "--no-renames", base, "--").decode().split("\n")
    made = {}
    for line in sorted(n for n in names if n):
        status, path = line.split("\t")
        if path.startswith(LEFT_OUT):
            continue
        if status not in ("M", "A"):
            raise SystemExit("make_patches: %s is %s (only changed and new files are patched)" % (path, status))
        name = "%d-%s.diff" % (number(path), path.replace("docs/evidence/T-12b/", "evidence-").replace(
            "tests/host/", "tests-").replace("target/include/", "target-").replace(
                "docs/evidence/", "other-card-").replace("/", "-"))
        if name in made:
            raise SystemExit("make_patches: %s and %s give the same patch name" % (made[name], path))
        made[name] = path
        with tempfile.TemporaryDirectory() as tmp:
            old = os.path.join(tmp, "old")
            with open(old, "wb") as f:
                f.write(git(work, "show", "%s:%s" % (base, path)) if status == "M" else b"")
            p = subprocess.run(["diff", "-u", "--label", "a/" + path if status == "M" else "/dev/null", "--label",
                                "b/" + path, old if status == "M" else "/dev/null", os.path.join(work, path)],
                               capture_output=True, stdin=subprocess.DEVNULL)
        if p.returncode != 1:
            raise SystemExit("make_patches: diff of %s: exit %d" % (path, p.returncode))
        with open(os.path.join(out, name), "wb") as f:
            f.write(p.stdout)
        print("%s %s %s hunks=%d" % (name, status, path, p.stdout.count(b"\n@@ ")))
    print("make_patches: %d patches" % len(made))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
