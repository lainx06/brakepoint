#!/usr/bin/env python3
"""T-01e (R282 Q8): is the real SDP's host traceprinter ($QNX_BASE/host/linux/x86_64/usr/bin/traceprinter, what
ktrace-decode runs) a regular executable file that exactly one package descriptor lists with its SHA-512 (sdp-tool's
rule)? Reads the SDP's files and descriptors only.   python3 -I -B docs/evidence/T-01e/host_tp_fact.py QNX_BASE"""
import base64, glob, hashlib, json, os, stat, sys

base = sys.argv[1]
rel = "host/linux/x86_64/usr/bin/traceprinter"
p = os.path.join(base, rel)
st = os.lstat(p)
data = open(p, "rb").read()
d512 = base64.b64encode(hashlib.sha512(data).digest()).decode()
print("host traceprinter: regular=%s exec=%s bytes=%d sha256=%s" % (stat.S_ISREG(st.st_mode), bool(st.st_mode & 0o100),
                                                                    len(data), hashlib.sha256(data).hexdigest()))
hits = []
for f in sorted(glob.glob(os.path.join(base, ".packages", "metadata", "*", "*", "AssetDescriptor.json"))):
    try:
        assets = json.load(open(f, "rb")).get("assets", [])
    except (OSError, ValueError, AttributeError):
        continue
    for a in assets if isinstance(assets, list) else []:
        if isinstance(a, dict) and a.get("name") == rel:
            hits.append((f.split(os.sep)[-3] + " " + f.split(os.sep)[-2], a.get("digestSHA512") == d512))
print("descriptors naming %s: %d; with an equal SHA-512: %d" % (rel, len(hits), sum(1 for _, e in hits if e)))
for h in hits:
    print("  %s equal=%s" % h)
