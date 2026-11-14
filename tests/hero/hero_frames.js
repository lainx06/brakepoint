// T-05 (rulings R78 Q78-4 and R81): run the hero page's own script without a browser. It loads the two <script>
// blocks of a generated page into a made-up document, asks the page for its display list (every text, line and
// shape of a frame, with its region) at every cycle of every view, drives the keys, the buttons, the scrubber, the
// speeds and the demo sequence, and prints what it saw as one JSON object. It judges nothing:
// tests/hero/test_hero_frames.py compares the output with values it works out again from the evidence files. It
// says nothing about how the page looks.
//
//   nodejs tests/hero/hero_frames.js PAGE.html > frames.json
//   nodejs tests/hero/hero_frames.js PAGE.html '[["single","C7",510,""], ...]' OUT.json   only these display lists
"use strict";
const fs = require("fs");
const vm = require("vm");
const crypto = require("crypto");

const html = fs.readFileSync(process.argv[2], "utf8");
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);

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
    key: function (k, shift) { if (listeners.keydown) { listeners.keydown({ key: k, shiftKey: !!shift, preventDefault: function () {} }); } },
    frameStep: function (ts) {            // one display frame: every callback asked for so far runs once, with ts
      const batch = raf.splice(0, raf.length);
      for (const fn of batch) { fn(ts); }
      return batch.length > 0;
    },
  };
}
function plain(s) { return String(s).replace(/<[^>]*>/g, " ").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/\s+/g, " ").trim(); }
function digest(p) {                       // everything the made-up document holds
  const h = crypto.createHash("sha256");
  for (const id of Object.keys(p.els).sort()) {
    const e = p.els[id];
    h.update(id + "\u0000" + e.innerHTML + "\u0000" + e.textContent + "\u0000" + e.className + "\u0000" + e.value + "\u0001");
  }
  return h.digest("hex");
}
function dom(p) {                          // what the buttons and the drawing area say now
  const g = function (id) { return p.els[id] || { innerHTML: "", className: "", value: "" }; };
  const d = g("draw").innerHTML;
  const out = {
    stage: g("stage").className, play: plain(g("play").innerHTML), play_class: g("play").className, scrub: String(g("scrub").value),
    hash: p.win.location.hash, texts: (d.match(/<text /g) || []).length, shapes: (d.match(/<(rect|line|polygon|polyline|circle) /g) || []).length,
    tabs: {}, speeds: [],
  };
  for (const id of Object.keys(p.els)) {
    if (id.indexOf("tab-") === 0) { out.tabs[id] = p.els[id].className; }
    if (id.indexOf("sp-") === 0) { out.speeds[parseInt(id.slice(3), 10)] = p.els[id].className; }
  }
  return out;
}
// the items a test reads at every cycle (the rest only on the sampled cycles)
const SMALL = { robot: 1, ghost: 1, person: 1, beam_end: 1, beam: 1, marker: 1, marker_label: 1, marker_crossed: 1, gap_line: 1, gap_tick: 1,
  gap_value: 1, gap_unit: 1, gap: 1, gap_none: 1, gap_label: 1, speed: 1, braking: 1, lidar: 1, headline: 1, explain: 1, callout: 1,
  callout_label: 1, callout_msg: 1, ev_row: 1, ev_msg: 1, ev_bar: 1, flag: 1, flag_tick: 1, flag_plate: 1, cursor: 1, future: 1, clock_cycle: 1,
  clock_sec: 1, clock_unit: 1, plate_speed: 1, plate_speed_v: 1, plate_speed_s: 1, plate_marker: 1, plate_gap: 1, scrub_mark: 1,
  scrub_cluster: 1, scrub_thumb: 1, scrub_played: 1, ghost_label: 1, scene_label: 1, verdict: 1, demo_label: 1, gap_caption: 1, run_label: 1 };
function sampled(k) { return k % 10 === 0 || (k >= 495 && k <= 520) || k < 14 || (k >= 590 && k <= 600) || k === 302 || k === 301; }

const out = { scripts: scripts.length, node: process.version, error: "", api: {}, views: {}, backward: {}, jumps: {} };
let p = load("");
out.error = p.error;
const H = p.hero || {};
const D = p.data || { rows: [] };
out.api = { items: typeof H.items === "function", tickAt: typeof H.tickAt === "function", setTick: typeof H.setTick === "function" };
if (process.argv[3]) {
  // written to a file: a process that exits right after a large write to a pipe can lose the end of it
  fs.writeFileSync(process.argv[4], JSON.stringify({ error: p.error, lists: JSON.parse(process.argv[3]).map((q) => H.items(q[0], q[1], q[2], q[3])) }));
  process.exit(0);
}
out.regions = D.regions || null;
out.geom = D.geom || null;
out.window = D.window || null;
out.footer = D.footer || null;
out.start = { state: H.state ? JSON.parse(JSON.stringify(H.state)) : null, dom: dom(p) };
out.est = out.api.items ? [H.est("Crash-Test Lab", 32, false, true), H.est("2.00", 56, true, true), H.est("iIl mW 09", 20, false, false)] : null;
const ROWS = D.rows.map((r) => r.row);
const TICKS = D.rows.length ? D.rows[0].ticks : 0;
const VIEWS = ROWS.map((r) => ["single", r]).concat(ROWS.length > 1 ? [["both", "both"]] : []);

// every cycle of every view: the display list the script computes (a function of view, mode and cycle only)
for (const [view, mode] of VIEWS) {
  const rec = { small: [], full: {}, frames: [], threw: "" };
  try {
    for (let k = 0; k <= TICKS; k++) {
      const L = H.items(view, mode, k, "");
      rec.small.push(L.filter((it) => SMALL[it.k]));
      rec.frames.push(H.frame(view, mode, k));
      if (sampled(k)) { rec.full[k] = L; }
    }
  } catch (e) { rec.threw = String(e && e.stack || e); }
  out.views[mode] = rec;
}
out.results = { list: null, frame: null, threw: "" };
out.card = { list: null, threw: "" };
try { out.results.list = H.items("results", "both", TICKS, ""); out.results.frame = H.frame("results", "both", TICKS); } catch (e) { out.results.threw = String(e && e.stack || e); }
try { out.card.list = H.items("single", ROWS[0], 0, "A title card."); } catch (e) { out.card.threw = String(e && e.stack || e); }

// through the page's own controls: forward, then backward, then a list of jumps; the document must hold the same
const forward = {};
for (const [view, mode] of VIEWS) {
  const rec = { compared: 0, different: [], threw: "", doms: {} };
  try {
    H.setMode(mode);
    for (let k = 0; k <= TICKS; k++) { H.setTick(k); forward[mode + ":" + k] = digest(p); if (k % 100 === 10) { rec.doms[k] = dom(p); } }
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
  const modes = VIEWS.map((v) => v[1]);
  const list = [[modes[0], 700], ["both", 510], [modes[0], 3], [modes[modes.length > 1 ? 1 : 0], 594], ["both", 0], [modes[0], 510],
    [modes[modes.length > 1 ? 1 : 0], 499], ["both", 700], [modes[0], 505], [modes[0], 514], ["both", 300], [modes[0], 0]];
  try {
    for (const [mode, k] of list) {
      if (modes.indexOf(mode) < 0) { continue; }
      H.setMode(mode);
      H.setTick(k);
      rec.compared += 1;
      if (digest(p) !== forward[mode + ":" + k]) { rec.different.push([mode, k]); }
    }
  } catch (e) { rec.threw = String(e && e.stack || e); }
  out.jumps = rec;
}

// the demo schedule as a table, one entry per millisecond
out.demo = { steps: D.demo ? D.demo.steps : null, ticks: null, paces: null, cards: null, total: null };
if (out.api.tickAt && D.demo) {
  out.demo.total = H.total(D.demo.steps);
  out.demo.ticks = [];
  out.demo.paces = [];
  out.demo.cards = [];
  for (let ms = 0; ms <= out.demo.total + 500; ms++) {
    out.demo.ticks.push(H.tickAt(D.demo.steps, ms));
    out.demo.paces.push(H.paceAt(D.demo.steps, ms));
    out.demo.cards.push(typeof H.cardAt === "function" && H.cardAt(D.demo.steps, ms) ? 1 : 0);   // a page without a title card
  }
  out.demo.half = [H.tickAt(D.demo.steps, 6999.5), H.tickAt(D.demo.steps, 7000.25), H.tickAt(D.demo.steps, -3)];
}
function snap() {
  if (!p.hero || typeof p.hero.items !== "function") { return { threw: "the page has no display list" }; }
  const L = p.hero.items(p.hero.state.view === "results" ? "results" : (p.hero.state.mode === "both" ? "both" : "single"), p.hero.state.mode, p.hero.state.tick, p.hero.state.card);
  const t = function (k) { const it = L.filter((q) => q.k === k)[0]; return it ? it.s : null; };
  return { tick: p.hero.state.tick, mode: p.hero.state.mode, view: p.hero.state.view, play: p.hero.state.play ? 1 : 0, demo: p.hero.state.demo ? 1 : 0,
    card: t("card_text"), card_label: t("card_label"), demo_label: t("demo_label"), clock: t("clock_cycle"), stage: p.els.stage.className,
    speeds: dom(p).speeds, playtext: plain(p.els.play.innerHTML), drawn_card: p.els.draw.innerHTML.includes("TITLE CARD") ? 1 : 0 };
}
// the D key, driven by a made-up animation-frame clock with uneven steps
function drive(press, stepsMs, start, limit) {
  const rec = { frames: [], threw: "" };
  try {
    press();
    let ts = start;
    let i = 0;
    while (p.frameStep(ts) && i < (limit || 200000)) {
      const s = snap();
      rec.frames.push([ts - start, s.tick, s.mode, s.view, s.play, s.demo, s.card ? 1 : 0, s.demo_label ? 1 : 0, s.clock, s.card_label, s.drawn_card]);
      ts += stepsMs[i % stepsMs.length];
      i += 1;
    }
  } catch (e) { rec.threw = String(e && e.stack || e); }
  rec.end = snap();
  rec.pending = p.raf.length;
  return rec;
}
p = load("#row=" + (ROWS[ROWS.length - 1] || "") + "&cycle=120");
out.fragment = snap();
out.demo_key = drive(function () { p.key("d"); }, [16.7, 3, 41, 16.7, 16.7, 250, 7.3], 1000.5);
// the E key in the middle of a demo: the panel opens, the clock is not touched
p = load("");
{
  const rec = { before: null, after: null, stage: [], frames: [], threw: "" };
  try {
    p.key("D");
    let ts = 50;
    for (let i = 0; i < 500; i++) { p.frameStep(ts); ts += 16; }
    rec.before = [p.hero.state.tick, p.hero.state.play ? 1 : 0];
    p.key("e");
    rec.stage.push(p.els.stage.className);
    rec.after = [p.hero.state.tick, p.hero.state.play ? 1 : 0];
    p.frameStep(ts);
    rec.frames.push([ts - 50, p.hero.state.tick]);
    p.key("E");
    rec.stage.push(p.els.stage.className);
  } catch (e) { rec.threw = String(e && e.stack || e); }
  out.evidence_key = rec;
}
// the opening frame, play, pause, the speeds, the scrubber, the keys, Results
p = load("");
{
  const rec = { threw: "" };
  try {
    rec.opening = snap();
    p.els.play.click();                       // in the untouched opening frame Play starts from the first cycle
    rec.play = [];
    let ts = 10;
    for (let i = 0; i < 6; i++) { p.frameStep(ts); rec.play.push([ts - 10, p.hero.state.tick, snap().speeds.join("|")]); ts += 25; }
    p.els.play.click();                       // pause
    rec.paused = snap();
    p.frameStep(ts + 5000);                   // a late frame after the pause must not move the clock
    rec.after_pause = p.hero.state.tick;
    p.els["sp-2"].click();                    // 0.05x
    p.key(" ");                               // play goes on from the displayed cycle
    rec.slow = [];
    ts = 77;
    for (let i = 0; i < 6; i++) { p.frameStep(ts); rec.slow.push([ts - 77, p.hero.state.tick, snap().speeds.join("|")]); ts += 150; }
    p.els["sp-1"].click();                    // 0.25x while playing: goes on from the displayed cycle
    rec.switched = p.hero.state.tick;
    rec.quarter = [];
    ts = 3;
    for (let i = 0; i < 5; i++) { p.frameStep(ts); rec.quarter.push([ts - 3, p.hero.state.tick]); ts += 100; }
    p.els.scrub.handlers.input({ target: { value: "333" } });
    rec.scrub = [p.hero.state.tick, p.hero.state.play ? 1 : 0, p.win.location.hash];
    p.key("ArrowRight"); p.key("ArrowRight"); p.key("ArrowLeft");
    rec.arrows = p.hero.state.tick;
    p.key("ArrowRight", true); p.key("ArrowRight", true); p.key("ArrowLeft", true);
    rec.shift = p.hero.state.tick;
    p.key("End"); rec.end_key = [p.hero.state.tick, p.hero.state.view];
    p.key("Home"); rec.home_key = p.hero.state.tick;
    p.key("6"); rec.key6 = p.hero.state.mode;
    p.key("b"); rec.keyb = p.hero.state.mode;
    p.key("7"); rec.key7 = p.hero.state.mode;
    p.key("f"); rec.keyf = p.hero.state.tick;
    p.els["tab-both"].click(); rec.tab_both = [p.hero.state.mode, dom(p).tabs];
    p.els["tab-1"].click(); rec.tab_1 = [p.hero.state.mode, dom(p).tabs];
    p.els.allev.click(); rec.allev = p.els.stage.className;
    p.els.close.click(); rec.closed = p.els.stage.className;
    p.els.evbtn.click(); rec.evbtn = p.els.stage.className;
    p.els.results.click(); rec.results_btn = snap();
    p.key("ArrowLeft"); rec.leave_results = snap();    // scrubbing leaves Results for Both at the chosen cycle
    p.hero.setMode(ROWS[0]);
    p.hero.setTick(TICKS - 3);
    p.els["sp-0"].click();
    p.els.play.click();
    ts = 5;
    rec.to_end = [];
    for (let i = 0; i < 8 && p.frameStep(ts); i++) { rec.to_end.push([ts - 5, p.hero.state.tick, p.hero.state.view, p.hero.state.play ? 1 : 0]); ts += 20; }
    rec.at_end = snap();                      // playback reaching the last cycle shows Results
    rec.at_end_hash = p.win.location.hash;
    p.els.play.click();                       // play from Results starts again from the first cycle
    p.frameStep(5);
    rec.replay = snap();
  } catch (e) { rec.threw = String(e && e.stack || e); }
  out.controls = rec;
}
p = load("#row=XX&cycle=9999");
out.clamped = snap();
p = load("#row=both&cycle=700&view=results");
out.results_fragment = snap();

process.stdout.write(JSON.stringify(out));
