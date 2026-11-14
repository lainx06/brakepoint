// T-05 (ruling R78, Q78-4): run the hero page's own script without a browser. It loads the two <script> blocks of a
// generated page into a made-up document that records what the script writes, drives the page through every tick
// of every mode, the keys, the scrubber, the speeds and the demo sequence, and prints what it saw as one JSON
// object. It judges nothing: tests/hero/test_hero_frames.py compares the output with values it recomputes from
// the evidence files. It says nothing about how the page looks.
//
//   nodejs tests/hero/hero_frames.js PAGE.html > frames.json
"use strict";
const fs = require("fs");
const vm = require("vm");
const crypto = require("crypto");

const html = fs.readFileSync(process.argv[2], "utf8");
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
const HIDDEN = { ev: true, more: true };   // the evidence panel (whole-run record), closed unless asked for

function load(hash) {
  const els = {};
  const listeners = {};
  const raf = [];
  function el(id) {
    if (!els[id]) {
      els[id] = {
        id: id, innerHTML: "", textContent: "", value: "", max: "", className: "", style: {}, handlers: {},
        addEventListener: function (name, fn) { this.handlers[name] = fn; },
        click: function () { if (this.handlers.click) { this.handlers.click({ target: this }); } },
        getAttribute: function () { return null; },
        getElementsByTagName: function () { return []; },
      };
    }
    return els[id];
  }
  const sandbox = {
    document: { getElementById: el, addEventListener: function (n, fn) { listeners[n] = fn; } },
    window: {
      innerWidth: 1920, innerHeight: 1080, location: { hash: hash }, addEventListener: function () {},
      requestAnimationFrame: function (fn) { raf.push(fn); return raf.length; },
    },
    history: { replaceState: function (a, b, url) { sandbox.window.location.hash = url; } },
    setTimeout: function () {},
    console: console,
  };
  vm.createContext(sandbox);
  let error = "";
  try {
    for (const s of scripts) { vm.runInContext(s, sandbox); }
  } catch (e) { error = String(e && e.stack || e); }
  return {
    els: els, hero: sandbox.window.HERO, data: sandbox.DATA, win: sandbox.window, error: error, raf: raf,
    key: function (k) { if (listeners.keydown) { listeners.keydown({ key: k, preventDefault: function () {} }); } },
    click: function (id, attr, value) {   // a click on a child of `id` that carries attribute attr=value
      const h = els[id] && els[id].handlers.click;
      if (h) { h({ target: { getAttribute: function (n) { return n === attr ? value : null; } } }); }
    },
    frameStep: function (ts) {            // one display frame: every callback asked for so far runs once, with ts
      const batch = raf.splice(0, raf.length);
      for (const fn of batch) { fn(ts); }
      return batch.length > 0;
    },
  };
}

function tags(text, key) {   // the attributes of every element carrying data-k="key", and the text right after it
  const out = [];
  const re = new RegExp('<\\w+([^>]*\\sdata-k="' + key + '"[^>]*)>([^<]*)(?:<text[^>]*>([^<]*))?', "g");
  let m;
  while ((m = re.exec(text)) !== null) {
    const a = {};
    const ar = /([\w-]+)="([^"]*)"/g;
    let x;
    while ((x = ar.exec(m[1])) !== null) { a[x[1]] = x[2]; }
    a.text = m[2];
    a.next = m[3] === undefined ? null : m[3];
    out.push(a);
  }
  return out;
}
function plain(s) { return String(s).replace(/<[^>]*>/g, " ").replace(/&amp;/g, "&").replace(/&quot;/g, '"'); }
function num(a, name) { return a && a[name] !== undefined ? parseFloat(a[name]) : null; }

// An element the script made by writing HTML (its id holds a row label, like scene-C7) is part of the document only
// while some element's HTML still names it: a browser drops it when that HTML is replaced (a change of mode).
function live(p) {
  const all = Object.keys(p.els).map((id) => p.els[id].innerHTML).join("\n");
  return Object.keys(p.els).sort().filter((id) => id.indexOf("-") < 0 || all.includes('id="' + id + '"'));
}
function visible(p) {   // every piece of text the script has put on the main view
  let t = "";
  for (const id of live(p)) {
    if (!HIDDEN[id]) { t += " " + plain(p.els[id].innerHTML) + " " + p.els[id].textContent; }
  }
  return t.replace(/\s+/g, " ");
}
function digest(p) {
  const h = crypto.createHash("sha256");
  for (const id of live(p)) {
    const e = p.els[id];
    h.update(id + "\u0000" + e.innerHTML + "\u0000" + e.textContent + "\u0000" + e.className + "\u0000" + e.value + "\u0001");
  }
  return h.digest("hex");
}
function seen(p, rows, lanes) {   // what the made-up document holds now
  const g = function (id) { return p.els[id] || { innerHTML: "", textContent: "", className: "" }; };
  const tr = g("tsvg").innerHTML;
  const out = {
    rows: {}, text: visible(p), finding: plain(g("finding").innerHTML).replace(/\s+/g, " ").trim(),
    strips: [...g("final").innerHTML.matchAll(/data-text="([^"]*)"/g)].map((m) => plain(m[1])),
    final_on: g("final").className, closing: (g("final").innerHTML.match(/class="closing">([^<]*)/) || [null, ""])[1],
    whole_run_label: g("final").innerHTML.includes("Whole-run result"),
    waits: tags(tr, "wait").map((a) => [a["data-row"], num(a, "data-from"), num(a, "data-to"), num(a, "x"), num(a, "width")]),
    brackets: tags(tr, "bracket").map((a) => [a["data-row"], a.text]),
    flags: tags(tr, "flag").map((a) => [a["data-row"], num(a, "data-tick"), a.text]),
    playhead: num(tags(tr, "playhead")[0], "data-x"),
    nocover: tags(tr, "nocover").map((a) => [a["data-row"], a["data-l"], num(a, "data-to")]),
    marks: tags(g("scrubsvg").innerHTML, "mark").map((a) => num(a, "data-tick")),
    faults: tags(g("scrubsvg").innerHTML, "fault").map((a) => [num(a, "data-tick"), a.text]),
    ctick: g("ctick").textContent, csec: g("csec").textContent, pace: g("pace").textContent, play: g("play").textContent,
    ev: g("ev").className, scrub: String(g("scrub").value), hash: p.win.location.hash,
    trace_has_wait_words: /failbar|blocked on the log write|waiting for log reply|data-k="wait"/.test(tr + g("lanes-C7").innerHTML),
  };
  for (const row of rows) {
    const sc = g("scene-" + row).innerHTML;
    const robot = tags(sc, "robot")[0];
    const gap = tags(sc, "gap")[0];
    const marker = tags(sc, "marker")[0];
    out.rows[row] = {
      front: num(robot, "data-front"), x: num(robot, "x"), width: num(robot, "width"),
      person: num(tags(sc, "person")[0], "data-x"), contact: num(tags(sc, "contact")[0], "data-x"),
      gap: gap ? [num(gap, "data-x1"), num(gap, "data-x2"), gap.next] : null,
      marker: marker ? [num(marker, "data-x"), parseInt(marker["data-passed"], 10), marker.next] : null,
      speed: g("spd-" + row).textContent, gap_text: g("gap-" + row).textContent, gap_class: g("gap-" + row).className,
      lev: g("lev-" + row).textContent,
    };
    if (lanes) {
      out.rows[row].lane = tags(tr, "iv").filter((a) => a["data-row"] === row && a["data-l"] === "c")
        .map((a) => [parseInt(a["data-c"], 10), num(a, "data-from"), num(a, "data-to"), num(a, "x"), num(a, "width")]);
    }
  }
  return out;
}

const out = { scripts: scripts.length, node: process.version, error: "", api: {}, modes: {}, backward: {}, jumps: {} };
let p = load("");
out.error = p.error;
const H = p.hero || {};
const D = p.data || { rows: [] };
out.api = { frame: typeof H.frame === "function", tickAt: typeof H.tickAt === "function", setTick: typeof H.setTick === "function" };
out.geom = H.geom || null;
out.data_geom = D.geom || null;
out.start = { mode: H.state && H.state.mode, tick: H.state && H.state.tick };
const ROWS = D.rows.map((r) => r.row);
const TICKS = D.rows.length ? D.rows[0].ticks : 0;
const MODES = ROWS.concat(ROWS.length > 1 ? ["both"] : []);
function rowsOf(mode) { return mode === "both" ? ROWS : [mode]; }
function wantLanes(k) { return k % 20 === 0 || (k >= 495 && k <= 520) || k < 14; }

// every tick of every mode, forward: the frame the script computes and what it wrote
const forward = {};
for (const mode of MODES) {
  const rec = { frames: [], seen: [], threw: "" };
  try {
    H.setMode(mode);
    for (let k = 0; k <= TICKS; k++) {
      H.setTick(k);
      rec.frames.push(out.api.frame ? H.frame(mode, k) : null);
      rec.seen.push(seen(p, rowsOf(mode), wantLanes(k)));
      forward[mode + ":" + k] = digest(p);
    }
  } catch (e) { rec.threw = String(e && e.stack || e); }
  out.modes[mode] = rec;
}
// the same ticks backward, and a fixed list of jumps: the document must hold exactly what the forward pass left
for (const mode of MODES) {
  const rec = { compared: 0, different: [], threw: "" };
  try {
    H.setMode(mode);
    for (let k = TICKS; k >= 0; k--) {
      H.setTick(k);
      rec.compared += 1;
      if (digest(p) !== forward[mode + ":" + k]) { rec.different.push(k); }
    }
  } catch (e) { rec.threw = String(e && e.stack || e); }
  out.backward[mode] = rec;
}
{
  const rec = { compared: 0, different: [], threw: "" };
  const list = [[MODES[0], 700], ["both", 510], [MODES[0], 3], [ROWS[ROWS.length - 1], 594], ["both", 0], [MODES[0], 510],
    [ROWS[ROWS.length - 1], 499], ["both", 700], [MODES[0], 505], [MODES[0], 514], ["both", 300], [MODES[0], 0]];
  try {
    for (const [mode, k] of list) {
      if (MODES.indexOf(mode) < 0) { continue; }
      H.setMode(mode);
      H.setTick(k);
      rec.compared += 1;
      if (digest(p) !== forward[mode + ":" + k]) { rec.different.push([mode, k]); }
    }
  } catch (e) { rec.threw = String(e && e.stack || e); }
  out.jumps = rec;
}

// the playback schedule as a table, one entry per millisecond
out.demo = { steps: D.demo ? D.demo.steps : null, ticks: null, paces: null, total: null };
if (out.api.tickAt && D.demo) {
  out.demo.total = H.total(D.demo.steps);
  out.demo.ticks = [];
  out.demo.paces = [];
  for (let ms = 0; ms <= out.demo.total + 500; ms++) {
    out.demo.ticks.push(H.tickAt(D.demo.steps, ms));
    out.demo.paces.push(H.paceAt(D.demo.steps, ms));
  }
  out.demo.half = [H.tickAt(D.demo.steps, 4999.5), H.tickAt(D.demo.steps, 5000.25), H.tickAt(D.demo.steps, -3)];
}

// the D key, driven by a made-up animation-frame clock with uneven steps (16.7 ms, 3 ms, 41 ms, 250 ms ...)
function drive(press, stepsMs, start) {
  const rec = { frames: [], threw: "" };
  try {
    press();
    let ts = start;
    let i = 0;
    let guard = 0;
    while (p.frameStep(ts) && guard < 200000) {
      rec.frames.push([ts - start, p.hero.state.tick, p.hero.state.mode, p.els.pace ? p.els.pace.textContent : "",
        p.hero.state.play ? 1 : 0, p.els.ctick ? p.els.ctick.textContent : ""]);
      ts += stepsMs[i % stepsMs.length];
      i += 1;
      guard += 1;
    }
  } catch (e) { rec.threw = String(e && e.stack || e); }
  rec.end = { tick: p.hero && p.hero.state.tick, play: p.hero && p.hero.state.play ? 1 : 0, mode: p.hero && p.hero.state.mode,
    pending: p.raf.length };
  return rec;
}
p = load("#row=" + (ROWS[ROWS.length - 1] || "") + "&tick=120");
out.fragment = { mode: p.hero && p.hero.state.mode, tick: p.hero && p.hero.state.tick };
out.demo_key = drive(function () { p.key("d"); }, [16.7, 3, 41, 16.7, 16.7, 250, 7.3], 1000.5);
// the E key in the middle of a demo: the panel opens, the clock is not touched
p = load("");
{
  const rec = { before: null, after: null, ev: [], frames: [] };
  try {
    p.key("D");
    let ts = 50;
    for (let i = 0; i < 400; i++) { p.frameStep(ts); ts += 16; }
    rec.before = [p.hero.state.tick, p.hero.state.play ? 1 : 0];
    p.key("e");
    rec.ev.push(p.els.ev.className);
    rec.after = [p.hero.state.tick, p.hero.state.play ? 1 : 0];
    p.frameStep(ts);
    rec.frames.push([ts - 50, p.hero.state.tick]);
    p.key("E");
    rec.ev.push(p.els.ev.className);
  } catch (e) { rec.threw = String(e && e.stack || e); }
  out.evidence_key = rec;
}
// play, pause, the three speeds, the scrubber, the keys
p = load("");
{
  const rec = { threw: "" };
  try {
    p.hero.setMode(ROWS[0]);
    p.hero.setTick(100);
    rec.speed_labels = [...(p.els.speeds.innerHTML.matchAll(/<button[^>]*>([^<]*)/g))].map((m) => plain(m[1]));
    rec.mode_labels = [...(p.els.modes.innerHTML.matchAll(/<button[^>]*>([^<]*)/g))].map((m) => plain(m[1]));
    p.els.play.click();
    rec.play = [];
    let ts = 10;
    for (let i = 0; i < 6; i++) { p.frameStep(ts); rec.play.push([ts - 10, p.hero.state.tick, p.els.pace.textContent]); ts += 25; }
    p.els.play.click();                       // pause
    rec.paused = [p.hero.state.tick, p.hero.state.play ? 1 : 0, p.els.pace.textContent, p.raf.length];
    p.frameStep(ts + 5000);                   // a late frame after the pause must not move the clock
    rec.after_pause = p.hero.state.tick;
    p.click("speeds", "data-speed", "2");     // 0.05x
    p.key(" ");
    rec.slow = [];
    ts = 77;
    for (let i = 0; i < 6; i++) { p.frameStep(ts); rec.slow.push([ts - 77, p.hero.state.tick, p.els.pace.textContent]); ts += 150; }
    p.click("speeds", "data-speed", "1");     // 0.25x while playing: goes on from the displayed tick
    rec.switched = p.hero.state.tick;
    rec.quarter = [];
    ts = 3;
    for (let i = 0; i < 5; i++) { p.frameStep(ts); rec.quarter.push([ts - 3, p.hero.state.tick, p.els.pace.textContent]); ts += 100; }
    p.els.scrub.handlers.input({ target: { value: "333" } });
    rec.scrub = [p.hero.state.tick, p.hero.state.play ? 1 : 0, p.win.location.hash];
    p.key("ArrowRight"); p.key("ArrowRight"); p.key("ArrowLeft");
    rec.arrows = p.hero.state.tick;
    p.key("6"); rec.key6 = p.hero.state.mode;
    p.key("b"); rec.keyb = p.hero.state.mode;
    p.key("7"); rec.key7 = p.hero.state.mode;
    p.key("f"); rec.keyf = p.hero.state.tick;
    p.click("modes", "data-mode", "both"); rec.click_both = p.hero.state.mode;
    p.hero.setTick(TICKS);
    p.els.play.click();                       // play at the end starts again from tick 0
    p.frameStep(5);
    rec.replay = [p.hero.state.tick, p.hero.state.play ? 1 : 0];
  } catch (e) { rec.threw = String(e && e.stack || e); }
  out.controls = rec;
}
p = load("#row=XX&tick=9999");
out.clamped = { mode: p.hero && p.hero.state.mode, tick: p.hero && p.hero.state.tick };

process.stdout.write(JSON.stringify(out));
