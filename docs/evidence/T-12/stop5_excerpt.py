#!/usr/bin/env python3
"""throwaway, not product code (T-12 stop 5, NEXT 109 item 4): the excerpt of the step-5 suite's host record that
stop-5.md quotes. The record (build/t12/suite-step5-host.txt, not committed: its traceback holds one absolute path)
is named by its sha256; the excerpt keeps the failing test's result line and its failure block up to unittest's
FAILED line, with the home folder replaced, as data, by <home>. Then it compares G3-v5's two lists (from the
assertion's own text) with the scenario files of step 5's hash list (stop-5/step5-files.sha256) and writes
stop-5/g3-lists.txt. stdlib only; reads the record and the hash list, writes the two files.
Usage (repository root): python3 -I -B docs/evidence/T-12/stop5_excerpt.py
"""
import ast
import hashlib
import os
import re

SRC = "build/t12/suite-step5-host.txt"
OUT = "docs/evidence/T-12/stop-5/suite-step5-host-excerpt.txt"
LISTS = "docs/evidence/T-12/stop-5/g3-lists.txt"
HASHES = "docs/evidence/T-12/stop-5/step5-files.sha256"
TEST = "test_g3_committed_files_as_before (test_t11b_grammar.TestCommitted.test_g3_committed_files_as_before)"

with open(__file__, "rb") as f:
    me = hashlib.sha256(f.read()).hexdigest()
with open(SRC, "rb") as f:
    data = f.read()
lines = data.decode("utf-8").split("\n")
res = [i for i, line in enumerate(lines) if line.startswith(TEST + " ... ")]
fail = lines.index("FAIL: " + TEST)
end = next(i for i in range(fail, len(lines)) if lines[i].startswith("FAILED ("))
out = ["# T-12 stop 5: excerpt of %s (not committed: it holds one absolute path)" % SRC,
       "# record sha256 %s" % hashlib.sha256(data).hexdigest(),
       "# lines %s and %d-%d of %d; the home folder written <home>" % (
           ",".join(str(i + 1) for i in res), fail + 1, end + 1, len(lines)),
       "# by docs/evidence/T-12/stop5_excerpt.py, sha256 %s" % me]
out += [lines[i] for i in res] + [""] + lines[fail:end + 1]
text = "\n".join(out) + "\n"
text = text.replace(os.environ["HOME"], "<home>") if os.environ.get("HOME") else text
with open(OUT, "w", encoding="utf-8") as f:
    f.write(text)
print("excerpt lines %d" % (len(out)))

m = re.search(r"G3-v5: the committed contract-5 files without an allowance key taken: (\d+) (\[.*?\]), R381 names "
              r"(\d+) (\[.*?\])$", text, re.M)
taken, named = ast.literal_eval(m.group(2)), ast.literal_eval(m.group(4))
with open(HASHES, encoding="utf-8") as f:
    step5 = sorted(line.split("  ", 1)[1].rstrip("\n") for line in f if line.rstrip("\n").endswith(".scn"))
extra = sorted(set(taken) - set(named))
rep = ["# T-12 stop 5: G3-v5's lists (from the excerpt's assertion) against step 5's scenario files (%s)" % HASHES,
       "# by docs/evidence/T-12/stop5_excerpt.py, sha256 %s" % me,
       "taken (simd takes, contract 5, no allowance key): %s, the message says %s" % (len(taken), m.group(1)),
       "named by R381 (V5_FILES): %s, the message says %s" % (len(named), m.group(3)),
       "named but not taken: %d %s" % (len(set(named) - set(taken)), sorted(set(named) - set(taken))),
       "taken in R381's order first: %s" % ("YES" if taken[:len(named)] == list(named) else "NO"),
       "taken but not named: %d" % len(extra),
       "scenario files in step 5's hash list: %d" % len(step5),
       "taken but not named == step 5's scenario files: %s" % ("YES" if extra == step5 else "NO")]
rep += ["  " + p for p in extra]
with open(LISTS, "w", encoding="utf-8") as f:
    f.write("\n".join(rep) + "\n")
print("lists written")
