#!/usr/bin/env python3
"""T-12b step 15 (plan section 6, the "T-12's and T-12b's tests" row): the working paths in the T-12 and T-12b test
files become the swapped ones. Run on a scratch clone after swap.sh (never on the tree):

    python3 -I -B test_paths.py CLONE

Each file tests/host/test_t12*.py of CLONE has these exact texts replaced, in this order, everywhere:
    checker-rules-v8.md -> checker-rules.md      a6_forms8.py -> a6_check.py      evidence8.py -> evidence.py
    .evidence8.         -> .evidence.            "checker8"   -> "checker"        checker8/    -> checker/
Nothing else is changed by this script (the name CHECKER8 and the word checker8 in sentences and test names stay).
It prints one line per file with the number of replacements of each text, and the total.
"""
import glob
import os
import sys

SUBS = (("checker-rules-v8.md", "checker-rules.md"), ("a6_forms8.py", "a6_check.py"), ("evidence8.py", "evidence.py"),
        (".evidence8.", ".evidence."), ('"checker8"', '"checker"'), ("checker8/", "checker/"))


def main(argv):
    clone = argv[0]
    if not os.path.isfile(os.path.join(clone, ".git", "objects", "info", "alternates")):
        print("test_paths: %s is not a git clone --shared" % clone)
        return 1
    total = 0
    for path in sorted(glob.glob(os.path.join(clone, "tests", "host", "test_t12*.py"))):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        counts = []
        for old, new in SUBS:
            counts.append(text.count(old))
            text = text.replace(old, new)
        if sum(counts):
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        total += sum(counts)
        print("%s %s" % (os.path.basename(path), " ".join(str(c) for c in counts)))
    print("test_paths: %d replacements" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
