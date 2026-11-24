# T17c harness trial on the base clone: insert no lines (rehash only), compare evidence and a6 on control vs changed
import os, sys, shutil, tempfile
clone = sys.argv[1]
sys.path.insert(0, os.path.join(clone, "tests", "host"))
import test_t01c_frozen_readers as m
assert m.STAMP_KEYS.match("qcc_flags=x") is None and m.IMAGE_KEYS.match("mkqnximage_cmd=x") is None
assert m.STAMP_KEYS.match("qcc_path=x") and m.IMAGE_KEYS.match("mkifs_path=x") and m.STAMP_KEYS.match("elf_check simd ok")
with tempfile.TemporaryDirectory() as t:
    rid = os.path.basename(m.MATRIX_RUN)
    for d in ("control", "changed"):
        shutil.copytree(m.MATRIX_RUN, os.path.join(t, d, rid))
    m.insert_lines(os.path.join(t, "changed", rid), [], [])
    locks = os.path.join(m.REPO, "locks")
    print("evidence committed:", m.evidence.run_problems(m.MATRIX_RUN, locks))
    print("evidence control:  ", m.evidence.run_problems(os.path.join(t, "control", rid), locks))
    print("evidence changed:  ", m.evidence.run_problems(os.path.join(t, "changed", rid), locks))
    a = m.a6(os.path.join(t, "control"), rid); b = m.a6(os.path.join(t, "changed"), rid)
    print("a6 control rc", a[0], "changed rc", b[0], "equal", a == b)
    print("a6 control last lines:", a[1].strip().split("\n")[-3:])
