#!/usr/bin/env python3
"""throwaway, not product code (T-11b, R381 item 1; NEXT 106 item 2): what each reader prints for every committed
.scn file that holds an allowance key, and which committed contract-5 files without one simd takes: the lines
tests/host/test_t11b_grammar.py's G3 names (ALLOWANCE_FILES, V5_FILES) and test_t11b_unchanged.py's A7 leaves out
(LEFT_OUT). It drives the readers through test_t11b_grammar's own helpers (setUpModule builds simd's and the runner's
host drivers from today's sources and from BEFORE's; run() prints a driver's first line) and the model's
scenario_check, over `git ls-files '*.scn'` (git's index). stdlib only; no network; writes only in the --tmp folder.
Usage (repository root):
  python3 -I -B docs/evidence/T-11b/r381/probe.py --tmp DIR      (DIR: a folder outside the repository; made if missing)
Prints, per allowance file, each reader's line (old-simd, old-runner, simd, runner, model), then the contract-5 files
without an allowance key that simd takes, with their count; last line probe=done.
"""

import os
import re
import subprocess
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))


def main(argv):
    if len(argv) != 2 or argv[0] != "--tmp" or not os.path.isabs(argv[1]) or \
            os.path.realpath(argv[1]).startswith(REPO + os.sep):
        print("usage: probe.py --tmp DIR (an absolute folder outside the repository)")
        return 2
    os.makedirs(argv[1], exist_ok=True)
    tempfile.tempdir = argv[1]
    sys.path.insert(0, os.path.join(REPO, "tests", "host"))
    import sim_model as M                 # noqa: E402
    import test_t11b_grammar as G         # noqa: E402
    G.setUpModule()
    try:
        files = subprocess.run(["git", "-C", REPO, "ls-files", "*.scn"], capture_output=True, text=True,
                               timeout=60).stdout.split()
        keys = G.doc_keys()
        v5 = []
        print("committed .scn files (git ls-files): %d" % len(files))
        for path in files:
            with open(os.path.join(REPO, path), "rb") as f:
                data = f.read()
            text = data.decode("utf-8", "replace")
            if any(re.search(r"^%s=" % k, text, re.M) for k in keys):
                print("allowance %s" % path)
                for who in ("old-simd", "old-runner", "simd", "runner"):
                    print("  %-10s %r" % (who, G.run(who, data)))
                print("  %-10s %r" % ("model", M.scenario_check(text)))
                continue
            sim = G.run("simd", data)
            if sim.startswith("OK") and " contract_version=5 " in sim:
                v5.append(path)
        print("contract-5 files without an allowance key that simd takes: %d" % len(v5))
        for p in v5:
            print("  %s" % p)
    finally:
        G.tearDownModule()
    print("probe=done")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
