#!/usr/bin/env python3
"""T-20 A2 (NEXT 140; R423 item 3; R424 items 1, 2 and 5): the replay page docs/evidence/T-20/hero/hero.html,
checked.

1. OFFLINE: the page names nothing outside itself: no URL scheme, no <link>, <img>, <iframe>, src=, @import, url(,
   fetch, XMLHttpRequest or WebSocket (counts printed); both its scripts are inline.
2. DATA: the page's data block names f1's run, rows C6 then C7 (ORDER, R424 item 1), checker-v8, a footer with "in
   emulation" and "checker-v8"; each row's rules and verdicts equal f1's checker-v8 JSON report
   (docs/evidence/T-12c/f1/verdicts/); each rule's title equals the checker's own heading in C7.md (`## K<n> <title>`).
3. SCRIPT: T-05's harness tests/hero/hero_frames.js runs the page's own script under nodejs, with no browser and no
   network, at every cycle of every view (C6, C7, both): no view throws, each draws ticks+1 frames; the Results view
   draws each row's worst verdict (FAIL, else INCONCLUSIVE, else PASS, as the page's card states) from f1's JSON;
   the footer the script shows is the data's. ORDER: in every sampled frame of the stacked view the top scene is
   named "Normal log" and the bottom one "Slow log".
4. NAME (R424 item 2): the page's <title> is "Brakepoint", "Crash-Test Lab" is nowhere in the page, and every
   header name the script draws (each sampled frame of each view, the Results view, the title card) is "Brakepoint".
5. SAME: docs/evidence/T-20/replay_page.py run again (output under build/t20/) writes the same bytes.
How the page looks in a browser is not checked here (UNVERIFIED; no browser on this machine).
Usage (repository root): python3 -I -B docs/evidence/T-20/page_check.py
Prints one line per check and `A2=PASS` or `A2=FAIL`. Exit 0 PASS, 1 FAIL, 2 an input or nodejs missing.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import replay_page  # noqa: E402

PAGE = "docs/evidence/T-20/hero/hero.html"
AGAIN = "build/t20/page-again.html"
AGAIN_WORK = "build/t20/page-again-timeline"
FRAMES = "build/t20/page-frames.json"
HARNESS = "tests/hero/hero_frames.js"
NET = [r"[a-z][a-z0-9+.-]*://", r"<link\b", r"<img\b", r"<iframe\b", r"\bsrc\s*=", r"@import", r"url\(",
       r"\bfetch\(", r"XMLHttpRequest", r"WebSocket"]
NAME = {"C7": "Slow log", "C6": "Normal log"}
ORDER = ["C6", "C7"]                     # R424 item 1: stated here, not read from replay_page.py
PAGE_NAME, OLD_NAME = "Brakepoint", "Crash-Test Lab"


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def data_of(html):
    m = re.search(r"<script>var DATA=(.*?);</script>", html, re.S)
    if not m:
        return None
    return json.loads(m.group(1).replace("<\\/", "</"))


def worst(words):
    words = [w for w in words if w is not None]
    for w in ("FAIL", "INCONCLUSIVE", "PASS"):
        if w in words:
            return w
    return "INCONCLUSIVE"


def main():
    out, bad = [], 0

    def say(ok, line):
        nonlocal bad
        out.append(("PASS " if ok else "FAIL ") + line)
        bad += 0 if ok else 1

    os.chdir(REPO)
    if not os.path.isfile(PAGE) or os.path.getsize(PAGE) == 0:
        print("page_check: %s is missing or empty\nA2=INCONCLUSIVE" % PAGE)
        return 2
    node = os.environ.get("HERO_NODE") or shutil.which("nodejs") or shutil.which("node")
    if not node:
        print("page_check: nodejs not found\nA2=INCONCLUSIVE")
        return 2
    with open(PAGE, encoding="utf-8") as f:
        html = f.read()
    print("PAGE %s sha256 %s (%d bytes)" % (PAGE, sha(PAGE), os.path.getsize(PAGE)))
    counts = {p: len(re.findall(p, html, re.I)) for p in NET}
    say(not any(counts.values()), "OFFLINE " + ", ".join("%s=%d" % (p, n) for p, n in counts.items()))
    scripts = re.findall(r"<script\b([^>]*)>", html)
    say(len(scripts) == 2 and all(s.strip() == "" for s in scripts), "OFFLINE %d <script> blocks, attributes %r" % (
        len(scripts), scripts))
    d = data_of(html)
    if d is None:
        say(False, "DATA no data block")
        d = {"rows": [], "footer": "", "checker": "", "run": ""}
    say(d.get("run") == os.path.basename(replay_page.RUN), "DATA run %r (f1's %r)" % (
        d.get("run"), os.path.basename(replay_page.RUN)))
    rows = [r["row"] for r in d["rows"]]
    say(rows == ORDER, "DATA rows %r (R424 item 1: %r)" % (rows, ORDER))
    titles = re.findall(r"<title>(.*?)</title>", html)
    say(titles == [PAGE_NAME], "NAME <title> %r (wanted [%r])" % (titles, PAGE_NAME))
    say(html.count(OLD_NAME) == 0, "NAME %r in the page: %d time(s) (wanted 0)" % (OLD_NAME, html.count(OLD_NAME)))
    say(d.get("checker") == "checker-v8", "DATA checker %r" % d.get("checker"))
    f = d.get("footer", "")
    say("in emulation" in f and "checker-v8" in f, "DATA footer %r" % f)
    heads = replay_page.headings()
    for r in d["rows"]:
        path = os.path.join(replay_page.VERDICTS, r["row"] + ".json")
        with open(path, encoding="utf-8") as fh:
            want = [(x["rule"], x["verdict"]) for x in json.load(fh)["rules"]]
        got = [(x["rule"], x["verdict"]) for x in r["rules"]]
        shown = " ".join("%s=%s" % (k, v or "n/a") for k, v in got)
        say(got == want, "DATA %s verdicts %s (%s: %s)" % (r["row"], shown, path,
                                                          "equal" if got == want else "DIFFERENT"))
        titles = [(x["rule"], x["title"]) for x in r["rules"]]
        ok = all(heads.get(k, (None,))[0] == t for k, t in titles)
        say(ok, "DATA %s titles equal the checker's headings in %s (%s)" % (
            r["row"], replay_page.HEADINGS, ", ".join("%s:%d" % (k, heads[k][1]) for k, _ in titles if k in heads)))
    os.makedirs(os.path.dirname(FRAMES), exist_ok=True)
    with open(FRAMES, "w", encoding="utf-8") as fh:
        p = subprocess.run([node, HARNESS, PAGE], stdout=fh, stderr=subprocess.PIPE, text=True, timeout=600)
    say(p.returncode == 0 and os.path.getsize(FRAMES) > 0, "SCRIPT %s %s %s exit %d%s" % (
        os.path.basename(node), HARNESS, PAGE, p.returncode, (": " + p.stderr[-300:]) if p.returncode else ""))
    if p.returncode == 0 and os.path.getsize(FRAMES) > 0:
        with open(FRAMES, encoding="utf-8") as fh:
            o = json.load(fh)
        say(not o.get("error"), "SCRIPT the page's script error %r" % (o.get("error") or ""))
        ticks = d["rows"][0]["ticks"] if d["rows"] else -1
        for mode in ORDER + ["both"]:
            v = o["views"].get(mode, {"frames": [], "threw": "missing"})
            say(v["threw"] == "" and len(v["frames"]) == ticks + 1, "SCRIPT view %s: %d frames (ticks 0 .. %d), "
                "threw %r" % (mode, len(v["frames"]), ticks, v["threw"][:120]))
        res = o["results"]
        say(res["threw"] == "" and res["list"] is not None, "SCRIPT Results view threw %r" % res["threw"][:120])
        for i, r in enumerate(d["rows"]):
            with open(os.path.join(replay_page.VERDICTS, r["row"] + ".json"), encoding="utf-8") as fh:
                w = worst([x["verdict"] for x in json.load(fh)["rules"]])
            drawn = [it["s"] for it in (res["list"] or []) if it.get("reg") == "r_card_%d" % i and
                     it.get("s") in ("PASS", "FAIL", "INCONCLUSIVE")]
            say(drawn == [w], "SCRIPT Results card %d (%s, %s): draws %r, f1's worst verdict %s" % (
                i, r["row"], NAME.get(r["row"]), drawn, w))
        say(o.get("footer") == f, "SCRIPT footer the script shows %r" % o.get("footer"))
        full = o["views"].get("both", {}).get("full", {})
        stacked = sorted({tuple(it["s"] for reg in ("b_scene_0", "b_scene_1") for it in full[k]
                                if it.get("reg") == reg and it.get("t") == "text" and it.get("s") in NAME.values())
                          for k in full})
        want = [tuple(NAME[r] for r in ORDER)]
        say(len(full) > 0 and stacked == want, "ORDER stacked view, %d sampled frames: top and bottom %r (wanted %r)"
            % (len(full), stacked, want))
        names = [it.get("s") for v in o["views"].values() for k in v.get("full", {}) for it in v["full"][k]
                 if it.get("k") == "name"]
        names += [it.get("s") for it in (res["list"] or []) + (o["card"]["list"] or []) if it.get("k") == "name"]
        say(len(names) > 0 and set(names) == {PAGE_NAME}, "NAME the header name the script draws: %d time(s), %r" % (
            len(names), sorted(set(names))))
    if os.path.lexists(AGAIN):
        os.remove(AGAIN)
    rc = replay_page.main(["--out", AGAIN, "--work", AGAIN_WORK])
    os.chdir(REPO)
    same = rc == 0 and os.path.isfile(AGAIN) and sha(AGAIN) == sha(PAGE)
    say(same, "SAME replay_page.py again -> %s exit %d, sha256 %s" % (
        AGAIN, rc, sha(AGAIN) if os.path.isfile(AGAIN) else "none"))
    for l in out:
        print(l)
    print("A2=%s" % ("PASS" if bad == 0 else "FAIL"))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
