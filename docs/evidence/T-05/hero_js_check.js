// T-05: run the hero page's own script without a browser (no rendering: this machine has none). It loads the two
// <script> blocks of the generated file into a made-up document that records what the script writes, then drives
// the page through its controls and checks what it drew. It says nothing about how the page looks.
//
//   nodejs docs/evidence/T-05/hero_js_check.js docs/evidence/T-05/hero/hero.html
// Prints one CHECK line per item. Exit 0 if every check passed.
"use strict";
const fs = require("fs");
const vm = require("vm");

const html = fs.readFileSync(process.argv[2], "utf8");
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
let failed = 0;
function check(ok, text) {
  console.log("CHECK " + (ok ? "PASS" : "FAIL") + " " + text);
  if (!ok) { failed += 1; }
}

function load(hash) {
  const els = {};
  const listeners = {};
  function el(id) {
    if (!els[id]) {
      els[id] = {
        id: id, innerHTML: "", textContent: "", value: "", max: "", className: "", style: {},
        handlers: {},
        addEventListener: function (name, fn) { this.handlers[name] = fn; },
        click: function () { if (this.handlers.click) { this.handlers.click({ target: this }); } },
        getAttribute: function () { return null; },
        getElementsByTagName: function () {
          const out = [];
          const re = /<button data-mode="([^"]+)">/g;
          let m;
          while ((m = re.exec(this.innerHTML)) !== null) {
            const mode = m[1];
            out.push({ className: "", getAttribute: function () { return mode; } });
          }
          return out;
        },
      };
    }
    return els[id];
  }
  const sandbox = {
    document: { getElementById: el, addEventListener: function (n, fn) { listeners[n] = fn; } },
    window: { innerWidth: 1920, innerHeight: 1080, location: { hash: hash }, addEventListener: function () {} },
    history: { replaceState: function (a, b, url) { sandbox.window.location.hash = url; } },
    setTimeout: function () {},
    console: console,
  };
  vm.createContext(sandbox);
  for (const s of scripts) { vm.runInContext(s, sandbox); }
  return { els: els, hero: sandbox.window.HERO, data: sandbox.DATA, keys: listeners.keydown, win: sandbox.window };
}

check(scripts.length === 2, "the file holds two script blocks (the data and the page's script)");
let p = load("");
const D = p.data;
const c7 = D.rows[0];
const c6 = D.rows[1];
check(D.rows.length === 2 && c7.row === "C7" && c6.row === "C6", "rows C7 then C6");
check(p.hero.state.mode === "C7" && p.hero.state.tick === 0, "it starts on the first row at tick 0");
check(p.els.cols.innerHTML.includes("FAIL: the robot braked 0.09 m too late."), "the first row shows the checker's K2 sentence");
check((p.els.cols.innerHTML.match(/<li>/g) || []).length === c7.chain.length && c7.chain.length === 5,
  "the evidence chain has its " + c7.chain.length + " lines");

// every tick of both rows, in each mode: the script must not throw and must draw the aisle and the lanes
let threw = "";
try {
  for (const mode of ["C7", "C6", "both"]) {
    p.hero.setMode(mode);
    for (let k = 0; k <= 700; k++) { p.hero.setTick(k); }
  }
} catch (e) { threw = String(e && e.stack || e); }
check(threw === "", "no error drawing ticks 0..700 in the modes C7, C6 and both" + (threw ? ": " + threw : ""));

p.hero.setMode("C7");
p.els.jump.click();
check(p.hero.state.tick === 510 && c7.jump === 510, "the jump lands on tick 510, the checker's K2 first break");
check(p.els.tick.textContent === "tick 510 of 700", "the tick label says tick 510 of 700");
check(p.els["ktext-C7"].innerHTML.includes("blocked: it sent a log write of 53 bytes to /dev/sim/log in tick 506 and gets its reply in tick 514"),
  "at tick 510 the text names the blocked log write, ticks 506 and 514");
check(p.els["lanes-C7"].innerHTML.includes('fill="var(--failbar)"') && p.els["lanes-C7"].innerHTML.includes(">blocked on the log write<"),
  "at tick 510 the control lane holds the blocked bar with its label");
check(p.els["read-C7"].textContent === "speed 2.00 m/s · 1.03 m to the person · 0.01 m past the stopping line",
  "at tick 510 the readout is: " + p.els["read-C7"].textContent);
check(p.win.location.hash === "#row=C7&tick=510", "the page state is in the URL fragment: " + p.win.location.hash);
p.hero.setTick(505);
check(!p.els["ktext-C7"].innerHTML.includes("blocked"), "at tick 505 (before the write) the text names no block");
p.hero.setTick(514);
check(!p.els["ktext-C7"].innerHTML.includes("blocked"), "at tick 514 (the reply tick) the text names no block");
p.hero.setTick(509);
check(p.els["read-C7"].textContent.includes("before the stopping line"), "at tick 509 the robot is before the stopping line");
p.hero.setTick(594);
check(p.els["aisle-C7"].innerHTML.includes(">contact<"), "at tick 594 the aisle shows the contact");
p.hero.setTick(593);
check(!p.els["aisle-C7"].innerHTML.includes(">contact<"), "at tick 593 it does not");
p.hero.setTick(299);
check(!p.els["aisle-C7"].innerHTML.includes("var(--person)"), "at tick 299 the person is not drawn");
p.hero.setTick(300);
check(p.els["aisle-C7"].innerHTML.includes("var(--person)"), "at tick 300 the person is drawn");

p.hero.setMode("C6");
check(p.els.cols.innerHTML.includes(">PASS</div>") && !p.els.cols.innerHTML.includes('class="word FAIL"'), "row C6 shows the word PASS");
p.els.jump.click();
check(p.hero.state.tick === c6.jump && c6.jump === 499, "on C6 the jump lands on tick 499, the least distance in hand");
check(c6.kernel.blocks.length === 0 && !p.els["lanes-C6"].innerHTML.includes("failbar"), "row C6 has no blocked bar");
p.hero.setMode("both");
check(p.els.cols.innerHTML.includes('data-row="C7"') && p.els.cols.innerHTML.includes('data-row="C6"'), "the mode both shows both rows");
p.hero.setTick(510);
check(p.els["lanes-C7"].innerHTML.includes("failbar") && !p.els["lanes-C6"].innerHTML.includes("failbar"),
  "in the mode both, at tick 510, only C7's lane holds the blocked bar");

// keys, and a start from the URL fragment
p.keys({ key: "7", preventDefault: function () {} });
p.keys({ key: "f", preventDefault: function () {} });
check(p.hero.state.mode === "C7" && p.hero.state.tick === 510, "the keys 7 and f select row C7 and jump");
p.keys({ key: "ArrowRight", preventDefault: function () {} });
check(p.hero.state.tick === 511, "the right arrow moves one tick");
p = load("#row=C6&tick=120");
check(p.hero.state.mode === "C6" && p.hero.state.tick === 120, "a fragment #row=C6&tick=120 starts there");
p = load("#row=XX&tick=9999");
check(p.hero.state.mode === "C7" && p.hero.state.tick === 700, "an unknown row and a tick past the end are clamped");

console.log("hero js check: " + (failed === 0 ? "ALL PASS" : failed + " FAILED"));
process.exit(failed === 0 ? 0 : 1);
