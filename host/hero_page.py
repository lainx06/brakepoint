#!/usr/bin/env python3
"""The hero page (T-05 scope 3; rulings R67, R68, R70 Q9 and Q10): one self-contained HTML file that shows, for the
rows of one recorded lab run and on one tick axis,

  - the aisle, drawn from the plant trace simd recorded: the robot, the person, the stopping line, the contact;
  - the verdict: the frozen checker's sentences and evidence chain, taken from its JSON reports, never recomputed;
  - the QNX kernel timeline: what the controller's control thread and simd's dispatch thread were doing, from the
    kernel trace as host/ktrace.py aligned it to simd's ticks, with the log write the control thread waited on;
  - one scrub bar for all three, and a jump to the tick the checker names.

  hero_page.py --run RUN_DIR --rows C7,C6 --verdicts DIR --timeline DIR --out FILE [--checker-label TEXT]

Inputs, all committed evidence: RUN_DIR (serial.log, ktrace.txt, env.txt), DIR/<row>.json (checker/check.py's
reports), DIR/<row>.align.json and <row>.crosscheck.txt (host/ktrace.py's outputs), DIR/decode.txt. The first row is
shown first; the others can be switched to or shown beside it.

The kernel lane of a row is drawn only if that row's trace is complete and its cross-check says AGREE (R67, R72);
otherwise the lane's place holds an INCONCLUSIVE notice with the reason. The page computes no verdict. The large
word of a row is the worst of the checker's rule verdicts for it, and the page says so.

The file needs no network, no font and no library; it holds no clock value and no absolute path, so the same
inputs give the same bytes. Standard library only; it imports host/evidence.py's marker parser and nothing of the
simulator or the checker.
Exit 0: written; 2: bad arguments or inputs that do not belong together (nothing is written).
"""

import argparse
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import evidence  # noqa: E402

STATES = ["running", "ready", "reply", "send", "sleep", "receive", "other"]
RULE_TITLES = {"K1": "No contact", "K2": "Stops within the envelope", "K3": "Fault stop", "K4": "Progress"}
MUTATIONS = {"logblock": "a deliberate mutation", "buggy-fast": "a deliberate mutation"}
# The page's colours (one dark theme) and every text-on-background pair it uses; tests/host/test_hero_page.py
# computes each pair's contrast ratio and refuses one under 7:1, and a font size under MIN_FONT_PX.
PALETTE = {"bg": "#0e1318", "panel": "#182029", "ink": "#f2f5f7", "dim": "#b9c4cf", "fail": "#ff8a80",
           "failbar": "#7a1410", "pass": "#7ee2a8", "inc": "#ffd479", "line": "#ff5a4f", "run": "#5aa9e6",
           "ready": "#8792a0", "sleep": "#2c3947", "wait": "#c7ced6", "robot": "#5aa9e6", "person": "#ffd479",
           "button": "#26323f", "buttonon": "#f2f5f7", "buttonink": "#0e1318"}
TEXT_PAIRS = [("ink", "bg"), ("ink", "panel"), ("dim", "bg"), ("dim", "panel"), ("fail", "bg"), ("fail", "panel"),
              ("pass", "bg"), ("pass", "panel"), ("inc", "bg"), ("inc", "panel"), ("ink", "failbar"),
              ("ink", "button"), ("buttonink", "buttonon")]
MIN_FONT_PX = 22
STAGE = (1920, 1080)


class Refused(Exception):
    """The inputs do not belong together or are not what their programs write."""


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        raise Refused("cannot read %s" % path)


def kv_fields(line):
    return dict(t.split("=", 1) for t in line.split(" ")[1:] if "=" in t)


def worst(rules):
    """The worst of a row's rule verdicts, for the large word: FAIL, else INCONCLUSIVE, else PASS."""
    words = [r["verdict"] for r in rules if r["verdict"] is not None]
    for w in ("FAIL", "INCONCLUSIVE", "PASS"):
        if w in words:
            return w
    return "INCONCLUSIVE"


def chain_lines(rule):
    """The checker's evidence chain of a FAIL, as short lines; every number is the report's own."""
    c = rule["chain"]
    a, s = c["last_accept"], c["state"]
    out = ["Rule %s (%s) broke at tick %d." % (rule["rule"], RULE_TITLES[rule["rule"]], c["tick"]),
           "Last command accepted before that: %s." % (
               "none" if a is None else "tick %d, %d mm/s" % (a["tick"], a["velocity_mm_s"])),
           "The robot then: front at %d mm, %d mm/s, lidar reporting %d mm." % (
               s["x_um"] // 1000, s["v_um_s"] // 1000, s["range_reported_mm"]),
           "Braking started: %s." % ("never" if c["braking_start_tick"] is None else "tick %d" % c["braking_start_tick"])]
    if c["pending_log_writes"]:
        out.append("Log write waiting for its reply at that tick: %s (listed by the checker as a fact, not as the "
                   "cause)." % "; ".join(
                       "%d bytes, accepted at tick %d, %s" % (g["bytes"], g["tick"],
                                                              "never replied" if g["done_tick"] is None else
                                                              "%s at tick %d" % (g["outcome"], g["done_tick"]))
                       for g in c["pending_log_writes"]))
    else:
        out.append("No log write was waiting for its reply at that tick.")
    return out


def load_row(run_dir, row, verdict_dir, timeline_dir, log, serial_sha, ktrace_txt):
    """Everything the page shows of one row, as plain numbers and strings."""
    simd, runner = log.sections.get("simd." + row), log.sections.get("runner." + row)
    for name, sec in (("simd." + row, simd), ("runner." + row, runner)):
        if sec is None or log.section_problems(name) or not sec["ended"] or sec["rc"] != 0:
            raise Refused("section %s is missing, not clean or did not end with rc=0" % name)
    try:
        verdict = json.loads(read(os.path.join(verdict_dir, row + ".json")).decode("utf-8"))
        scen = kv_fields(simd["lines"][0])
        trace = [l.split(" ") for l in simd["lines"] if l.startswith("TRACE ")]
        total = int(scen["ticks_total"])
        out = {"row": row, "ticks": total, "person_um": int(scen["person_x_mm"]) * 1000,
               "appear": None if scen["person_appear_tick"] == "none" else int(scen["person_appear_tick"]),
               "robot_um": int(scen["robot_length_mm"]) * 1000, "log_latency": int(scen["log_latency_ticks"]),
               "scenario": scen["file"], "x": [int(f[2]) for f in trace], "v": [int(f[3]) for f in trace],
               "logs": [], "contact": None}
        for l in simd["lines"]:
            f = l.split(" ")
            if f[0] == "LOG":
                out["logs"].append([int(f[1]), int(f[2]), f[3], None if f[4] == "none" else int(f[4])])
            elif f[0] == "CONTACT":
                out["contact"] = int(f[1])
        run_line = kv_fields([l for l in runner["lines"] if l.startswith("RUN ")][0])
        out["controller"] = run_line["controller"]
    except (KeyError, ValueError, IndexError):
        raise Refused("the run's sections or the verdict file of row %s are not as documented" % row)
    if [int(f[1]) for f in trace] != list(range(total + 1)):
        raise Refused("simd.%s does not hold ticks 0 .. %d once each" % (row, total))
    if verdict.get("run") != os.path.basename(os.path.normpath(run_dir)) or verdict.get("row") != row or \
            verdict.get("evidence", {}).get("serial_log_sha256") != serial_sha or \
            verdict.get("identity", {}).get("controller") != out["controller"]:
        raise Refused("the verdict file of row %s is not about this run's serial.log" % row)
    out["mutation"] = MUTATIONS.get(out["controller"])
    out["rules"] = [{"rule": r["rule"], "title": RULE_TITLES[r["rule"]], "verdict": r["verdict"],
                     "sentence": r["sentence"]} for r in verdict["rules"]]
    out["worst"] = worst(out["rules"])
    out["timing"] = verdict["timing"]
    out["assumptions"] = [[a["name"], a["value"]] for a in verdict["assumptions"]]
    k2 = next((r for r in verdict["rules"] if r["rule"] == "K2"), None)
    failed = [r for r in verdict["rules"] if r["verdict"] == "FAIL" and r["chain"] is not None]
    head = min(failed, key=lambda r: r["chain"]["tick"]) if failed else None
    out["headline"] = (head or k2 or verdict["rules"][0])["rule"]
    out["chain"] = chain_lines(head) if head else []
    out["jump"], out["jump_what"], out["line_um"], out["line_tick"] = None, None, None, None
    if head is not None:
        out["jump"], out["jump_what"] = head["chain"]["tick"], "the tick rule %s broke" % head["rule"]
    # R70 Q9: the stopping line, fixed, from the checker's K2 numbers (never recomputed from the rule)
    if k2 is not None and k2["verdict"] == "FAIL":
        f = k2["facts"]
        out["line_um"] = out["person_um"] - (f["first_break_gap_um"] + f["first_break_shortfall_um"])
        out["line_tick"] = f["first_break_tick"]
    elif k2 is not None and k2["verdict"] == "PASS":
        f = k2["facts"]
        out["line_tick"] = f["smallest_slack_tick"]
        out["line_um"] = out["x"][out["line_tick"]] + f["smallest_slack_um"]
        if out["jump"] is None:
            out["jump"], out["jump_what"] = out["line_tick"], "the tick the robot had the least distance in hand"
    out["line_v"] = None if out["line_tick"] is None else out["v"][out["line_tick"]]
    out["kernel"] = load_kernel(row, out, timeline_dir, serial_sha, ktrace_txt)
    return out


def load_kernel(row, out, timeline_dir, serial_sha, ktrace_txt):
    """The row's kernel lanes, or {"ok": False, "reason": ...}: drawn only for a complete trace whose cross-check
    says AGREE and whose every condition passed (R67, R72)."""
    report = read(os.path.join(timeline_dir, row + ".crosscheck.txt")).decode("utf-8")
    lines = report.split("\n")
    path = os.path.join(timeline_dir, row + ".align.json")
    problems = []
    if not any(l.startswith("trace: COMPLETE") for l in lines):
        problems.append(next((l for l in lines if l.startswith("trace: ")), "the report names no complete trace"))
    elif "crosscheck: AGREE" not in lines:
        problems.append("the kernel trace and simd's LOG lines do not agree (%s)" % next(
            (l for l in lines if l.startswith("crosscheck: ")), "no cross-check result"))
    elif not any(l.startswith("A2 PASS") for l in lines) or any(re.match(r"A[24] (FAIL|INCONCLUSIVE)", l) for l in lines):
        problems.append("a condition of the trace check did not pass (%s)" % next(
            l for l in lines if re.match(r"A[24] ", l) and " PASS" not in l[:8]))
    if problems or not os.path.exists(path):
        return {"ok": False, "reason": problems[0] if problems else "the row has no alignment file", "sha": {}}
    try:
        al = json.loads(read(path).decode("utf-8"))
        text_sha = next(l for l in lines if l.startswith("decoded text sha256: ")).split(": ")[1]
        if al["row"] != row or al["crosscheck"] != "AGREE" or al["serial_log_sha256"] != serial_sha or \
                al["text_sha256"] != text_sha or al["ticks_total"] != out["ticks"] or \
                al["controller"] != out["controller"] or al["logs"] != [
                    {"tick": g[0], "bytes": g[1], "outcome": g[2], "done_tick": g[3]} for g in out["logs"]]:
            raise Refused("the alignment file of row %s is not about this run, this trace or these LOG lines" % row)
        lanes = {}
        for name in ("control", "simd"):
            lanes[name] = [[iv[0] * 1000 + iv[1], iv[2] * 1000 + iv[3],
                            STATES.index(iv[4]) if iv[4] in STATES else len(STATES) - 1] for iv in al["lanes"][name]]
        got = [w for w in al["writes"] if w["recv_tick"] is not None]
        blocks = [{"from": w["send"][0] * 1000 + w["send"][1], "to": w["exit"][0] * 1000 + w["exit"][1],
                   "bytes": w["bytes"], "accept": w["recv_tick"], "reply": w["reply_tick"]}
                  for w in got if w["tid"] == 1 and w["reply_tick"] - w["recv_tick"] >= 1]
        kline = dict(t.split("=", 1) for t in next(l for l in ktrace_txt.split("\n") if l.startswith("row=%s " % row))
                     .split(" "))
        return {"ok": True, "reason": "", "lanes": lanes, "blocks": blocks, "path": al["log_path"],
                "writes": [[w["tid"], w["bytes"], w["recv_tick"], w["reply_tick"]] for w in got],
                "tolerated": al["tolerated_sends"],
                "notes": [l for l in lines if l.startswith(("A2 ", "A4 ", "tolerated sends", "send not delivered"))],
                "sha": {"kev": kline["dump_sha256"], "decoded_text": text_sha, "tracelogger": kline["tracelogger_sha256"]}}
    except (KeyError, ValueError, IndexError, StopIteration, TypeError):
        raise Refused("the alignment file or the trace report of row %s is not what host/ktrace.py writes" % row)


def load(run_dir, rows, verdict_dir, timeline_dir, checker_label):
    serial = read(os.path.join(run_dir, "serial.log"))
    serial_sha = sha256(serial)
    log = evidence.parse(serial.decode("latin-1"), test_owner=evidence.LAB_TEST)
    env = evidence.kv(read(os.path.join(run_dir, "env.txt")).decode("latin-1"))
    ktrace_txt = read(os.path.join(run_dir, "ktrace.txt")).decode("latin-1")
    decode = read(os.path.join(timeline_dir, "decode.txt")).decode("latin-1")
    tp = re.search(r"(?m)^traceprinter_sha256=([0-9a-f]{64})$", decode)
    data = {"format": 1, "run": os.path.basename(os.path.normpath(run_dir)), "states": STATES,
            "checker": checker_label, "rows": [load_row(run_dir, r, verdict_dir, timeline_dir, log, serial_sha,
                                                        ktrace_txt) for r in rows],
            "sources": {"serial_log": serial_sha, "manifest": sha256(read(os.path.join(run_dir, "deploy-manifest.txt"))),
                        "traceprinter": tp.group(1) if tp else "not recorded",
                        "qemu": env.get("qemu_version", "not recorded"), "accelerator": env.get("accelerator", "?")}}
    return data


# --- the page -------------------------------------------------------------------------------------------------------

CSS = """
:root{%(vars)s}
*{box-sizing:border-box}
html,body{margin:0;height:100%%;background:var(--bg);color:var(--ink);overflow:hidden;
  font-family:system-ui,-apple-system,"Segoe UI",Helvetica,Arial,sans-serif}
#stage{position:absolute;left:0;top:0;width:1920px;height:1080px;transform-origin:0 0;background:var(--bg);
  font-size:22px;line-height:1.25}
#head{position:absolute;left:20px;top:10px;width:1880px;height:76px}
#title{font-size:32px;font-weight:700}
#sub{font-size:22px;color:var(--dim)}
#modes{position:absolute;right:0;top:8px}
button{font:inherit;font-size:22px;color:var(--ink);background:var(--button);border:2px solid var(--dim);
  border-radius:8px;padding:8px 16px;margin-left:10px;cursor:pointer}
button.on{background:var(--buttonon);color:var(--buttonink);border-color:var(--buttonon);font-weight:700}
#cols{position:absolute;left:20px;top:92px;width:1880px;height:880px;display:flex;gap:20px}
.col{flex:1 1 0;min-width:0;display:flex;flex-direction:column;gap:8px}
.band{background:var(--panel);border-radius:10px;padding:8px 14px;overflow:hidden}
.cap{font-size:22px;color:var(--dim)}
.read{font-size:24px}
.verdict{display:flex;gap:18px;align-items:flex-start}
.word{flex:0 0 auto;font-size:72px;font-weight:800;line-height:1;padding:10px 18px;border:4px solid;border-radius:12px}
.word .shape{font-size:56px;margin-right:12px}
.FAIL{color:var(--fail)}.PASS{color:var(--pass)}.INCONCLUSIVE{color:var(--inc)}
.says{flex:1 1 0;min-width:0}
.main{font-size:30px;font-weight:700}
.other{font-size:22px;color:var(--dim)}
.chain{flex:1.3 1 0;min-width:0;font-size:22px;margin:0;padding-left:28px}
.chips span{display:inline-block;margin-right:18px;font-size:22px}
.notice{font-size:26px;color:var(--inc);font-weight:700}
svg{display:block}
svg text{font-size:22px;fill:var(--ink)}
svg text.dim{fill:var(--dim)}
svg text.onbar{fill:var(--ink);font-weight:700}
svg text.red{fill:var(--fail);font-weight:700}
#bar{position:absolute;left:20px;top:980px;width:1880px;height:52px;display:flex;align-items:center;gap:14px}
#scrub{flex:1 1 0;height:30px;accent-color:var(--run)}
#tick{font-size:26px;font-weight:700;min-width:210px}
#foot{position:absolute;left:20px;top:1036px;width:1880px;font-size:22px;color:var(--dim)}
#foot a{color:var(--ink);cursor:pointer;text-decoration:underline}
#more{position:absolute;left:60px;top:60px;width:1800px;height:960px;background:var(--panel);border:3px solid var(--dim);
  border-radius:12px;padding:20px 28px;overflow:auto;font-size:22px;display:none}
#more h2{font-size:28px;margin:8px 0}
#more code{font-size:22px;color:var(--dim);word-break:break-all}
"""

JS = r"""
(function(){
"use strict";
var D=DATA,S={mode:D.rows[0].row,tick:0,play:false};
function esc(s){return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");}
function m2(um){return (um/1e6).toFixed(2);}
function rowOf(name){for(var i=0;i<D.rows.length;i++){if(D.rows[i].row===name){return D.rows[i];}}return D.rows[0];}
function shown(){return S.mode==="both"?D.rows:[rowOf(S.mode)];}
function shape(w){return w==="FAIL"?"✖":(w==="PASS"?"✔":"?");}
function personAt(r,k){return r.appear!==null&&k>=r.appear;}

/* the aisle: the whole length (unless closeOnly) and a close-up of the last 2.5 m */
function aisle(r,k,w,closeOnly){
  var x=r.x[k],h=closeOnly?130:240,o='<svg width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'">';
  function strip(y,ht,from,to,label){
    var sc=w/(to-from),px=function(um){return (um-from)*sc;},s="";
    s+='<rect x="0" y="'+y+'" width="'+w+'" height="'+ht+'" fill="var(--bg)"/>';
    s+='<line x1="0" y1="'+(y+ht-8)+'" x2="'+w+'" y2="'+(y+ht-8)+'" stroke="var(--dim)" stroke-width="3"/>';
    var rx=px(x-r.robot_um),rw=r.robot_um*sc;
    s+='<rect x="'+rx.toFixed(1)+'" y="'+(y+ht-8-ht*0.5)+'" width="'+rw.toFixed(1)+'" height="'+(ht*0.5)+'" rx="6" fill="var(--robot)"/>';
    if(r.line_um!==null){var lx=px(r.line_um);
      s+='<line x1="'+lx.toFixed(1)+'" y1="'+(y+4)+'" x2="'+lx.toFixed(1)+'" y2="'+(y+ht-8)+'" stroke="var(--line)" stroke-width="5"/>';}
    if(personAt(r,k)){var pxx=px(r.person_um),ph=ht*0.62;
      s+='<circle cx="'+pxx.toFixed(1)+'" cy="'+(y+ht-8-ph)+'" r="'+(ht*0.11).toFixed(1)+'" fill="var(--person)"/>';
      s+='<rect x="'+(pxx-ht*0.07).toFixed(1)+'" y="'+(y+ht-8-ph+ht*0.11)+'" width="'+(ht*0.14).toFixed(1)+'" height="'+(ph-ht*0.11).toFixed(1)+'" rx="5" fill="var(--person)"/>';}
    if(r.contact!==null&&k>=r.contact){var cx=px(r.person_um);
      s+='<circle cx="'+cx.toFixed(1)+'" cy="'+(y+ht*0.55)+'" r="'+(ht*0.3).toFixed(1)+'" fill="none" stroke="var(--line)" stroke-width="5"/>';}
    s+='<text class="dim" x="8" y="'+(y+26)+'">'+esc(label)+'</text>';
    return s;}
  var far=Math.max(r.person_um+600000,r.x[r.ticks]+300000);
  if(!closeOnly){o+=strip(0,100,-700000,far,"The aisle, to scale");}
  var cy=closeOnly?0:110,from=r.person_um-2200000;
  o+=strip(cy,130,from,r.person_um+300000,"Close-up: the last 2.5 m before the person");
  if(r.line_um!==null){o+='<text class="red" x="'+(((r.line_um-from)*w/2500000)+10).toFixed(1)+'" y="'+(cy+48)+'">stopping line</text>';}
  if(r.contact!==null&&k>=r.contact){o+='<text class="red" x="'+(w-150)+'" y="'+(cy+26)+'">contact</text>';}
  return o+'</svg>';
}
function readout(r,k){
  var t="speed "+m2(r.v[k])+" m/s";
  if(personAt(r,k)){t+=" · "+m2(r.person_um-r.x[k])+" m to the person";}
  if(r.line_um!==null){var d=r.line_um-r.x[k];
    t+=" · "+(d>=0?m2(d)+" m before the stopping line":m2(-d)+" m past the stopping line");}
  return t;
}

/* the kernel timeline: an overview of the whole run and a window around the tick */
var FILL=["var(--run)","var(--ready)","var(--wait)","var(--wait)","var(--sleep)","var(--sleep)","var(--ready)"];
var NAME=["running","ready, waiting for a CPU","waiting for a reply","waiting to be received","sleeping until its next period","waiting for a message","other"];
function firstFrom(iv,p){var a=0,b=iv.length;while(a<b){var m=(a+b)>>1;if(iv[m][1]<=p){a=m+1;}else{b=m;}}return a;}
function blockAt(r,k){var b=r.kernel.blocks;for(var i=0;i<b.length;i++){if(b[i].accept<=k&&k<b[i].reply){return b[i];}}return null;}
function lanes(r,k,w,span,both){
  var K=r.kernel,labelW=both?0:330,zw=w-labelW,ov=30,laneH=44,top=ov+52;
  var names=both?["control"]:["control","simd"],h=top+names.length*(laneH+30)+8;
  var o='<svg width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'">';
  var sc=w/((r.ticks+1)*1000);
  o+='<rect x="0" y="0" width="'+w+'" height="'+ov+'" fill="var(--sleep)"/>';
  for(var i=0;i<K.blocks.length;i++){var b=K.blocks[i];
    o+='<rect x="'+(b.from*sc).toFixed(1)+'" y="0" width="'+Math.max((b.to-b.from)*sc,4).toFixed(1)+'" height="'+ov+'" fill="var(--line)"/>';}
  var t0=Math.max(0,Math.min(k-Math.floor(span/2),r.ticks+1-span)),p0=t0*1000,p1=(t0+span)*1000;
  o+='<rect x="'+(p0*sc).toFixed(1)+'" y="0" width="'+((p1-p0)*sc).toFixed(1)+'" height="'+ov+'" fill="none" stroke="var(--ink)" stroke-width="3"/>';
  o+='<text class="dim" x="0" y="'+(ov+26)+'">Whole run, ticks 0 to '+r.ticks+'. Below: ticks '+t0+' to '+(t0+span)+'.</text>';
  var zs=zw/(p1-p0);
  for(var n=0;n<names.length;n++){
    var y=top+n*(laneH+30),iv=K.lanes[names[n]];
    if(!both){o+='<text x="0" y="'+(y+30)+'">'+(names[n]==="control"?"Controller: control thread":"Simulator (simd)")+'</text>';}
    o+='<rect x="'+labelW+'" y="'+y+'" width="'+zw+'" height="'+laneH+'" fill="var(--bg)"/>';
    for(var j=firstFrom(iv,p0);j<iv.length&&iv[j][0]<p1;j++){
      var a=Math.max(iv[j][0],p0),e=Math.min(iv[j][1],p1),st=iv[j][2];
      if(st===4||st===5){continue;}
      o+='<rect x="'+(labelW+(a-p0)*zs).toFixed(1)+'" y="'+(y+(st===0?0:laneH*0.3))+'" width="'+Math.max((e-a)*zs,1.5).toFixed(1)+'" height="'+(st===0?laneH:laneH*0.4)+'" fill="'+FILL[st]+'"/>';}
    if(names[n]==="control"){for(var q=0;q<K.blocks.length;q++){var bl=K.blocks[q];if(bl.to<=p0||bl.from>=p1){continue;}
      var bx=labelW+(Math.max(bl.from,p0)-p0)*zs,bw=(Math.min(bl.to,p1)-Math.max(bl.from,p0))*zs;
      o+='<rect x="'+bx.toFixed(1)+'" y="'+y+'" width="'+bw.toFixed(1)+'" height="'+laneH+'" fill="var(--failbar)" stroke="var(--line)" stroke-width="4"/>';
      if(bw>310){o+='<text class="onbar" x="'+(bx+10).toFixed(1)+'" y="'+(y+30)+'">blocked on the log write</text>';}}}
    for(var g=t0;g<=t0+span;g++){if(g%5===0){var gx=labelW+(g-t0)*1000*zs;
      o+='<line x1="'+gx.toFixed(1)+'" y1="'+(y+laneH)+'" x2="'+gx.toFixed(1)+'" y2="'+(y+laneH+8)+'" stroke="var(--dim)" stroke-width="3"/>';
      if(g<t0+span){o+='<text class="dim" x="'+(gx+4).toFixed(1)+'" y="'+(y+laneH+26)+'">'+g+'</text>';}}}
    var cx2=labelW+(k-t0+0.5)*1000*zs;
    o+='<line x1="'+cx2.toFixed(1)+'" y1="'+(y-4)+'" x2="'+cx2.toFixed(1)+'" y2="'+(y+laneH+4)+'" stroke="var(--ink)" stroke-width="3"/>';
  }
  return o+'</svg>';
}
function stateAt(r,name,k){var iv=r.kernel.lanes[name],p=k*1000+500,j=firstFrom(iv,p);
  return (j<iv.length&&iv[j][0]<=p)?NAME[iv[j][2]]:"not in the trace at this tick";}
function kernelText(r,k){
  var b=blockAt(r,k),t="At tick "+k+" the control thread is "+stateAt(r,"control",k)+".";
  if(b){t='<span class="FAIL">At tick '+k+' the control thread is blocked: it sent a log write of '+b.bytes+' bytes to '+esc(r.kernel.path)+
    ' in tick '+b.accept+' and gets its reply in tick '+b.reply+'.</span> simd’s own record says the same ticks.';}
  return t;
}

function column(r,both){
  var w=both?930:1880,h='<div class="col" data-row="'+r.row+'">';
  h+='<div class="cap"><b>Row '+r.row+'</b>: controller <b>'+esc(r.controller)+'</b>'+(r.mutation?' ('+esc(r.mutation)+')':'')+
     ', '+(r.log_latency>0?'slow log device (each log write is answered '+r.log_latency+' ticks later)':'log device answers at once')+'</div>';
  h+='<div class="band"><div id="aisle-'+r.row+'"></div><div class="read" id="read-'+r.row+'"></div></div>';
  var head=null;for(var i=0;i<r.rules.length;i++){if(r.rules[i].rule===r.headline){head=r.rules[i];}}
  h+='<div class="band verdict"><div class="word '+r.worst+'"><span class="shape">'+shape(r.worst)+'</span>'+r.worst+'</div>';
  h+='<div class="says"><div class="main '+(head.verdict||"INCONCLUSIVE")+'">'+esc(head.sentence)+'</div>';
  for(i=0;i<r.rules.length;i++){var q=r.rules[i];if(q.rule!==r.headline&&q.verdict==="FAIL"){h+='<div class="other">'+esc(q.sentence)+'</div>';}}
  h+='<div class="chips">';
  for(i=0;i<r.rules.length;i++){q=r.rules[i];
    h+='<span>'+q.rule+' '+esc(q.title)+': <b class="'+(q.verdict||"")+'">'+(q.verdict||"does not apply")+'</b></span>';}
  h+='</div></div>';
  if(!both&&r.chain.length){h+='<ol class="chain">';for(i=0;i<r.chain.length;i++){h+='<li>'+esc(r.chain[i])+'</li>';}h+='</ol>';}
  h+='</div>';
  h+='<div class="band"><div class="cap">QNX kernel trace of this row, on simd’s ticks</div>';
  if(r.kernel.ok){h+='<div id="lanes-'+r.row+'"></div><div class="read" id="ktext-'+r.row+'"></div>';}
  else{h+='<div class="notice">INCONCLUSIVE: the kernel trace of this row is not shown. '+esc(r.kernel.reason)+'</div>';}
  h+='</div></div>';
  return h;
}
function build(){
  var rs=shown(),both=rs.length>1,h="";
  for(var i=0;i<rs.length;i++){h+=column(rs[i],both);}
  document.getElementById("cols").innerHTML=h;
  var m=document.getElementById("modes").getElementsByTagName("button");
  for(i=0;i<m.length;i++){m[i].className=(m[i].getAttribute("data-mode")===S.mode)?"on":"";}
  var r0=rs[0];
  document.getElementById("scrub").max=r0.ticks;
  document.getElementById("jump").textContent=r0.worst==="FAIL"?"Jump to the moment it failed":"Jump to the closest moment";
  draw();
}
function draw(){
  var rs=shown(),both=rs.length>1;
  for(var i=0;i<rs.length;i++){var r=rs[i],k=Math.min(S.tick,r.ticks),w=both?902:1852;
    document.getElementById("aisle-"+r.row).innerHTML=aisle(r,k,w,both);
    document.getElementById("read-"+r.row).textContent=readout(r,k);
    if(r.kernel.ok){document.getElementById("lanes-"+r.row).innerHTML=lanes(r,k,w,both?20:30,both);
      document.getElementById("ktext-"+r.row).innerHTML=kernelText(r,k);}}
  document.getElementById("scrub").value=S.tick;
  document.getElementById("tick").textContent="tick "+S.tick+" of "+rs[0].ticks;
  try{history.replaceState(null,"","#row="+S.mode+"&tick="+S.tick);}catch(e){}
}
function setTick(k){S.tick=Math.max(0,Math.min(k,shown()[0].ticks));draw();}
function setMode(m){S.mode=m;build();}
function jump(){var r=shown()[0];if(r.jump!==null){S.play=false;setTick(r.jump);}}
function step(){if(!S.play){return;}if(S.tick>=shown()[0].ticks){S.play=false;return;}setTick(S.tick+1);setTimeout(step,33);}
function fit(){var s=Math.min(window.innerWidth/1920,window.innerHeight/1080);
  var st=document.getElementById("stage");st.style.transform="scale("+s+")";
  st.style.left=Math.max(0,(window.innerWidth-1920*s)/2)+"px";st.style.top=Math.max(0,(window.innerHeight-1080*s)/2)+"px";}
function start(){
  var mh="";for(var i=0;i<D.rows.length;i++){var r=D.rows[i];
    mh+='<button data-mode="'+r.row+'">'+r.row+': '+(r.log_latency>0?"slow log":"normal log")+'</button>';}
  if(D.rows.length>1){mh+='<button data-mode="both">both</button>';}
  document.getElementById("modes").innerHTML=mh;
  document.getElementById("modes").addEventListener("click",function(e){var m=e.target.getAttribute&&e.target.getAttribute("data-mode");if(m){setMode(m);}});
  document.getElementById("scrub").addEventListener("input",function(e){S.play=false;setTick(parseInt(e.target.value,10));});
  document.getElementById("jump").addEventListener("click",jump);
  document.getElementById("play").addEventListener("click",function(){S.play=!S.play;if(S.play){if(S.tick>=shown()[0].ticks){S.tick=0;}step();}});
  document.getElementById("open").addEventListener("click",function(){var m=document.getElementById("more");m.style.display=(m.style.display==="block")?"none":"block";});
  document.getElementById("close").addEventListener("click",function(){document.getElementById("more").style.display="none";});
  document.addEventListener("keydown",function(e){
    if(e.key===" "){e.preventDefault();document.getElementById("play").click();}
    else if(e.key==="ArrowRight"){S.play=false;setTick(S.tick+1);}
    else if(e.key==="ArrowLeft"){S.play=false;setTick(S.tick-1);}
    else if(e.key==="f"||e.key==="F"){jump();}
    else if(e.key==="b"||e.key==="B"){if(D.rows.length>1){setMode("both");}}
    else{for(var i=0;i<D.rows.length;i++){if(e.key===D.rows[i].row.slice(-1)){setMode(D.rows[i].row);}}}});
  var hsh=(window.location.hash||"").replace(/^#/,"").split("&");
  for(i=0;i<hsh.length;i++){var kv=hsh[i].split("=");
    if(kv[0]==="row"&&(kv[1]==="both"||rowOf(kv[1]).row===kv[1])){S.mode=kv[1];}
    if(kv[0]==="tick"&&/^[0-9]+$/.test(kv[1])){S.tick=parseInt(kv[1],10);}}
  window.addEventListener("resize",fit);fit();build();setTick(S.tick);
}
window.HERO={state:S,setTick:setTick,setMode:setMode,jump:jump,aisle:aisle,lanes:lanes,readout:readout,kernelText:kernelText,rowOf:rowOf};
start();
})();
"""


def esc(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def more_html(data):
    """The closed section (R68, R70 Q10): sources with their hashes, the checker's assumption list, what the page is."""
    s = data["sources"]
    out = ['<button id="close">Close</button><h2>Sources</h2>',
           "<p>Plant trace recorded by simd: run <b>%s</b>, serial.log sha256 <code>%s</code>, deploy manifest sha256 "
           "<code>%s</code>.</p>" % (esc(data["run"]), s["serial_log"], s["manifest"]),
           "<p>Verdict by the checker%s, from its JSON reports of this run. The page computes no verdict; the large "
           "word of a row is the worst of the checker's rule verdicts for it.</p>" % (
               ", " + esc(data["checker"]) if data["checker"] else ""),
           "<p>Kernel events recorded by QNX tracelogger, decoded by QNX traceprinter (sha256 <code>%s</code>), aligned "
           "to simd's ticks by host/ktrace.py. The blocked interval is shown only where the kernel trace and simd's "
           "own LOG lines agree.</p>" % s["traceprinter"]]
    for r in data["rows"]:
        k = r["kernel"]
        out.append("<h2>Row %s: %s%s, %s</h2>" % (esc(r["row"]), esc(r["controller"]),
                                                  " (%s)" % esc(r["mutation"]) if r["mutation"] else "",
                                                  esc(r["scenario"])))
        if k["ok"]:
            out.append("<p>Kernel trace file sha256 <code>%s</code>; decoded text (filtered) sha256 <code>%s</code>; "
                       "tracelogger sha256 <code>%s</code>.</p>" % (k["sha"]["kev"], k["sha"]["decoded_text"],
                                                                    k["sha"]["tracelogger"]))
            out.append("<p>%s</p>" % "<br>".join(esc(n) for n in k["notes"]))
        else:
            out.append("<p>INCONCLUSIVE: the kernel trace of this row is not shown. %s</p>" % esc(k["reason"]))
        if r["line_um"] is not None:
            out.append("<p>Stopping line: past this point a robot at %d mm/s can no longer stop in time by the "
                       "checker's rule K2 (placed from the checker's K2 numbers at tick %d). It is the line for that "
                       "one speed.</p>" % (r["line_v"] // 1000, r["line_tick"]))
        out.append("<p>Every tick and time on this page is %s:</p><ul>%s</ul>" % (
            esc(r["timing"]), "".join("<li>%s: <code>%s</code></li>" % (esc(n), esc(v)) for n, v in r["assumptions"])))
    out.append("<h2>What this is</h2><p>A test of software against a simplified one-dimensional software-in-the-loop "
               "test plant, in emulation. A verdict says what happened in this one recorded run. It says nothing about "
               "a real robot, and a PASS never reaches beyond the run it was given.</p>")
    return "".join(out)


def build_html(data):
    first = data["rows"][0]
    title = "Crash-test of %s%s" % (first["controller"], " (%s)" % first["mutation"] if first["mutation"] else "")
    blob = json.dumps(data, sort_keys=True, separators=(",", ":")).replace("</", "<\\/")
    css = CSS % {"vars": "".join("--%s:%s;" % kv for kv in sorted(PALETTE.items()))}
    foot = ("Plant trace recorded by simd · verdict by the checker%s · kernel events recorded by QNX "
            "tracelogger, decoded by QNX traceprinter · %s (%s, %s) · <a id=\"open\">Sources and assumptions</a>"
            % (", " + esc(data["checker"]) if data["checker"] else "", esc(first["timing"]),
               esc(data["sources"]["qemu"].replace("QEMU emulator version ", "QEMU ").split(" (")[0]),
               esc(data["sources"]["accelerator"].upper())))
    return ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<title>%s</title><style>%s</style></head>\n<body><div id=\"stage\">"
            "<div id=\"head\"><div id=\"title\">%s</div>"
            "<div id=\"sub\">The robot’s motion, the checker’s verdict and the QNX kernel trace of one "
            "recorded run, on the same tick.</div><div id=\"modes\"></div></div>"
            "<div id=\"cols\"></div>"
            "<div id=\"bar\"><button id=\"play\">Play / pause</button><input id=\"scrub\" type=\"range\" min=\"0\" "
            "max=\"%d\" value=\"0\" step=\"1\"><span id=\"tick\"></span><button id=\"jump\">Jump</button></div>"
            "<div id=\"foot\">%s</div><div id=\"more\">%s</div></div>\n"
            "<script>var DATA=%s;</script>\n<script>%s</script></body></html>\n"
            % (esc(title), css, esc(title), first["ticks"], foot, more_html(data), blob, JS))


def main(argv):
    ap = argparse.ArgumentParser(description="The hero page of one traced lab run.", allow_abbrev=False)
    ap.add_argument("--run", required=True)
    ap.add_argument("--rows", required=True)
    ap.add_argument("--verdicts", required=True)
    ap.add_argument("--timeline", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--checker-label", default="")
    a = ap.parse_args(argv)
    rows = a.rows.split(",")
    if not all(re.fullmatch(r"[A-Za-z0-9-]{1,24}", r) for r in rows) or len(set(rows)) != len(rows) or \
            not re.fullmatch(r"[A-Za-z0-9 ._-]{0,40}", a.checker_label):
        ap.error("--rows needs distinct row labels separated by commas; --checker-label plain text")
    try:
        html = build_html(load(a.run, rows, a.verdicts, a.timeline, a.checker_label))
    except Refused as e:
        print("hero_page: %s" % e)
        return 2
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        f.write(html)
    print("wrote %s (%d bytes, sha256 %s)" % (os.path.basename(a.out), len(html.encode("utf-8")),
                                             sha256(html.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
