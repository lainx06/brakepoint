"""mutant_try.py (T-07b M3, R346): each M3 check that the red run cannot show failing (it passes on HEAD's code, or HEAD
has no code for it) is shown failing on a one-change copy of the working tree. Each mutant names, before it runs, the
test that must fail (R300's form: a pass condition names its runs first; the T-04c lesson: a mutant counts only if its
named test runs and fails).
  M1  Makefile: HAM's sdp-target step for every profile, not lab and matrix only -> HI5 (sim/hello need no HAM file)
  M2  build_tools.py: the shared-library rule off (libham.so.2 judged as a program) -> HI1 (the lab image is refused)
  M3  build_tools.py: sdp-target's descriptor lookup skipped (every file taken as listed) -> HI2
Each copy is the working tree's files that git tracks or would track (build/ stays out), in build/t07b/m3/mutants/<id>
(emptied first); the test runs alone under env -i (PATH=/usr/bin:/bin, HOME, LANG, the caller's TMPDIR if set), stdin
/dev/null, with a timeout. Prints one line per mutant and overall=all-caught or some-missed; the home folder is ~.
Usage (repository root): python3 -I docs/evidence/T-07b/m3/mutant_try.py"""
import os
import shutil
import subprocess
import sys

MUTANTS = (
    ("M1", "Makefile",
     "\tif [ \"$(PROFILE)\" = lab ] || [ \"$(PROFILE)\" = matrix ]; then\n"
     "\t  $(BUILD_PY) sdp-target ham hamctrl libham.so.2 > $(BUILD)/image-ham.txt\n",
     "\tif true; then\n"
     "\t  $(BUILD_PY) sdp-target ham hamctrl libham.so.2 > $(BUILD)/image-ham.txt\n",
     "test_t07b_image.HamImageTest.test_hi5_other_profiles_stage_no_ham_and_need_none"),
    ("M2", "host/build_tools.py",
     "    why = elf_problem(data, library=library)\n",
     "    why = elf_problem(data)\n",
     "test_t07b_image.HamImageTest.test_hi1_the_files_are_staged_checked_and_hashed"),
    ("M3", "host/build_tools.py",
     "    found = [(p, v) for p, v, d in descriptors(base).get(rel, []) if d == sha512]\n",
     "    found = [(\"unchecked\", \"0\")]\n",
     "test_t07b_image.HamImageTest.test_hi2_a_file_the_descriptor_does_not_list_is_refused"),
)


def tilde(text):
    h = os.environ.get("HOME", "")
    return text.replace(h, "~") if h and h != "/" else text


def main():
    if not os.path.isfile("docs/tasks/T-07b.md"):
        sys.exit("mutant_try: run me from the repository root")
    files = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], check=True,
                           capture_output=True, timeout=60).stdout.decode().split("\0")
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ["HOME"], "LANG": "C.UTF-8"}
    if os.environ.get("TMPDIR"):
        env["TMPDIR"] = os.environ["TMPDIR"]
    missed = 0
    for mid, rel, old, new, test in MUTANTS:
        root = os.path.join("build", "t07b", "m3", "mutants", mid)
        shutil.rmtree(root, ignore_errors=True)
        for f in files:
            if f and os.path.isfile(f):
                os.makedirs(os.path.join(root, os.path.dirname(f)), exist_ok=True)
                shutil.copy2(f, os.path.join(root, f))
        p = os.path.join(root, rel)
        with open(p, encoding="utf-8") as fh:
            text = fh.read()
        if text.count(old) != 1:
            print("mutant_try: %s anchor in %s occurs %d times (1 needed): NOT RUN" % (mid, rel, text.count(old)))
            missed += 1
            continue
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text.replace(old, new))
        r = subprocess.run([sys.executable, "-B", "-W", "ignore::ResourceWarning", "-m", "unittest", "-v", test],
                           cwd=os.path.join(root, "tests", "host"), env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=900)
        out = tilde(r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace"))
        with open(os.path.join("build", "t07b", "m3", "mutants", mid + ".txt"), "w", encoding="utf-8") as fh:
            fh.write(out)
        ran = ("Ran 1 test" in out)
        caught = r.returncode != 0 and ran and ("FAIL: " + test.split(".")[-1]) in out
        missed += 0 if caught else 1
        first = next((l for l in out.split("\n") if l.startswith("AssertionError")), "")
        print("mutant_try: %s %s: %s %s exit=%d %s" % (mid, rel, test.split(".")[-1], "CAUGHT" if caught else "MISSED",
                                                     r.returncode, first[:160]))
    print("mutant_try: overall=%s" % ("all-caught" if missed == 0 else "some-missed"))
    return 0 if missed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
