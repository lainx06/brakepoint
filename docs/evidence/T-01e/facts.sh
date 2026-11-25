#!/bin/bash
# T-01e plan facts (read only; no build, no QEMU, no network). Run from the repository root:
#   bash docs/evidence/T-01e/facts.sh > docs/evidence/T-01e/facts.txt 2>&1
# It reads the SDP's qnxsdp-env.sh, the SDP's target traceprinter and its package descriptors, the QNX programs left
# under build/ by earlier builds, the card ids in docs/, and the repository's card-id patterns. The home folder is
# written as ~; no file owner is printed (stat's type, size and mode only).
set -u
cd "$(dirname "$0")/../../.." || exit 2
sdp=$HOME/qnx800
tp_rel=target/qnx/x86_64/usr/bin/traceprinter
h() { sed "s#$HOME#~#g"; }

echo "== F1 qnxsdp-env.sh lines 10-24 (the QNX_HOST / QNX_TARGET relation)"
sed -n '10,24p' "$sdp/qnxsdp-env.sh"
echo "== F2 the target traceprinter: type, size, mode; sha256; SHA-512 (base64, the descriptors' form)"
stat -c '%F %s %a' "$sdp/$tp_rel"
sha256sum "$sdp/$tp_rel" | h
python3 -I -c 'import base64,hashlib,sys; print(base64.b64encode(hashlib.sha512(open(sys.argv[1],"rb").read()).digest()).decode())' "$sdp/$tp_rel"
echo "== F3 the package descriptors that list $tp_rel (path relative to ~/qnx800; digest compared, not printed)"
python3 -I - "$sdp" "$tp_rel" <<'EOF'
import base64, glob, hashlib, json, os, sys
sdp, rel = sys.argv[1], sys.argv[2]
want = base64.b64encode(hashlib.sha512(open(os.path.join(sdp, rel), "rb").read()).digest()).decode()
n = 0
for d in sorted(glob.glob(os.path.join(sdp, ".packages", "metadata", "*", "*", "AssetDescriptor.json"))):
    for a in json.load(open(d)).get("assets", []):
        if isinstance(a, dict) and a.get("name") == rel:
            n += 1
            print(os.path.relpath(d, sdp), "digest_equal=%s" % (a.get("digestSHA512") == want),
                  {k: v for k, v in a.items() if k != "digestSHA512"})
print("descriptors_listing_it=%d" % n)
EOF
echo "== F4 its ELF headers (readelf), host/build_tools.py elf-check at HEAD, and the entry rule planned for E2"
readelf -W -h -l "$sdp/$tp_rel" | grep -E 'Type:|Entry point|LOAD|INTERP|interpreter'
python3 -I host/build_tools.py elf-check "$sdp/$tp_rel"; echo "elf-check exit=$?"
cat > build/t01e-entry-rule.py <<'EOF'
import struct, sys
def entry_ok(d):
    e_entry, = struct.unpack_from("<Q", d, 24)
    phoff, = struct.unpack_from("<Q", d, 32)
    n, = struct.unpack_from("<H", d, 56)
    for i in range(n):
        t, fl, off, va, pa, fs, ms, al = struct.unpack_from("<IIQQQQQQ", d, phoff + 56 * i)
        if t == 1 and fl & 1 and fs > 0 and va <= e_entry and e_entry - va < fs:
            return True
    return False
ok = bad = notelf = 0
for p in sys.argv[1:]:
    d = open(p, "rb").read()
    if d[:4] != b"\x7fELF":
        notelf += 1
    elif entry_ok(d):
        ok += 1
    else:
        bad += 1
        print("entry outside an executable PT_LOAD's file bytes:", p)
print("files=%d entry_ok=%d entry_bad=%d not_elf=%d" % (len(sys.argv) - 1, ok, bad, notelf))
EOF
python3 -I build/t01e-entry-rule.py "$sdp/$tp_rel" | h
echo "== F5 the same entry rule over every QNX program earlier builds left under build/ (any */target/x86_64/*)"
mapfile -t progs < <(find build -path '*target/x86_64/*' -type f | sort)
python3 -I build/t01e-entry-rule.py "${progs[@]}"
echo "== F6 card ids: docs/tasks/*.md and docs/evidence/* folder names, against tools/loop/handoff.sh line 54's pattern"
sed -n '54p' tools/loop/handoff.sh
for id in $( (ls docs/tasks | sed -n 's/\.md$//p'; ls docs/evidence) | sort -u); do
  if [[ $id =~ ^[A-Z]{1,2}-[0-9]{2}[a-z0-9]*$ ]]; then echo "$id accepted"; else echo "$id not an id"; fi
done
echo "== F7 every card-id pattern in the repository's scripts and the Makefile"
grep -n 'T-\[0-9\]{2}\|\[A-Z\]{1,2}-' Makefile host/*.py host/*.sh checker/*.py tools/loop/*.sh tests/host/test_qemu_run.py
echo "== F8 locks/card's values in git history (count, value)"
git log -p --format= -- locks/card | sed -n 's/^+\([A-Z].*\)$/\1/p' | sort | uniq -c | sort -rn
echo "== F9 the files the owner's baseline guards (tests/baseline/verdicts.json, key guarded)"
python3 -I -c 'import json; print("\n".join(sorted(json.load(open("tests/baseline/verdicts.json"))["guarded"])))'
echo "== F10 tracked files: count and size (what make image would hash for B2)"
git ls-files | wc -l
git ls-files -z | du -ch --files0-from=- | tail -1
