#!/usr/bin/env python3
"""T-04d milestone 1 records for R166, R167 and R198 (plan.md sections 1.2-1.5), on the checkout this runs in.

    records_m1.py OLD_COMMIT        (OLD_COMMIT: this card's start, 88b5dc9: its host/ktrace.py is "before R166")

CHECK lines:
  R166 simd   - target/sim/simd.c compiles and links with the QNX compiler under the lab's flags (ntox86_64-gcc,
                -std=gnu11 -O2 -g -Wall -Wextra -Werror; qcc's license check fails in the sandbox, the compiler it
                drives does not); its mark(), preprocessed, makes the one TraceEvent(_NTO_TRACE_INSERTSUSEREVENT) call;
              - tests/host/test_t04d_r166_marks.py (the core with and without the marks) passes;
  R166 decoder- every committed decoded text (the filtered timelines, and T-05's before-R74 ones) parses into the same
                events with OLD_COMMIT's host/ktrace.py and with this one, and so do the full decodes of T-04c and
                T-05 left under build/ktrace/ (the owner's, not committed; each listed with its SHA-256 if present);
              - `ktrace.py check` on the four committed traced rows writes the committed <row>.crosscheck.txt and
                <row>.align.json byte for byte (runs made before R166 are read as before);
              - tests/host/test_t04d_r166_decoder.py passes;
  R167        - tests/host/test_t04d_r167.py passes (made-up rows; awk's count; T-04c's reports remade);
  R198        - docs/evidence/T-04d/tools/plant_identity.py on committed runs: B1 on T-04c's lab and sim runs through
                their own core and 1eb4440's, SAME; B2 on T-04c's sim run against T-04b's and T-04c's C7-replay, SAME;
                B3 on T-04c's lab run against T-04b's, printed (reported only).
Exit 0 only if every CHECK passes. Writes only under build/m1-records/ (removed at the end). GIT_* variables are
removed for every child."""

import glob
import hashlib
import importlib.util
import os
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
ROOT = os.path.join(REPO, "build", "m1-records")
bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    bad += 0 if ok else 1


def env(**extra):
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    e.update(extra)
    return e


def run(args, **kw):
    return subprocess.run(args, cwd=REPO, capture_output=True, text=True, env=env(), timeout=kw.get("timeout", 1800))


def unit(folder, pattern):
    p = run([sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest", "discover", "-v", "-s",
             folder, "-t", folder, "-p", pattern])
    lines = [l for l in (p.stdout + p.stderr).splitlines() if l.endswith(" ... ok") or l.startswith(("Ran ", "OK",
                                                                                                    "FAILED"))]
    print("\n".join("  " + l for l in lines))
    return p.returncode == 0


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    if os.path.isdir(ROOT):
        shutil.rmtree(ROOT)
    os.makedirs(ROOT)
    old = run(["git", "rev-parse", argv[1] + "^{commit}"]).stdout.strip()
    print("records, milestone 1: at %s (HEAD), old ktrace.py from %s" % (run(["git", "rev-parse", "HEAD"]).stdout.strip(),
                                                                        old))
    # --- R166, simd on QNX's compiler
    cc = shutil.which("ntox86_64-gcc")
    if cc is None:
        check(False, "ntox86_64-gcc is on PATH (source the SDP's qnxsdp-env.sh first)")
    else:
        ver = run([cc, "--version"]).stdout.splitlines()[0]
        flags = ["-std=gnu11", "-O2", "-g", "-Wall", "-Wextra", "-Werror", "-Itarget/include"]
        p = run([cc] + flags + ["-o", os.path.join(ROOT, "simd"), "target/sim/simd.c"])
        print("$ ntox86_64-gcc %s -o <tmp>/simd target/sim/simd.c   (%s)" % (" ".join(flags), ver))
        check(p.returncode == 0 and not p.stderr.strip(), "simd.c compiles and links with no warning (rc=%d)%s" % (
            p.returncode, (": " + p.stderr[:300]) if p.stderr.strip() else ""))
        e = run([cc] + flags + ["-E", "-P", "target/sim/simd.c"]).stdout
        i = e.find("static void mark(")
        body = e[i:e.index("\n}", i)] if i >= 0 else ""
        calls = [l.strip() for l in body.splitlines() if "TraceEvent(" in l]
        check(len(calls) == 1 and "(((_Uint32t)0x00000004<<28)|30u)" in calls[0],
              "simd's mark(), preprocessed, makes one TraceEvent call, with _NTO_TRACE_INSERTSUSEREVENT's value: %s "
              "(the other TraceEvent calls in the text are sys/trace.h's own inline functions)" % (
                  calls[0][:140] if calls else "none"))
    check(unit("tests/host", "test_t04d_r166_marks.py"), "tests/host/test_t04d_r166_marks.py passes")
    # --- R166, the decoder: before-R166 traces read as before
    oldk = os.path.join(ROOT, "ktrace_old.py")
    with open(oldk, "wb") as f:
        f.write(subprocess.run(["git", "-C", REPO, "show", "%s:host/ktrace.py" % old], capture_output=True, env=env(),
                               check=True).stdout)
    sys.path.insert(0, os.path.join(REPO, "host"))
    ko, kn = load("ktrace_old", oldk), load("ktrace_new", os.path.join(REPO, "host", "ktrace.py"))
    texts = sorted(glob.glob(os.path.join(REPO, "docs/evidence/*/timeline/*/*.filtered.txt")) +
                   glob.glob(os.path.join(REPO, "docs/evidence/T-05/timeline/*/before-r74/*.filtered.txt")))
    full = sorted(f for f in glob.glob(os.path.join(REPO, "build/ktrace/*/*.txt")) if not f.endswith("decode.txt"))
    for f in texts + full:
        with open(f, "rb") as fh:
            data = fh.read()
        t = data.decode("latin-1")
        try:
            a = ko.parse_text(t)
        except Exception as e:
            a = ("refused", str(e))
        try:
            b = kn.parse_text(t)
        except Exception as e:
            b = ("refused", str(e))
        check(a == b and a[0] != "refused", "%s (%s, sha256 %s): the same %s events before and after R166" % (
            os.path.relpath(f, REPO), "committed" if f in texts else "the owner's decode, not committed",
            hashlib.sha256(data).hexdigest()[:16], len(b[1]) if b[0] != "refused" else "no"))
    rows = (("T-05", "lab-20261114T043339Z", "C6", "T-05", "T-05"), ("T-05", "lab-20261114T043339Z", "C7", "T-05", "T-05"),
            ("T-03c", "lab-20261116T222413Z", "C7", "T-04c", "T-04c"),
            ("T-04b", "matrix-logblock-20261117T223608Z", "M5", "T-04c", "T-04c"))
    for card, rid, row, tlcard, vcard in rows:
        tl = "docs/evidence/%s/timeline/%s" % (tlcard, rid)
        out = os.path.join(ROOT, "timeline", rid)
        p = run([sys.executable, "-I", "-B", "host/ktrace.py", "check", "docs/evidence/%s/runs/%s" % (card, rid), "--row",
                 row, "--text", "%s/%s.filtered.txt" % (tl, row), "--verdict", "docs/evidence/%s/verdicts/%s/%s.json" % (
                     vcard, rid, row), "--out", out])
        same = []
        for ext in ("crosscheck.txt", "align.json"):
            with open(os.path.join(REPO, tl, "%s.%s" % (row, ext)), "rb") as f1, \
                    open(os.path.join(out, "%s.%s" % (row, ext)), "rb") as f2:
                a, b = f1.read(), f2.read()
            same.append(len(a) > 0 and a == b)
        check(p.returncode == 0 and all(same), "%s %s: ktrace.py check exit %d; %s.crosscheck.txt and %s.align.json "
              "equal the committed files byte for byte (%s)" % (rid, row, p.returncode, row, row, same))
    check(unit("tests/host", "test_t04d_r166_decoder.py"), "tests/host/test_t04d_r166_decoder.py passes")
    # --- R167
    check(unit("tests/host", "test_t04d_r167.py"), "tests/host/test_t04d_r167.py passes")
    # --- R198 on committed runs
    tool = "docs/evidence/T-04d/tools/plant_identity.py"
    ev = "docs/evidence"
    for args, decides in ((["b1", ev + "/T-04c/runs/lab-20261118T222336Z"], True),
                          (["b1", ev + "/T-04c/runs/sim-20261118T223525Z"], True),
                          (["b2", ev + "/T-04c/runs/sim-20261118T223525Z", ev + "/T-04b/runs/sim-20261117T222852Z",
                            ev + "/T-04c/runs/lab-20261118T222336Z"], True),
                          (["b3", ev + "/T-04c/runs/lab-20261118T222336Z", ev + "/T-04b/runs/lab-20261117T221738Z"], False),
                          (["b3", ev + "/T-04c/runs/sim-20261118T223525Z", ev + "/T-04b/runs/sim-20261117T222852Z"], False)):
        p = run([sys.executable, "-I", "-B", tool] + args)
        print("$ python3 -I -B %s %s   (exit %d)" % (tool, " ".join(args), p.returncode))
        print("\n".join("  " + l[:220] for l in p.stdout.splitlines()))
        check(p.returncode == 0, "plant_identity %s: exit 0%s" % (args[0], "" if decides else " (reported only)"))
    shutil.rmtree(ROOT)
    print("records, milestone 1: %s" % ("every CHECK passed" if not bad else "%d CHECK(s) failed" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
