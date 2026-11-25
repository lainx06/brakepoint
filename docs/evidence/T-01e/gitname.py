import os, sys, tempfile
sys.path.insert(0, "tests/host")
import scratch_repo
root = os.path.abspath("build/t01e/probe2/root")
os.makedirs(root)
s = scratch_repo.ScratchRepo(root)
rc, out = s.make("target", extra_env={"GIT_X$(touch${IFS}gitname-marker)": "1"})
print("make target rc=%d" % rc)
print("marker made:", os.path.exists(os.path.join(s.repo, "gitname-marker")))
print("stamp exists:", os.path.exists(s.path("build/target/build-stamp.txt")))
print("\n".join(l for l in out.replace(root, "<root>").split("\n")[-6:]))
