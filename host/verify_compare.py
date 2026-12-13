#!/usr/bin/env python3
"""T-04c R152 (plan.md section 3): verify.sh's comparison of one run's verdicts, made again on this computer, with the
committed record of the checker tag, and its check that the run's records name each other. From the swap to
checker-v8 (T-12b R410, R411 item 3) the committed record is the run's folder under docs/verify-v8/, the rules are
K1-K8 and TAG is the freeze's tag.

    verify_compare.py RUN_DIR ROWS NEW_MATRIX_JSON COMMITTED_VERDICT_DIR REPORT_JSON TAG

- The cells decide: each (row, rule) of the new matrix.json, (applies, verdict), must equal the committed one, for
  exactly the listed rows. Byte equality of the two matrix.json files is printed as information only.
- The checker files the new verdicts name (checker_sha256) must be the committed record's, and those must be the
  tag's own blobs (git show TAG:<path>), so the verdicts made here and the committed ones are both TAG's checker.
  The thresholds hash must be the committed record's too.
- The report must name this run folder and these rows, and state this run's serial.log SHA-256 (the trace hash).

It prints one line, `<fields> ... RESULT EQUAL|DIFFERENT`, with each difference named, and exits 0 only when
everything above holds, 1 when anything differs, 2 for bad arguments or unreadable inputs. It writes nothing.
T-04g (R266 R4): every value taken from a file is printed through name() (a JSON string unless plain) and every
verdict word through shown(), so no newline or other control character from evidence reaches the output."""

import hashlib
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import src_stamp  # noqa: E402  (git with no replacement objects and no system or global config, R42/R43)

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), ".."))
RULES = ("K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8")   # T-12b: checker-v8's rules
PLAIN_RE = re.compile(r"^[A-Za-z0-9_.,/=+-]{1,200}$")
WORDS = ("PASS", "FAIL", "INCONCLUSIVE", "does not apply")


def name(s):
    """A value taken from a file (a row, rule, key, path or file name), as printed: as it is when plain, else a JSON
    string, ASCII only, so no newline or other control character gets out (T-04e; T-04g R4 moved it here from
    verify_report.py, which imports it: one definition)."""
    s = str(s)
    return s if PLAIN_RE.match(s) else json.dumps(s, ensure_ascii=True)


def shown(w):
    """A verdict word as printed: one of the checker's four words as it is, anything else through name()."""
    return w if w in WORDS else name(w)


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def cells(d):
    out = {}
    for r in d["rows"]:
        for k, v in r["rules"].items():
            out[(r["row"], k)] = (v["applies"], v["verdict"])
    return out


def word(c):
    """The checker's own rule (checker/report.py cell()): "does not apply" exactly when the verdict is None; a cell it
    could not judge is (None, "INCONCLUSIVE") and stays INCONCLUSIVE (plan.md 12.4)."""
    return "does not apply" if c[1] is None else c[1]


def tag_blob_sha(tag, path):
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO, "show", "%s:%s" % (tag, path)],
                       capture_output=True, env=src_stamp.git_run_env())
    return hashlib.sha256(p.stdout).hexdigest() if p.returncode == 0 else None


def main(argv):
    if len(argv) != 7:
        print(__doc__)
        return 2
    run_dir, rows, new_path, vdir, report_path, tag = argv[1:]
    rows = rows.split(",")
    try:
        new, old, rep = load(new_path), load(os.path.join(vdir, "matrix.json")), load(report_path)
        with open(os.path.join(run_dir, "serial.log"), "rb") as f:
            trace = hashlib.sha256(f.read()).hexdigest()
        with open(new_path, "rb") as f:
            new_bytes = f.read()
        with open(os.path.join(vdir, "matrix.json"), "rb") as f:
            old_bytes = f.read()
    except (OSError, ValueError) as e:
        print("verify: cannot read the inputs (%s)" % name(e))
        return 2
    why = []
    run_id = os.path.basename(os.path.normpath(run_dir))
    for who, d in (("the verdicts made here", new), ("the committed verdicts", old)):
        if d.get("run") != run_id:
            why.append("%s are for run %s" % (who, name(d.get("run"))))
        if [r["row"] for r in d.get("rows", [])] != rows:
            why.append("%s have rows %s, not the listed %s" % (who, ",".join(name(r["row"]) for r in d.get("rows", [])),
                                                               ",".join(name(r) for r in rows)))
    nc, oc = cells(new), cells(old)
    diff = ["%s %s: committed %s, here %s" % (name(r), k, shown(word(oc[(r, k)])) if (r, k) in oc else "none",
                                               shown(word(nc[(r, k)])) if (r, k) in nc else "none")
            for r in rows for k in RULES if nc.get((r, k)) != oc.get((r, k))]
    why += diff
    if new.get("checker_sha256") != old.get("checker_sha256"):
        why.append("the checker files here are not the committed record's (%s)" % ", ".join(
            name(p) for p in sorted(set(new.get("checker_sha256", {})) | set(old.get("checker_sha256", {})))
            if new.get("checker_sha256", {}).get(p) != old.get("checker_sha256", {}).get(p)))
    not_tag = [p for p, h in sorted(old.get("checker_sha256", {}).items()) if tag_blob_sha(tag, p) != h]
    if not old.get("checker_sha256") or not_tag:
        why.append("the committed record's checker files are not %s's (%s)" % (tag, ", ".join(name(p) for p in not_tag)
                                                                                 or "none named"))
    if new.get("thresholds_sha256") != old.get("thresholds_sha256"):
        why.append("the thresholds file here is not the committed record's")
    rr = rep.get("run", {})
    if os.path.normpath(rr.get("folder", "")) != os.path.normpath(os.path.relpath(os.path.realpath(run_dir), REPO)):
        why.append("the report names run folder %s" % name(rr.get("folder")))
    if [p.get("row") for p in rep.get("replay", {}).get("rows", [])] != rows:
        why.append("the report's rows are not the listed rows")
    if rep.get("evidence", {}).get("serial_log_sha256") != trace:
        why.append("serial.log's SHA-256 is not the one the report states")
    n = {"PASS": 0, "FAIL": 0, "INCONCLUSIVE": 0, "does not apply": 0}
    for r in rows:
        for k in RULES:
            if (r, k) in nc:
                w = word(nc[(r, k)])
                n[w] = n.get(w, 0) + 1
    print("rows %d  PASS %d  FAIL %d  INCONCLUSIVE %d  (does not apply %d)  trace sha256 %s  matrix.json bytes %s  "
          "verdicts %s%s" % (len(rows), n["PASS"], n["FAIL"], n["INCONCLUSIVE"], n["does not apply"], trace,
                             "same" if new_bytes == old_bytes else "differ (information only)",
                             "DIFFERENT" if why else "EQUAL", "".join(" [%s]" % w for w in why)))
    return 1 if why else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
