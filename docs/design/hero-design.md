# Lead amendments (R81, 2026-11-14) — these override the text below where they differ

Source: the owner's design brief to an outside design model (GPT-6 Astra), returned as the specification below,
fact-checked by the lead. Every colour ratio in section 2 was recomputed by the lead (WCAG relative luminance):
all match to two decimals. Mockup "C" on the lead's design canvas follows this file.

1. **Lidar beam (restored by the owner):** the lidar's reported range is recorded every cycle, so the beam is data.
   Draw it from the robot's front contact boundary to exactly front + reported range at the displayed cycle: a cyan
   wedge at 16% opacity (not text, so the 7:1 rule does not apply to it), a 2 px dashed centre line and a 2 px solid end
   line. No beam on a cycle with no recorded reading. The TO PERSON readout's state line says "Lidar reports N.NN m";
   the evidence panel explains that the reading lags the actual gap by the scenario's sensor latency. This replaces
   the "no beam or cone" rule below.
2. **Braking:** "Braking: on/off" comes from the recorded plant speed (on from the first cycle whose recorded speed is
   lower than the previous cycle's), stated as such in the evidence panel. No brake-lamp glyph.
3. **Time:** the large time value is simulated seconds, cycle x 10 ms, by simd's own definition; label it
   "s simulated". The evidence panel states the origin (cycle 0 = the run's first tick).
4. **Footer text:** "Recorded in emulation (QEMU, TCG) · QNX 8.0 · checker-v1" (CONTEXT section 4 requires "in emulation").
5. **Brief waits:** keep T-05's existing classification (ready, sending, short device replies), legend "Brief waits";
   the evidence panel lists what it includes.
6. **Demo key (R78 item 5) stays,** as an explicit mode: while it runs, a visible "Demo sequence" label shows in the
   controls, and its holds never advance the displayed cycle. Ordinary playback has no inserted pauses (as below).
7. **Keys kept from R78:** F (jump to the checker's cycle), 7 / 6 / B (rows), D (demo), E (evidence), plus the keys below.
8. **Scenery (road look restored by the owner):** static artwork only: a floor band with two dashed lane lines
   (scenery colour #6B5E2E, non-text), sparse shelving, and the robot's static shaded faces. Scenery stays inside the
   physical scene band and never runs under text. No perspective grid, no shadows, no hazard stripes. This replaces the
   "no decorative aisle lines" correction below.
9. **Words:** "cycle" everywhere a viewer reads (CONTEXT v3, section 4). The checker's own rule names stay as in
   docs/checker-rules.md inside the evidence panel.
10. **Already decided and unchanged:** R78's time rule, the checker as the only source of verdicts, R74, the 7:1 guard,
    one offline file, determinism.
11. **Polish after the screenshot checks (R82, R83, 2026-11-14) — the page as built; these numbers override the
    sections below where they differ:**
    - **Type:** sizes 20, 22, 24, 28, 32, 40, 56, 72 px. 22 px (line 28, weight 600) is for trace flag labels only;
      40 px (line 48, weight 700) for the stacked view's headline only. The Events heading is 24/32, weight 650.
    - **Figures:** single view: robot 104 px high, person 144 px (body and head), both standing on y=520; stacked
      view: robot 88 px, person 112 px. Lengths, x positions and contact boundaries are data and unchanged. The
      robot has one canvas-colour line a quarter down from its top and a 3 px primary-colour line on its front
      edge, whose right side is the recorded front. The other run's outline (slow-log single view) is a 2 px dashed
      instrument-line rectangle of the robot's size, 28 px higher, standing on the far lane line. Shelves are
      filled shapes in the scenery colour with a few item blocks; no outlines.
    - **Speed plate:** 1 px #8EA5B7 outline (surface fill, 8 px radius, 56 px value as below).
    - **"Brake by here" label:** in the annotation band, its text starting at the marker's x where that keeps 16 px
      from the speed plate; otherwise on the nearer side of the plate, 16 px from it.
    - **Distance value:** number, 12 px, unit as one group centred under the bracket's midpoint, row y=576 h=64,
      moved only as far as needed to stay inside x=72..1232.
    - **Checker box:** 8 px corner radius, 2 px coral border only while reporting a violation; text at x=1304;
      cycle label row y=132 h=28, message row y=168 h=32, the same in every state.
    - **Left edges:** scene notes and the outline's legend at x=72 (legend text x=108); stacked run labels at x=48;
      the Events heading at the list's first text column (single x=1292, stacked x=1388). An event row is
      highlighted only while its cycle is inside the trace window.
    - **Header run selector:** one group: 2 px #8EA5B7 outer border, 8 px outer radius, 1 px dividers at x=1520 and
      x=1736, square inner corners.
    - **Controls:** Play x=48 w=112; speeds x=192 w=192, x=396 w=88, x=496 w=88; y=972 h=56; the scrubber's line
      runs from x=616 to x=1252.
    - **Paired trace (Both and Results):** legend y=732 h=28; upper flags y=764 h=28, upper lane y=801 h=32; lower
      flags y=839 h=28, lower lane y=876 h=32; axis y=916 h=28; run labels centred on their lanes. (R83 ruled
      768 / 800 / 840 / 872; each moved by at most 4 px so that a 22 px flag label keeps 8 px from the tick of an
      unlabelled event and from the lanes.) Sleeping: 3 px #8EA5B7 stroke. Axis text 20/28.
    - **Results:** both endpoint scenes on one close-up projection, 1.5 m before the person to 0.3 m past, caption
      "Close-up · last 1.5 m" (20 px), with the gap bracket or the word "Contact" from the record. Speed graph:
      3 px lines, the normal-log line dashed 10/8, event symbols with a 2 px #111B24 outline.

---

# Crash-Test Lab — final page design

Design specification only. Target: one offline HTML document, 1920 × 1080 CSS pixels at 100% browser zoom, with all assets and recorded evidence embedded; no external fonts, libraries, requests, or third-party logos. A means the dark cinematic direction; B means the light instrument direction, regardless of attachment order. The 1× files are 1920 × 1080; the files labelled 2× are 2048 × 1152, so use their composition as references rather than treating them as double-resolution measurements.

## 1. Direction — three sentences

Merge A’s dark cinematic staging and large explanatory headline with B’s explicit distances, event history, and measurement discipline. Give the robot encounter the upper stage and the QNX kernel trace a permanent, full-width lower stage, so a judge can connect “waiting for a log reply” with “still moving” in one glance. Remove the floating dashboard feel by using one continuous composition, a restrained palette, and fixed annotation bands instead of competing cards over the scene.

### The ten-second story

The hierarchy is **what happened → physical consequence → kernel evidence → comparison**. The opening paused frame is the recorded rule-break cycle, with a prominent Play control; selecting Replay from start goes to the first recorded cycle. Do not silently insert dramatic pauses into playback.

At the supplied example frame, the page says:

- Headline: **“A log reply stalls the controller.”**
- Explanation: “The robot keeps moving while the controller waits.”
- Checker callout: “CHECKER · CYCLE 510” / “Stopping-distance rule broken”.
- Readouts: speed **2.00** m/s and distance to person **1.03** m.
- Trace: the log request at cycle 506, a recorded wait interval, and the checker event at cycle 510.

Treat these example values as fixture expectations, not values to hard-code. Cycle 300, 302, 506 and 510 come from the supplied frame; contact, log reply, braking, stopping, and the normal run’s values must come from their respective records. The final headline is “Two log devices. Two outcomes.”; display the supplied intended FAIL/PASS comparison only when the checker results actually establish it.

## 2. Visual tokens

### Complete colour palette and permitted contrast pairings

Ratios below are calculated from opaque sRGB relative luminance, rounded to two decimals. All text, including small labels, metadata, button states, tooltips and focus-triggered details, must meet **7:1**; the large-text exception does not apply. No opacity reduction on text, no text on gradients, no extra colours, and no unlisted text/background combinations.

| Token | Hex | Contrast on canvas #090E13 | Contrast on surface #111B24 | Permitted purpose |
|---|---|---:|---:|---|
| Canvas | #090E13 | 1.00:1 | 1.11:1 | Page, scene, trace bed; inverse text on accent or white fills |
| Surface | #111B24 | 1.11:1 | 1.00:1 | Opaque annotation plates, trace panel, selected detail panels |
| Primary text | #F4F7FA | 18.02:1 | 16.19:1 | Headlines, values, active text; selected tab fill |
| Secondary text | #B9C9D6 | 11.43:1 | 10.27:1 | Labels, units, axis text, metadata; never further dimmed |
| Running / robot | #67D5FF | 11.57:1 | 10.40:1 | Running intervals, robot body, play button, focus outline |
| Failure / log wait | #FF9B8A | 9.51:1 | 8.55:1 | FAIL text, rule-break marker, waiting intervals |
| Pass | #9CE6B3 | 13.27:1 | 11.93:1 | PASS text and stopped-run result accent |
| Person / brief wait | #FFD680 | 14.01:1 | 12.59:1 | Person silhouette, brief-wait marks, INCONCLUSIVE text |
| Instrument line | #8EA5B7 | 7.58:1 | 6.81:1 | Measurement strokes, borders, sleeping line; **never text** |
| Scenery | #24333F | 1.49:1 | 1.34:1 | Decorative shelving and floor marks only; never data or text |

An inverse fill uses **canvas text only**: canvas on primary text 18.02:1, cyan 11.57:1, coral 9.51:1, green 13.27:1, amber 14.01:1. Instrument line and scenery are non-text colours; their sub-7:1 ratios are explicitly not text pairings. Keep all text on canvas or surface, except inverse button labels. Surface/canvas contrast is intentionally subtle: use a 2 px instrument-line boundary wherever a panel edge must communicate grouping.

Use solid colours throughout. No glowing red fog, translucent sensor cone, shadows that resemble measurements, hazard stripes, gradients, or decorative kernel pulses. Running, log waiting, brief waiting, sleeping and absent coverage must differ by geometry as well as colour.

### Typography

Prose stack: **system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif**. Numeric stack: **ui-monospace, "SFMono-Regular", Consolas, "Liberation Mono", monospace**. Use tabular figures for all measurements and timestamps; no font downloads or bundled replacement fonts.

| Role | Size | Weight | Line height | Rule |
|---|---:|---:|---:|---|
| Final verdict | 72 px | 750, falling back to 700 | 80 px | PASS / FAIL / INCONCLUSIVE only |
| Broadcast headline | 56 px | 700 | 64 px | One line in single-run mode; approved shorter variants below |
| Key measurement | 56 px | 700 | 64 px | Speed, gap, elapsed seconds and any featured numeric result |
| Product name | 32 px | 700 | 40 px | “Crash-Test Lab”, no emblem required |
| Section title / checker message | 28 px | 700 | 32 px | QNX title; checker message can use two lines |
| Explanatory text / buttons | 24 px | 500 / 650 | 32 px | Sentence case |
| Compact headline in stacked view | 32 px | 700 | 40 px | One shared statement, not two duplicated hero headlines |
| Labels, events, units, axes, footer | 20 px | 500; 650 for current event | 28 px | Absolute minimum, including expanded evidence |

Only short section labels use capitals, with at most 0.06 em tracking. Do not use a monospaced headline. Inline cycle identifiers and axis ticks are navigational metadata, not key measurement readouts; they remain 20 px. A featured duration or margin must use the 56 px measurement style, never a tiny badge. Units sit on the label line or beside the value at 20–24 px; never omit them.

Spacing scale: **4, 8, 12, 16, 24, 32, 48, 64 px**. Default panel padding 24 px; compact label padding 12 px; text-to-stroke clearance at least 8 px. Corners: **0 px** for quantitative bars and flags, **8 px** for labels and buttons, **16 px** for trace and verdict panels; no pills except the circular scrubber thumb. Strokes: 2 px panel edges, 3 px brackets/thresholds, 4 px focus outline with 4 px separation. Minimum control height 56 px.

## 3. Exact layout

Coordinates are **x, y, width, height**, measured from the canvas’s top-left. All boxes are half-open; padding is included in the listed width/height. The usable width is 1824 px with 48 px side margins: twelve 130 px columns separated by eleven 24 px gutters. Do not scale the entire design down to solve overflow; the capture viewport is the specified size.

### Single-run layout: cruising, rule broken, contact, stopped

| Region | Pixel rectangle | Content |
|---|---|---|
| Header | 48, 24, 1824, 56 | Product name; compact descriptor; run selection |
| Broadcast caption | 48, 104, 1208, 128 | One 64 px headline line and up to two 32 px explanation lines |
| Checker caption | 1280, 104, 592, 128 | Cycle label and up to two 32 px checker-message lines; 16 px padding |
| Replay scene | 48, 248, 1208, 408 | Dedicated annotation, motion and measurement bands |
| Readouts | 1280, 248, 592, 160 | Two 284 px fields with 24 px gap; no individual card outlines |
| Event list | 1280, 424, 592, 232 | Title, four recent events, “All events” control |
| QNX kernel trace | 48, 680, 1824, 272 | Full-width evidence panel; never collapsed |
| Controls | 48, 968, 1824, 64 | Play, speed, scrubber, cycle/time |
| Footer | 48, 1040, 1824, 28 | Provenance and evidence control; bottom clearance 12 px |

Header internals: name at 48,32,304,40; descriptor at 376,32,896,40 (“Recorded robot-software test on QNX”); run tabs at 1336,24,536,56. Tabs have widths 184,216,136 for Slow log, Normal log, Both; the selected tab has primary-text fill and canvas text. Secondary descriptive details belong in evidence, not in a long header sentence.

Readout internals: x=1280 and 1588, each 284 px wide; label at y=264, value at y=296, optional factual state at y=368. Labels read “SPEED · m/s” and “TO PERSON · m”. State reads “Braking: off/on/unknown”, based on the recorded braking field; avoid equating a decorative lamp with braking.

Scene internals:

- Annotation band: 72,256,1160,104. The robot’s value plate lives here, above the robot’s recorded horizontal position.
- Physical scene: 72,368,1160,160. Floor at y=520; maximum robot envelope 144 × 112 px, maximum person envelope 40 × 144 px. These are symbolic heights; longitudinal robot footprint and contact surfaces use the data’s distance mapping, not a fixed 144 px physical width.
- Distance band: 72,544,1160,96. Bracket at y=560, text plate at y=576 with 64 px value line. No ruler labels share this band.
- Scenery is confined to the physical scene and stops before every annotation region. Draw shelving sparingly; the controller wait and closing distance should carry the frame.

Scene geometry uses the recorded front contact boundary of the robot and the recorded person/contact boundary, not centres or pictogram edges chosen for appearance. Use one horizontal projection for both runs: derive the shared world extent from the union of positions in the replay, add 0.5 m padding at each end, and use an extent of at least 4.5 m. Map that extent to x=96…1208 in single-run view; in stacked view map it to x=96…1000. The scale is fixed for the whole replay within each mode; there is no camera following, zooming, or easing. Reserve 24 px inside the world range for outline strokes; any illustration extending beyond a physical boundary must not redefine the distance endpoint. Label the scene “Recorded positions · schematic” at 20 px in unused annotation-band space, or in the shared caption if the speed plate occupies it.

### Both runs stacked

Keep the same header, footer, controls and trace outer rectangle. Keep both robots the same drawn height, both world ranges identical, and both traces on a shared time axis. A single master cycle selects both records; alignment is by recorded test origin, never by collision or stopping time.

| Region | Pixel rectangle | Content |
|---|---|---|
| Shared caption | 48, 104, 1824, 96 | 32/40 headline plus 24/32 explanation |
| Slow-log scene | 48, 216, 1000, 208 | Label band, physical scene, compact distance bracket |
| Slow-log readouts | 1072, 216, 280, 208 | Speed and distance stacked vertically |
| Normal-log scene | 48, 440, 1000, 208 | Same geometry and scale as upper scene |
| Normal-log readouts | 1072, 440, 280, 208 | Same fields and typography |
| Shared event list | 1376, 216, 496, 432 | Eight recent events, each explicitly tagged Slow or Normal |
| Paired kernel lanes | 48, 680, 1824, 272 | Slow log above Normal log; one common cycle axis |
| Controls / footer | Same as single-run | One playhead and one playback speed |

Each scene’s local coordinates: title y=0…28; body y=40…152; bracket line y=168; bracket caption y=176…204 at 20/28. The 56 px distance value moves to the corresponding readout column; do not squeeze it beneath the miniature scene. The robot speed value also moves to that column, retaining a run label and vertical alignment with its scene. Readout fields are local y=8…100 and 108…200: label 20/28, value 56/64; no third state line. Scene body uses a robot height of 72 px and person height of 104 px; do not shrink any text. Threshold labels become compact “Brake by here” flags in the title band, with details in the shared event list.

If one recording ends first, its scene freezes at its last recorded position and says “Recording ended · cycle N”; its trace after that endpoint is no coverage. Do not extend its final state or movement into unrecorded cycles. Different event timing is the comparison, so never retime either recording to make events coincide.

### Final PASS/FAIL comparison

This is a deliberate **Results** view reached at playback completion or through the controls’ evidence panel. It shows each run at its own recorded endpoint, labelled with that endpoint; it is not presented as one simultaneous cycle.

| Region | Pixel rectangle | Content |
|---|---|---|
| Header | Same as single-run | Existing title and run tabs |
| Shared final caption | 48, 104, 1824, 128 | “Two log devices. Two outcomes.”; checker scope explanation |
| Slow-log verdict card | 48, 248, 896, 408 | Endpoint schematic, verdict, metrics and evidence events |
| Normal-log verdict card | 976, 248, 896, 408 | Identical hierarchy and metric definitions |
| Paired kernel trace | 48, 680, 1824, 272 | Persistent paired evidence; same horizontal time scale |
| Controls | 48, 968, 1824, 64 | Replay, speed, scrubber; right label “Run endpoints” |
| Footer | Same as single-run | Provenance remains visible |

Card internals, relative to either card: run name (24,16,848,28); verdict (24,52,848,80); endpoint scene (24,144,240,112); primary result (288,144,280,112); second result (592,144,280,112); event summary (24,272,848,112). Endpoint scenes carry no small labels; their cycle and identity are in the card text. Two metric labels occupy 28 px and values occupy 64 px: use “MINIMUM GAP · m” and “CONTACT SPEED · m/s” only if recorded/defined; otherwise show “Not recorded” at 24 px instead of a number. A PASS run with no contact shows “No contact” rather than a fabricated contact speed of zero. Render up to three event rows at 28 px with an 8 px gap, including the exact endpoint cycle. Both endpoint scenes share a projection.

The final trace window spans the decisive log/violation/braking events from both runs, rounded outward to cycle boundaries with two cycles of context on each end. If that exceeds 30 cycles, expand both lanes together; never independently fit each lane. The selected common window is labelled, and any endpoint outside it is described in the card rather than pinned to a false trace position. Scrubbing leaves Results and returns to Both at the selected cycle.

## 4. Component specifications

### Broadcast caption and checker callout

Use the caption as editorial explanation, not marketing copy. Single-run headline 56/64, primary text, maximum one line; approved compact strings include “The robot approaches.”, “A person enters the aisle.”, “A log reply stalls the controller.”, “Braking starts too late.”, “The robot makes contact.” and “The robot stops before the person.” Use only the statement supported by that cycle’s records. The last two braking/stopping statements require the recorded ordering, checker evidence and measured separation, not a guessed causal story.

One explanation below, maximum two lines at 24/32. The checker callout has a 2 px coral outline only while reporting a recorded violation; canvas background, 20/28 cycle label, 28/32 message. It does not independently issue a whole-run verdict. A 0.01 m shortfall is a checker detail: put “K2: 0.01 m short at 2.00 m/s” in the event detail panel instead of adding an undersized third numeric readout to the hero. “Checking recorded motion” is a neutral state before a result; it is not a fourth verdict.

### Robot-attached numbers

Single-run value plate: **288 × 104 px**, surface fill, 2 px cyan outline, 8 px radius. Speed uses 56/64; bottom line “m/s · braking off/on/unknown” uses 20/28; padding 6 px vertically and 12 px horizontally. Centre it over the robot’s recorded front/body anchor, clamped inside the annotation band. An optional 2 px cyan leader starts 8 px below the plate and ends 8 px above the robot, passing only through empty space; suppress it if another annotation blocks that route. Never draw it through a label or the robot.

The side readout is the stable reading location; the attached plate makes the spatial link. In stacked and final modes the plate is replaced by the explicitly labelled adjacent readouts; its number is never reduced. Keep robot colour cyan in every state so red does not simultaneously mean “robot”, “wait”, and “verdict”. Lamps change only if a recorded lamp state exists; braking is otherwise textual.

### Distance bracket

Endpoints are projections of the two recorded contact boundaries. Draw a 3 px primary-text horizontal stroke at y=560 with 16 px vertical caps; no line crosses a number. Place the 56/64 distance value on an opaque canvas plate, minimum width 240 px, centred between endpoints but constrained within the measurement band; units are included at 24 px beside the value. The plate is **below** the line, not punched into it. A very small gap may yield a very short bracket; the plate keeps its minimum width and must not stretch the distance line.

At zero separation, use one tick and recorded “0.00 m”; do not invent a minimum visual distance. If overlap is recorded, label it “Overlap · m” and show its magnitude; do not turn negative separation into a positive gap. No world ruler is necessary. If one is later introduced, it requires its own band and a revised grid, not an overlay here.

### “Brake by here” marker

The marker represents the checker’s actual stopping-distance boundary at the displayed speed and model state. Use a recorded boundary, or derive it only from the checker’s documented rule and recorded inputs; if neither exists, omit the marker and say “Threshold not recorded” in evidence. Do not substitute a simple braking-distance formula for an unknown checker model.

Marker: 3 px coral vertical line, 10 px dash / 8 px gap, restricted to the physical scene. Label: **320 × 64 px**, canvas fill, 20/28, 4 px vertical and 8 px horizontal padding; two lines, “Brake by here · 2.00 m/s” and “Boundary crossed” only after the recorded crossing/violation. Place in the annotation band to the left of the speed plate, then to its right, keeping 16 px separation; if neither fits, replace it with the short label “Brake by here” in a 176 px plate or route the explanation to the checker callout. Keep the marker at the actual coordinate. No label follows the marker into the person or clips at the scene boundary. An offscreen threshold gets an edge label “Threshold outside view”; it is never drawn as an in-bounds threshold.

### Event list

Single-run: 24 px section title in the first 32 px; four 40 px rows below; last 32 px is “All events” at 20 px. Row columns: cycle 72 px, gap 16 px, message 480 px; outer horizontal padding 12 px leaves 568 px total. Each row has one 28 px line and 12 px spacing. Use short fixed phrases: “Person enters aisle”, “Sensor reports person”, “Log requested; controller waits”, “Checker: rule broken”, “Log reply received”, “Braking begins”, “Contact recorded”, “Robot stopped”. The active event has coral or cyan text and a 4 px left bar, with padding that keeps the bar away from glyphs. Older text remains secondary-text colour at full opacity.

Show only events at or before the selected cycle, ordered by recorded timestamp then stable event ID. Keep the latest four; no animated scrolling. Stacked list: title 40 px, eight 44 px rows, footer 40 px; use a 160 px cycle/run prefix and 312 px message column inside 12 px padding. Approved short messages prevent wrapping; expanded details carry the full wording. If two records have identical timestamps, preserve both and label their run.

“All events” or E opens an embedded evidence panel at **48,104,1824,552**, replacing the upper composition while leaving trace and controls visible. It scrolls internally with 24 px text; a 56 px Close control stays visible. Include event IDs, precise times, source fields, checker rule/result, recording identity and trace coverage. No network navigation or hidden hover-only explanations.

### QNX kernel lane

Outer panel has surface fill, 16 px corners and a 2 px instrument-line border. Title at **72,696,336,32**: “QNX kernel trace”; explanation at **432,696,1416,32**: “What the controller was doing · 10 ms per cycle”. Legend at y=736, h=28 with five fixed slots beginning x=72, 320, 744, 1040, 1312; widths 224,400,272,248,536. Each begins with a 24 × 20 px sample and 12 px gap before its 20 px label. Labels: “Running”, “Waiting for log reply”, “Sleeping”, “Brief waits”, “No trace coverage”.

Single-run plot x=288…1848 (1560 px), y=840…888 (48 px). “Controller” is at x=72,y=848,w=192,h=28. Event flag tracks are y=772…796 and 804…828. Axis labels occupy y=908…936. Default window spans 30 cycles, giving 52 px/cycle. Its start is the displayed cycle rounded down to a multiple of ten, minus ten, clamped to the recording’s available range; for a recording shorter than 30 cycles, retain the 30-cycle scale and identify the uncovered extent. This makes the window identical whether reached by play or seek, and it advances in whole ten-cycle steps without tweening. Include the window endpoints in axis labels; ordinary ticks every five cycles, with enough end inset that text stays inside the plot.

For Both/Results: same title, legend and x mapping; upper flags y=772…800, upper lane y=808…848; lower flags y=852…880, lower lane y=888…928; common axis y=928…952 with 20/24 typography. Run labels at x=72 with 20/28 type, vertically centred beside each lane. The axis uses the bottom 24 px inside the panel; no labels extend below it.

| Recorded state | Exact visual encoding | Interpretation |
|---|---|---|
| Running | Solid cyan rectangle, full lane height | Only traced execution intervals |
| Waiting for log reply | Solid coral rectangle, full lane height; thin canvas vertical ticks at cycle boundaries | Must be linked to that log request/reply, not merely any blocked state |
| Sleeping | Instrument-line horizontal stroke, 3 px, centred vertically | Only a traced sleep interval |
| Brief waits | Amber rectangle in middle third of lane height | Recorded non-log blocked interval lasting less than one 10 ms cycle; other blocked states require explicit evidence labelling |
| No trace coverage | Canvas bed, 2 px instrument-line diagonal hatching at 12 px spacing, with an opaque “No trace coverage” plate when space allows | Missing evidence, never inferred sleeping |

These are categorical state encodings, not execution-height graphs. Preserve timestamp-proportional widths; retain sub-cycle intervals when timestamps are available. If a source has only one state per cycle, render exactly that resolution and disclose it in evidence. Never manufacture periodic cyan spikes. Intervals below one display pixel are represented in that pixel by their occupied fraction; do not widen each interval to a decorative minimum. Use a separate event mark if an important point would otherwise be invisible. Aggregated pixels must disclose mixed states in evidence and must not imply continuous running.

Future time in replay mode is an unfilled canvas bed labelled “Not yet replayed”, not hatching for missing coverage. Traced portions after the playhead are not revealed during playback. Results may reveal the entire chosen comparison window. Trace coverage and checker verdict are separate: absent trace does not erase an independently valid checker result, but the UI must not assert controller state there.

### Trace event flags

Use distinct symbols: log request = cyan square; reply = cyan hollow square; checker violation = coral triangle; braking = primary-text circle; contact = coral diamond; stopped = green square; person event = amber circle. Each symbol is 12 px with a 2 px outline where hollow. These are events, not additional trace states.

Anchor a 2 px stem at the exact event time; restrict the stem to its flag track and lane, stopping 8 px short of all text. Label plates are opaque surface, 20/28, 8 px horizontal padding, maximum 320 px wide. Prefer compact text such as “Log request · 506” and “Rule broken · 510”; use two tracks in single-run mode. Keep at least 12 px between plates; route elbow leaders only through empty reserved space. The current-cycle cursor is a 2 px primary-text line confined to the lane, with a small triangle at its top; it never travels through a label or axis text.

Flag provenance remains explicit: use “Checker: rule broken” in the selected event row, and identify motion, controller-log and kernel sources in evidence. Overlay these events on the kernel time axis only when the recordings supply a verified clock/cycle mapping; otherwise retain them in the event list and state “Trace alignment unavailable”. A nearby timestamp is not enough to invent an alignment or establish causation.

When labels still collide, keep every time-accurate event tick, show the selected/current event’s label, and use a fixed “More events” control in the event list to reveal the others. Do not move ticks in time, clip labels, stack text on text, or shrink fonts. Paired lanes use one flag track each, so this fallback is mandatory for close events. No text is placed inside narrow trace intervals. Waiting duration is available as an ordinary factual sentence in event details; if featured as a numeric readout, it must occupy a dedicated 56 px slot.

### Verdict cards

Surface fill, 16 px radius, 2 px instrument-line border, 6 px coloured top rule. FAIL uses coral text/rule; PASS uses green; INCONCLUSIVE uses amber. All remaining text uses primary or secondary text. No giant red-filled panel, celebratory effects, checkmark-only meaning, or alternative verdict vocabulary. INCONCLUSIVE fits within the 848 px content width at 72 px prose type; use no extra letter spacing.

Verdict comes from the separate checker’s result and stated scope. A run is not PASS merely because the robot appears to stop; a rule violation is not necessarily a final whole-run result until the checker says so. Missing/invalid required checker evidence produces INCONCLUSIVE with a plain reason. Failure to trace an unrelated interval alone does not change the motion checker’s verdict. Show “Judged from recorded motion” in the final caption and put the checker version/rule scope in evidence.

### Controls and scrubber

Within the control region: Play/Pause at **48,972,112,56**; speed group at **176,972,400,56**, widths 208/96/96 (“1× recorded”, “0.25×”, “0.05×”); scrubber at **600,972,664,56**; time block at **1288,968,584,64**. Time block uses “Cycle N” at 20/28 on the left (184 px) and elapsed seconds at 56/64 on the right (376 px), with 24 px gap. Use the recording’s time origin; do not assume cycle×10 ms equals elapsed time unless its metadata confirms that origin.

Scrubber line y=1000, x=612…1252: 6 px thick, instrument-line unplayed portion, cyan played portion; primary-text thumb diameter 24 px with 56 px hit target. Position is the selected cycle’s fraction of the record range. Event marks use 3 px vertical ticks, 20 px high, with the same event colours and shapes as the trace. Marks at the same pixel form one neutral outlined cluster; selection opens the complete list, preserving exact times. Do not spread them apart along the time axis.

Selected-event label belongs in the caption/event list, not below the scrubber where it would cross the footer. Space toggles playback; Left/Right moves one cycle; Shift+Left/Right moves ten; Home/End selects the endpoints; E opens evidence. Keyboard focus has a cyan 4 px outline; all controls have text labels. Hover/focus changes fill or border immediately with no dimming of text. An unavailable control remains fully legible and has an explicit reason in evidence.

Footer text: “Recorded in QEMU · QNX 8.0 · Checker [recorded version]”, 20/28, left aligned. Right-side 20/28 button: “Evidence · E”. If any provenance value is missing, use “Version not recorded”; do not infer it from the screenshots.

## 5. Recorded-data and motion contract

### One cycle, one coherent frame

Every data-dependent pixel is a pure reading of the selected run, displayed cycle and associated timestamps: robot/person position, speed, separation, brake state, captions, events, boundary and trace coverage. Playback changes the selected cycle; it does not run a second physics simulation. No spring motion, interpolation between samples, extrapolation, wheel spin, gait, sensor beam, smoke, particles, camera shake, impact flash, animated shadow, count-up number or moving decorative trace. Static schematic artwork is allowed; any changing artwork needs recorded evidence.

For interval traces, preserve their native timestamps inside the displayed cycle. For discrete state/motion, hold the recorded sample until the next cycle; skipped display refreshes may skip samples but cannot generate them. Position, speed, marker, numbers, playhead, trace and checker message update atomically with **0 ms transition**. On seek, recompute directly from the destination record; never replay intermediate events as animations.

Use full-precision recorded values for classification and positions, then format measurements to two decimals, consistent with the evidence’s precision. A tiny positive gap that would round to zero displays “<0.01” with a unit; never display a misleading zero. Decisions use checker outputs, not rounded screen values. Missing values read “Not recorded”, never zero; missing motion breaks continuity instead of being bridged by a smooth path.

### Event-to-change table

| Data event | What changes at that cycle | Caption priority / transition |
|---|---|---|
| Cruising sample | Recorded position, speed, separation and supported brake state | “The robot approaches.”; all data changes 0 ms |
| Person appears / enters | Show recorded person state/position; add event and amber trace flag where applicable | “A person enters the aisle.”; 0 ms, no walking animation or fade implying partial presence |
| Sensor reports person | Append distinct detection event; no invented scan cone | Keep physical story caption unless detection is the selected event; 0 ms |
| Log request | Add request event; change controller state only when trace shows waiting | “A log reply stalls the controller.” only while traced waiting; 0 ms |
| Rule broken | Set checker callout and threshold-crossed annotation from the checker record; append event | Retain the waiting headline if still waiting, making cause and consequence visible together; 0 ms |
| Log reply | End the wait only at the recorded end; reveal next traced state | “The log reply arrives.” unless a higher-priority motion event occurs; no assumption of instant braking; 0 ms |
| Braking starts | Update braking text and any recorded lamp; subsequent speed follows samples | “Braking starts too late.” only if established; otherwise “The robot begins braking.”; 0 ms |
| Contact | Mark recorded contact event and physical position; retain actual motion after contact if any | “The robot makes contact.”; no shake, recoil or forced freeze; 0 ms |
| Stopped | Show zero only when the record reports it; preserve measured separation | “The robot stops before the person.” only if separation/contact history supports it; otherwise “The robot stops.”; 0 ms |
| Checker completes | Reveal supplied verdict and full-run metric scope | Results view swaps on the next frame, 0 ms; no number tween |

Current contact has priority over stopped, stopped over braking, braking over waiting, waiting over person/cruising; checker status remains independently visible. A past contact is kept in history and final results rather than described as a new impact every cycle. A missing trace changes controller wording to “Controller state not recorded”; it does not halt otherwise covered motion replay.

### UI transitions and time

All narrative and numerical transitions are 0 ms; this avoids stale text describing a later position. Optional purely presentational evidence-panel background fade: **120 ms**, with text appearing at full opacity after the fade; no text alpha animation because intermediate contrast would fall below 7:1. Default to 0 ms for this too in capture mode and when reduced motion is requested. No UI transition exceeds 120 ms. Run changes and layout changes snap immediately and preserve the selected cycle where covered.

At 1× recorded speed, a 10 ms cycle occupies 10 ms of replay time; at 0.25× it occupies 40 ms; at 0.05× it occupies 200 ms. The displayed elapsed time always remains recorded time. Do not slow only the collision, add dwell time at an event, continue numbers while paused, or loop automatically. Manual event selection pauses on that exact cycle. A paused frame is fully static except for deliberate keyboard focus movement.

## 6. Readability audit of both references

The list below covers visible issues in the supplied frames, including problems shared by both export sizes. Exact existing font sizes cannot be recovered from raster screenshots; size concerns are visual observations, while the colour ratios cited below were calculated from sampled flat colours.

| Reference | Visible problem | Required correction |
|---|---|---|
| A | “reply” is orphaned on the second headline line, making the heading dominate a large empty area | Short one-line broadcast headline in a bounded caption region |
| A | Shelf uprights and horizontal shelf lines run behind headline/supporting text | Scenery only in the physical scene; separate opaque caption region |
| A | Robot, person, threshold, speed plate and distance are crowded into the far-right corner while much of the scene is unused | Defined common world projection, full scene width and dedicated annotation bands; avoid arbitrary right anchoring |
| A | Long threshold text sits almost on a floor boundary and competes with the speed plate | Dedicated 64 px threshold plate with collision fallback |
| A | Log-request label is visibly truncated/overwritten by the rule-break label | Two flag tracks, opaque labels and deterministic collision handling |
| A | Event stems and the current-cycle line visually merge with labels and the 510 tick | Stems confined to lanes/flag space; axis text in a separate region |
| A | “4 cycles” is surrounded by strong colour but lacks a plainly adjacent duration unit explanation | Explain 10 ms/cycle in the trace heading; duration details explicitly name elapsed waiting and use recorded timestamps |
| A | Speed and gap are too small to act as the frame’s key numbers under the requested 56 px floor | 56 px key values, including attached speed and single-run distance |
| A | Large cycle/time display competes with the smaller physical measurements | Promote speed and gap to equal numeric size; cycle identifier becomes metadata |
| A | Person label and distance plate compete for space around the person’s feet | Person identity in annotation/event text; dedicated bracket band below the scene |
| A | Sensor cone, dashed beam and lamp imply signals that are not established by the frame | Remove beam/cone; lamp only if separately recorded |
| A | Dark shelf detail, floor perspective and muted dashed aisle lines add low-value visual texture | Sparse fixed scenery, no perspective grid, no decorative hazard line |
| A | Sleeping is represented by a faint outlined legend symbol and an almost empty lane, hard to distinguish from missing/future data | Sleeping stroke, missing-coverage hatch and future blank area with distinct labels |
| A | Thin pill outlines have weak separation and the selected state relies heavily on fill | 2 px instrument boundaries, clear labels, primary fill and focus outline |
| A | No persistent event history connects person, detection, log request and violation | Dedicated four-event list, with expanded full history |
| A | Robot cyan also means running, while coral means both blocked state and checker violation | Preserve semantics but distinguish bars, flags and textual verdicts geometrically; robot colour never switches state |
| B | Large outlined scene, separate boxed metrics, red alert and event box create a dashboard rather than a launch frame | One broadcast caption, unboxed readouts, restrained grouping and one prominent trace panel |
| B | White text on the sampled red #C21D2E is about 5.98:1, below the required 7:1 | Coral text on dark canvas/surface at 9.51:1 / 8.55:1 |
| B | Red event/marker text #C21D2E on white is about 5.98:1; on cream #F2F0EA about 5.25:1 | Use the approved dark palette and text pairings |
| B | Tiny grey tick/line details in the trace are weak; sampled #888888 on #111111 is only 5.33:1 if used for text | Separate non-text stroke token from compliant secondary text; never use line colour for text |
| B | Bracket line and its caps overlap the 8 m / 9 m ruler labels | Remove the ruler; dedicate a full measurement band to the bracket |
| B | Person text is squeezed against the right frame edge and wraps awkwardly into “person, / since cycle / 300” | Keep that history in the event list, with fixed text bounds |
| B | “Brake by here at 2.0 / m/s · passed” splits the number/unit and uses an ambiguous “passed” word | Compact two-line threshold label with inseparable value/unit; say “Boundary crossed” |
| B | Scene shelf grid is much stronger than needed and intersects other graphic layers | Restrict low-contrast shelving to the physical scene; no lines under annotations |
| B | Black robot nearly merges with the black floor/contact region | Cyan body and explicit data-derived front contact boundary |
| B | Yellow fan and hazard-striped gap suggest additional measured or hazardous regions without explaining them | Delete both; bracket alone represents separation |
| B | Small robot speed duplicates the side speed but has inconsistent prominence | Same 56 px numeric treatment; only explicit compact-view relocation is allowed |
| B | Close-up locator and “whole aisle” label are visually prominent but their interaction/state is unclear | One fixed labelled schematic extent, no ambiguous minimap control |
| B | Heavy borders and uppercase headings compete with the scene and trace | Restrained 2 px borders; sentence-case section titles; capitals only for brief metadata |
| Both | Key speed/gap values do not consistently meet the requested minimum | Fixed 56/64 measurement token across all variants |
| Both | Small footer, trace tick, event and legend text risks poor video readability; larger export dimensions can disguise this | Minimum 20 px at the actual 1920 × 1080 capture, checked without downscaling |
| Both | Long header descriptions compete with the product name and run controls | Short descriptor; technical details in evidence |
| Both | A red checker callout can be mistaken for the final verdict | Separate current checker event from explicit final PASS/FAIL/INCONCLUSIVE cards |
| Both | Blank trace to the right can mean future time, sleeping or missing capture | Three visibly different treatments and plain labels |
| Both | Only three trace legend states are explained | Add brief waits and no-coverage encoding; keep all five legend items visible |
| Both | Current trace flags have no general overflow strategy for dense events | Collision rules, compact labels, full event list, no font reduction |
| Both | Scrubber event mark has no visible meaning and is difficult to target | Semantic marks, 56 px hit areas, selected-event text in the event list and keyboard navigation |
| Both | “E for evidence” looks like incidental footer text and assumes keyboard discovery | Visible “Evidence · E” control with focus support and embedded details |
| Both | “Brake light off” may be misread as proof that braking is absent | Use recorded braking state, separately identify any recorded lamp |
| Both | Distance ends and threshold geometry are not self-explanatory | Define contact boundaries and checker-derived threshold; do not mix centres with leading edges |
| Both | “Cycle 510 · 5.10 s” implies a time origin without stating it | Use metadata-defined elapsed time and retain the cycle/time relationship in evidence |
| Both | Colour alone carries much of state and urgency | State geometry, event symbols, plain language and explicit verdict words |
| Both | The comparison and contact frames have no demonstrated space budget | Exact stacked and endpoint grids; no new overlays added to the single-run frame |

### Acceptance checks for the eventual page

At 1920 × 1080 and 100% zoom, inspect cruising, person entry, request, rule break, reply, braking, contact, stopped, Both and Results, plus the evidence panel. Exercise each frame with the supported system-font fallbacks, long cycle identifiers, missing values, dense events, very small gaps and INCONCLUSIVE. No glyph may leave its region; no line may enter a text box, including its 8 px clearance; no value may be shortened with an ellipsis. If a label exceeds its allocation, use the specified short phrase or evidence fallback, never smaller type.

Verify every visible text pairing against the token table, including focus, selection and disabled states. Compare each visual state to the underlying selected cycle, check the checker/trace distinction, confirm that seeking backward removes later events, and confirm that paused frames remain unchanged. Check that both comparisons share world and time scales, and that a recording endpoint cannot masquerade as continued coverage. Disconnect networking and confirm all replay, controls and evidence work from the single file. No third-party marks or disallowed promotional claims belong in visible copy, accessibility labels, tooltips, embedded evidence prose or metadata presented to the viewer.
