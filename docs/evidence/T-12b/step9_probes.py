"""step9_probes.py: throwaway (T-12b plan step 9, Q-V2 (a); information for step9.md): what the run gate
(host/a6_forms8.py) says about one changed byte in a copy of the committed run matrix-reference-20261117T223046Z, for
four places: a hex digit of lab_test's dump line's sha256 in serial.log (the calibration list's h-byte-edit), a byte
of deploy-manifest.txt's first sha256, the letter after "KTRACE " in serial.log (a line the gate does not read), and
the middle byte of ktrace/M5.kev (a file the gate does not hash); and which of the gate's lines checker8/evidence_in.py
reads as an integrity refusal. Each copy is made fresh under <scratch>, which must not exist.
Usage, from docs/evidence/T-12b/step9_record.sh:
    python3 -I -B docs/evidence/T-12b/step9_probes.py <scratch>
Prints, per place, the byte changed, the gate's exit and lines (its rule 9 line left out) and INTEGRITY=<n> lines."""

import importlib.util
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__)))))
RUN = "matrix-reference-20261117T223046Z"
SRC = os.path.join(REPO, "docs", "evidence", "T-04b", "runs", RUN)


def change(kind, folder):
    """Change one byte of the copy; (file, offset, old byte, new byte)."""
    if kind == "dump":
        name = "serial.log"
    elif kind == "manifest":
        name = "deploy-manifest.txt"
    elif kind == "ktrace-line":
        name = "serial.log"
    else:
        name = os.path.join("ktrace", "M5.kev")
    path = os.path.join(folder, name)
    with open(path, "rb") as f:
        b = bytearray(f.read())
    if kind == "dump":
        i = re.search(rb"\ndump /data/crashlab/bin/lab_test: [0-9]+ B, sha256 ([0-9a-f]{64})", bytes(b)).start(1)
        new = ord("0") if b[i] != ord("0") else ord("1")
    elif kind == "manifest":
        i = re.search(rb"[0-9a-f]{64}", bytes(b)).start()
        new = ord("0") if b[i] != ord("0") else ord("1")
    elif kind == "ktrace-line":
        i = bytes(b).index(b"\nKTRACE ") + len(b"\nKTRACE ")
        new = ord("9")
    else:
        i = len(b) // 2
        new = (b[i] + 1) % 256
    old = b[i]
    b[i] = new
    with open(path, "wb") as f:
        f.write(bytes(b))
    return name, i, old, new


def main(scratch):
    if os.path.exists(scratch):
        print("step9_probes: %s exists" % scratch)
        return 1
    spec = importlib.util.spec_from_file_location("step9_ev", os.path.join(REPO, "checker8", "evidence_in.py"))
    ev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ev)
    env = {"PATH": "/usr/bin:/bin", "TMPDIR": os.environ.get("TMPDIR", scratch)}
    for kind in ("dump", "manifest", "ktrace-line", "kev"):
        runs = os.path.join(scratch, kind, "runs")
        os.makedirs(runs)
        copy = os.path.join(runs, RUN)
        shutil.copytree(SRC, copy)
        name, i, old, new = change(kind, copy)
        p = subprocess.run([sys.executable, "-I", os.path.join(REPO, "host", "a6_forms8.py"), runs, "--only", RUN],
                           capture_output=True, text=True, timeout=900, env=env)
        lines = [l for l in p.stdout.splitlines() if not l.startswith("  rule 9: ")]
        print("PROBE %s: %s byte %d 0x%02x -> 0x%02x; a6 exit %d" % (kind, name, i, old, new, p.returncode))
        for l in lines:
            print("  " + l.replace(REPO, "<repo>").replace(scratch, "<scratch>"))
        print("  INTEGRITY=%d" % len(ev.integrity(p.stdout.splitlines())))
        shutil.rmtree(os.path.join(scratch, kind))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
