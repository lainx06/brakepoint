#!/usr/bin/env python3
"""T-01g, R316's added item: is a calibration build's manifest read without a refusal by the evidence reader the
checker side uses? Run on a manifest alone, on the host, with no CHECKER_PATHS file edited: this script only imports
them, by path, read-only.

  env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C python3 -I -B docs/evidence/T-01g/manifest_read.py MANIFEST NAME

The readers it runs (CHECKER_PATHS files, unchanged):
  - host/a6_check.py matrix_manifest_problems(man_text, NAME): the run gate's (rule 9, a6) reading of a matrix run's
    manifest: the matrix_ctl_* lines, the freeze and checker-tag lines and ktrace_rows, and (matrix_record_problems)
    those lines against the run commit's own git objects (git_commit= must be a commit of this repository);
  - checker/evidence_in.py manifest_sha(man_text, "stage/bin/" + NAME) and (..., "stage/bin/simd"): the row gate's
    reading of the controller's and simd's hashes (checker/evidence_in.py read_row compares them with the RUN line).
It does not read a run folder (no serial log, no env.txt): a row gate or a whole a6 run is not tried here. It prints
the manifest's SHA-256, its program lines and stage/bin/ lines, each reader's result, then `manifest_read=PASS` (no
problem, one stage/bin/NAME hash equal to matrix_ctl_bin_sha256, one stage/bin/simd hash) or `manifest_read=FAIL`.
Refused (exit 2) while any GIT_* variable is set (R43): a6's git refuses them."""

import hashlib
import importlib.util
import os
import re
import sys

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))


def load(name, rel):
    sys.path.insert(0, os.path.dirname(os.path.join(ROOT, rel)))
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv):
    if len(argv) != 2:
        print("usage: manifest_read.py MANIFEST NAME")
        return 2
    if any(k.startswith("GIT_") for k in os.environ):
        print("manifest_read: refusing: a GIT_* variable is set (R43)")
        return 2
    path, name = argv
    with open(path, "rb") as f:
        data = f.read()
    text = data.decode("latin-1")
    print("manifest %s: sha256 %s, %d bytes" % (os.path.basename(path), hashlib.sha256(data).hexdigest(), len(data)))
    for l in text.splitlines():
        if l.startswith("program_sha256 ") or re.match(r"^[0-9a-f]{64}  stage/bin/", l) or \
                l.startswith(("git_commit=", "matrix_ctl_name=", "matrix_ctl_bin_sha256=")):
            print("  " + l)
    a6 = load("a6_check_ro", "host/a6_check.py")
    ev = load("evidence_in_ro", "checker/evidence_in.py")
    problems = a6.matrix_manifest_problems(text, name)
    print("a6_check.matrix_manifest_problems(manifest, %r): %d problem(s)" % (name, len(problems)))
    for p in problems:
        print("  " + p)
    ctl, simd = ev.manifest_sha(text, "stage/bin/" + name), ev.manifest_sha(text, "stage/bin/simd")
    kv = dict(l.split("=", 1) for l in text.splitlines() if "=" in l and not l.startswith(("#", " ")))
    n_ctl = len(re.findall(r"(?m)^[0-9a-f]{64}  stage/bin/%s$" % re.escape(name), text))
    print("evidence_in.manifest_sha(manifest, 'stage/bin/%s') = %s (%d line(s)); matrix_ctl_bin_sha256=%s" % (
        name, ctl, n_ctl, kv.get("matrix_ctl_bin_sha256")))
    print("evidence_in.manifest_sha(manifest, 'stage/bin/simd') = %s" % simd)
    ok = not problems and ctl is not None and n_ctl == 1 and ctl == kv.get("matrix_ctl_bin_sha256") and simd is not None
    print("manifest_read=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
