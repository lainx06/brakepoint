import os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__)); w = os.path.join(here, "w")
makes = {"4.3": "/usr/bin/make", "4.4.1": os.path.expanduser("~/qnx800/host/linux/x86_64/usr/bin/make")}
base = {k: v for k, v in os.environ.items() if not k.startswith(("MAKE", "GIT_"))}
base["PATH"] = os.path.join(here, "fake") + ":" + base["PATH"]
def run(tag, exe, args, extra=None):
    env = dict(base, **(extra or {}))
    p = subprocess.run(["make"] + args, executable=exe, cwd=w, env=env, capture_output=True, text=True, timeout=60,
                       stdin=subprocess.DEVNULL)
    out = (p.stdout + p.stderr).replace(os.path.expanduser("~"), "~").replace(here, "<probe>")
    print("== %s rc=%d\n%s" % (tag, p.returncode, out.rstrip()))
for ver, exe in makes.items():
    run("%s argv0=make, fake make first on PATH: top" % ver, exe, ["--no-print-directory", "top"])
    run("%s -j2 top (jobserver to the child)" % ver, exe, ["--no-print-directory", "-j2", "top"])
    run("%s fail (the child's error prefix)" % ver, exe, ["--no-print-directory", "fail"])
    mark = os.path.join(w, "inj-marker")
    run("%s inj: an environment variable named with shell text" % ver, exe, ["--no-print-directory", "inj"],
        {"GIT_X$(touch${IFS}inj-marker)": "1"})
    print("marker made:", os.path.exists(mark))
    if os.path.exists(mark):
        os.unlink(mark)
