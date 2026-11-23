"""R258 Q4: committed shell scripts that the new text check refuses and 1887d2d's accepted (each read alone, nothing declared but itself)."""
import importlib.util, subprocess, sys
def load(p, n):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
old, new = load(sys.argv[1], "old"), load(sys.argv[2], "new")
files = [f for f in subprocess.run(["git", "ls-files", "-z", "--", "*.sh", "tools/loop/post-commit"], capture_output=True, check=True).stdout.decode().split("\0") if f]
print("scripts read:", len(files))
for f in files:
    text = open(f, encoding="utf-8", errors="replace").read()
    res = []
    for m in (old, new):
        r = m.Runs("uses", {m.path_key(f)}); r.scan(text)
        res.append({(l, t) for s, l, t in r.out if s == "REFUSED"})
    newly = sorted(res[1] - {(l, t) for l, t in res[0]})
    if newly:
        print("%s: %d newly refused" % (f, len(newly)))
        for l, t in newly[:40]:
            print("   line %d: %s" % (l, t[:170]))
