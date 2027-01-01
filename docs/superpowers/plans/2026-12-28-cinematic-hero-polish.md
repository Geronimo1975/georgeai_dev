# Cinematic Hero Polish Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Raise the georgeai cinematic "agent district" hero from 6/10 to 10/10 by making the guide speak, replacing it with a clean framed presenter, and fixing the "sectioned" background — without touching the concept, URLs, or the (already-working) answer backend.

**Architecture:** Three mostly-independent frontend workstreams on one hand-authored WebGL hero (`district.js` + `district.css` + `assets/district/*`): (1) voice — add a `speechSynthesis` fallback to the existing hash-keyed clip system; (2) avatar — pull the guide out of the WebGL matte into a DOM video "call tile" fed by a newly generated male/neutral-corporate presenter clip; (3) background — kill the hard CSS seam and make the clean room the default with "LiDAR" as an opt-in. Assets are generated in-session with higgsfield. The answer backend is already live (`AGENT_BACKEND=local`, KB populated) — no backend work.

**Tech Stack:** Vanilla JS + Three.js (WebGL), CSS (brand tokens), Web Speech API, Python generators (`gen.py`/`translate.py`/`voice.py`), higgsfield (image+video+voice), Playwright (verification), `deploy.sh`.

**Spec:** `docs/superpowers/specs/2026-12-28-cinematic-hero-polish-design.md`

## Global Constraints

- **Edit source only** under `frontend/src/…`, never `frontend/dist/…` (build output). `district.js`, `district.css`, `assets/district/*` are **hand-authored** (not emitted by `gen.py`). Page copy (FAQ/chips/disclaimer) **is** generated → edit `frag/hero.html` + `district_i18n.py`, then re-run `gen.py` + `translate.py`.
- **Brand tokens** (`brand/palette.json`, `DESIGN-claude.md`): canvas `#02060a`, accent `#fb5e31` (dark)/`#b23c0a` (light), near-black `#02060a` button labels, Plus Jakarta Sans. **Invoke `ui-ux-pro-max` before writing any UI/CSS** (Tasks 2, 3, 5).
- **Five languages**: de/en/ro/fr/ar; `ar` is RTL. The guide clip currently exists for en/de/ro only — new assets must cover all five.
- **WebGL-off must still work**: if `gl()` throws, the flat `poster.webp` stays. The DOM tile and CSS gradient must not depend on WebGL.
- **Respect `prefers-reduced-motion`** (no autoplay/motion) and the **„Ton" (`#d-sound`) control** on every audio path (clip or TTS). These are anti-goals if violated.
- **New clip = generic neutral speaking loop** (mouth motion not locked to a script), because `speak()` plays the talk video muted under separate audio. A script-synced greeting clip is optional/additional.
- **One voice per persona**: the voice must match the new male presenter; update `voice.py`'s hard-coded voice id before any recording pass.
- **Do not restart shared infra** (`gethub-traefik`, `gethub-postgres`) — auto-mode rule.
- **Answer backend is out of scope** — verified working in prod; do not change `AGENT_BACKEND` or the n8n/Qdrant RAG.

## Review Focus

- **WebGL unavailable** (old GPU/driver, `gl()` catch): the DOM guide tile and the CSS background must still render and the guide must still speak — Task 5 tile test runs with the canvas absent; Task 2 asserts the gradient on the poster fallback.
- **„Ton" off / toggled mid-answer**: no audio (clip or TTS) may start or continue — covered in Task 1 (TTS path) and re-checked in Task 6 (clip path).
- **`prefers-reduced-motion`**: no video autoplay, no TTS auto-speak on load — covered in Task 1 and Task 5.
- **Leaving the room / rapid re-ask mid-answer**: in-flight speech + talk video must stop (`hush()` must cancel `speechSynthesis`), no overlapping voices — covered in Task 1.
- **RTL (`ar`)**: the guide tile anchors/mirrors correctly and the „Ton" control is present even though `ar` has no greeting video — covered in Task 1 (Ton visibility) and Task 5 (tile RTL).

---

### Task 1: Guide speaks — `speechSynthesis` fallback + „Ton" fix (WS2a)

Highest-value, asset-free, shippable on its own: makes chips **and** typed answers audible today.

**Files:**
- Modify: `frontend/src/pages/cinematic/assets/district/district.js` — `speak()` (L123-127), `hush()` (L122), `enter()` (`#d-sound` visibility, ~L185)
- Test: `frontend/tests/district-voice.spec.js` (Playwright; create the `frontend/tests/` harness if absent)

**Interfaces:**
- Consumes: existing `sound` flag, `key(t)`, `clips` Set, `video`/`idle` elements, `rest()`.
- Produces: `speak(t)` now also voices text with no clip; `hush()` also cancels TTS. No new exported names.

- [ ] **Step 1: Write failing Playwright test** — load `/cinematic/de/#software-1` locally; spy `window.speechSynthesis.speak`; click the first chip; assert `speak` called once with the answer text; toggle „Ton" off then click another chip and assert **not** called; emulate `prefers-reduced-motion: reduce` and assert no autoplay/auto-speak on load.
- [ ] **Step 2: Run it — expect FAIL** (today `speak()` returns early; no TTS).
- [ ] **Step 3: Implement the fallback in `speak(t)`** — when `sound` is on and `!clips.has(key(t))`: use `speechSynthesis` with a `lang`-matched voice, start the talk `video` (muted visual) unless `prefers-reduced-motion`, and `rest()` on `utterance.onend`. Keep the existing clip path when a clip exists. In `hush()`, add `speechSynthesis.cancel()`. In `enter()`, change the `#d-sound` hide condition so the control is present whenever a clip **or** TTS can fire (i.e. don't hide it for fr/ar).
- [ ] **Step 4: Run test — expect PASS.**
- [ ] **Step 5: Manual/visual check** — on a real browser, a chip answer is spoken and the guide video plays; „Ton" mutes it; reduced-motion silences autoplay.
- [ ] **Step 6: Commit** (`feat(cinematic): guide speaks typed+chip answers via speechSynthesis fallback`).

---

### Task 2: Background — remove the hard CSS seam + soften mirror seam (WS3a)

**Files:**
- Modify: `frontend/src/pages/cinematic/assets/district/district.css` (L6 `.d-view` background; the `.d-shade` overlays if used for the center-seam vignette)
- Test: `frontend/tests/district-bg.spec.js` (Playwright screenshot assertion)

**Interfaces:** CSS only; no JS contract change.

- [ ] **Step 1: Invoke `ui-ux-pro-max`** for the gradient ramp + vignette against brand canvas `#02060a`.
- [ ] **Step 2: Write failing visual test** — screenshot `.d-view` on `/cinematic/de/` with WebGL disabled (poster fallback) and assert no hard horizontal band at 50% (e.g. sample a vertical column of pixels and assert the top→bottom luminance delta across the midline is below a threshold). Expect FAIL against the current `linear-gradient(#021a4c 50%,#070d1c 50%)`.
- [ ] **Step 3: Replace L6** with a smooth multi-stop vertical gradient on the brand canvas; add a subtle center vignette to hide the skyline mirror seam (`district.js:207/210/214` mirror is left intact; the seam is masked in CSS).
- [ ] **Step 4: Run test — expect PASS.**
- [ ] **Step 5: Visual before/after screenshot for owner sign-off.**
- [ ] **Step 6: Commit** (`fix(cinematic): replace hard 50/50 background band with smooth gradient`).

---

### Task 3: Background — clean room default, "LiDAR" as opt-in (WS3b)

The torn depth-reconstruction look is the biggest "unfinished" contributor. Make the clean textured room the default; the „LiDAR-Ansicht" button (already toggles `scanOn`, L159) opts into the point-cloud/scan.

**Files:**
- Modify: `frontend/src/pages/cinematic/assets/district/district.js` — room render (`surf`/`fill`/`cloud` L253-263; `drawRoom` L317-334; discard threshold L255)
- Test: `frontend/tests/district-room.spec.js` (Playwright screenshots: default vs LiDAR)

**Interfaces:** Consumes `scanOn`, `ru.scan`. Produces no new names; preserves the existing scan toggle contract.

- [ ] **Step 1: Invoke `ui-ux-pro-max`** for the "atmospheric room, not void" direction.
- [ ] **Step 2: Write failing test** — enter `#software-1`; screenshot default room; assert the `fill` backdrop is visible behind the surface (no large near-black void regions above a threshold) and that toggling „LiDAR-Ansicht" measurably changes the frame (scan on ≠ scan off). Expect FAIL if the torn surface shows void by default.
- [ ] **Step 3: Implement** — ensure `fill` (L256) renders as a solid atmospheric backdrop by default; keep the clean `surf` surface prominent and gate the point-cloud/`cloud` intensity + scan visuals on `scanOn`; ease the `discard` (L255) only as needed for a clean default. Keep WebGL-off fallback intact.
- [ ] **Step 4: Run test — expect PASS.**
- [ ] **Step 5: Visual sign-off** (default room + LiDAR toggle), across a couple of floors (`i53`, `i02` which has an in-photo screen).
- [ ] **Step 6: Commit** (`feat(cinematic): clean room by default, LiDAR scan as opt-in`).

---

### Task 4: New presenter asset — higgsfield stills → owner pick → clips (WS1 assets)

Generative + owner sign-off, not TDD. Produces the male/neutral-corporate presenter.

**Files:**
- Create: `frontend/src/pages/cinematic/assets/district/agent-{de,en,ro,fr,ar}.mp4` (talking neutral loop per language; or one neutral loop reused + per-language greeting), `agent-idle.mp4` (idle loop) — **normal video with its own backdrop; no color|alpha matte needed** for the DOM tile.

**Interfaces:** Produces the clip files the tile (Task 5) and voice (Task 6) consume; records the chosen persona + voice id for Task 6.

- [ ] **Step 1: Check higgsfield `balance` + `estimate_image_cost`/`estimate_video_cost`**; report rough cost to owner before spending.
- [ ] **Step 2: Generate 3–4 candidate stills** — male, neutral-corporate, brand-aligned (near-black/graphite, accent restraint), head-and-shoulders framing suited to a tile. **Owner picks one** (visual sign-off; the §7.2 decision).
- [ ] **Step 3: Generate the talking neutral speaking-loop clip** from the chosen still (+ an idle loop), per the Global Constraint; optionally a script-synced greeting with baked audio. Pick a matching voice (record its id for Task 6).
- [ ] **Step 4: Encode** to the tile's needs (reasonable bitrate, `+faststart`), name as above, place in `assets/district/`.
- [ ] **Step 5: Owner sign-off** on the clip (plays cleanly, reads professional).
- [ ] **Step 6: Commit** the assets (`feat(cinematic): new male/neutral-corporate presenter clips`).

---

### Task 5: Guide as a framed DOM "call tile" (WS1 code)

**Files:**
- Modify: `frontend/src/pages/cinematic/assets/district/district.js` — remove the WebGL `guide` mesh/`gu` uniforms/guide shader (L264-274) and its per-frame placement (L324-333); mount `video`+`idle` in a DOM card on `.d-stage`; drive idle↔talk from the existing `talks` logic.
- Modify: `frontend/src/pages/cinematic/assets/district/district.css` — the tile card.
- Test: `frontend/tests/district-tile.spec.js`

**Interfaces:** Consumes Task 4 clips, the `talks`/`video`/`idle` state, room/tower/home view state. Produces a DOM tile element (e.g. `#d-guide`); no WebGL guide.

- [ ] **Step 1: Invoke `ui-ux-pro-max`** for the "video-call tile" (rounded, hairline border, soft shadow, inner vignette, name/role label, talking indicator; brand tokens; responsive; RTL).
- [ ] **Step 2: Write failing test** — on `#software-1` the `#d-guide` tile exists with a `<video>`; it's hidden on home (`#`) and tower (`#software`) views; on a chip answer the talk video plays then returns to idle; with the WebGL canvas forced absent the tile still renders; in `ar` the tile anchors on the correct side. Expect FAIL (no DOM tile today).
- [ ] **Step 3: Implement** the DOM tile + CSS; remove the WebGL guide draw; wire show/hide to view state and idle↔talk to `talks`.
- [ ] **Step 4: Run test — expect PASS.**
- [ ] **Step 5: Visual sign-off** desktop + phone + RTL.
- [ ] **Step 6: Commit** (`feat(cinematic): render guide as a framed DOM tile`).

---

### Task 6: Premium voice clips for the chips (WS2b)

**Files:**
- Modify: `frontend/src/tools/cinematic/voice.py` (voice id → new persona's voice)
- Create: `frontend/src/pages/cinematic/assets/district/voice/{de,en,ro,fr,ar}/<hash>.mp3`, regenerate `voice/voice.json`
- Test: extend `frontend/tests/district-voice.spec.js`

**Interfaces:** Consumes the new voice id (Task 4). Produces populated `voice.json` + mp3s that `speak()`'s clip path (Task 1) already consumes.

- [ ] **Step 1: Verify `voice.py` paths** resolve under `frontend/src` (ROOT = `parents[2]`), after `gen.py`/`translate.py` have run; update the hard-coded voice id to the new persona's.
- [ ] **Step 2: Run `voice.py`** to emit per-language CSVs (greeting + per-floor "what" + the 3 FAQ answers).
- [ ] **Step 3: Generate the mp3s** for each line × language in the matched voice; place as `<hash>.mp3`; re-run `voice.py` to index `voice.json`.
- [ ] **Step 4: Test** — a chip answer uses the **clip** path (assert `audio.src` ends in the expected hash, TTS **not** called) when a clip exists; typed answers still fall back to TTS (Task 1). „Ton" still respected.
- [ ] **Step 5: Commit** (`feat(cinematic): premium recorded voice clips for chip answers`).

---

### Task 7: Wiring fixes, disclaimer, build + deploy

**Files:**
- Modify: the authoritative cinematic `script.js` (locate the `data-audit` handler, ~L64-71) — fix the „Gratis-Audit" fallback URL to a valid locale-/`cinematic`-aware path.
- Modify (if presenter concept changed): `frontend/src/tools/cinematic/frag/hero.html` + `district_i18n.py` — the "…und Guide sind KI-generiert" disclaimer; then re-run `gen.py` + `translate.py`.
- Test: `frontend/tests/district-nav.spec.js` (audit button goes to a 200 path).

- [ ] **Step 1: Locate** the real `script.js` source of truth (grep `data-audit`); fix the fallback path; add a test asserting the resolved URL exists for DE.
- [ ] **Step 2: Disclaimer** — update copy if needed; re-run `gen.py` + `translate.py`; confirm all five `*/index.html` regenerated.
- [ ] **Step 3: Full build** — `frontend/build.sh` (or `deploy.sh --no-content` dry path); confirm `district.*` + new assets land in `frontend/dist/`.
- [ ] **Step 4: Run the whole Playwright suite** + a final visual pass on `#software-1` (home, tower, room, LiDAR, chip-speaks, typed-speaks) in de + one RTL (ar).
- [ ] **Step 5: Deploy** — `./deploy.sh --no-content` **(owner-gated: confirm before shipping to production)**; then live-verify the hero + a chip answer + „Senden".
- [ ] **Step 6: Commit** (`chore(cinematic): wiring fixes, disclaimer, ship hero polish`).

---

## Notes on verification realism

Most of this hero is WebGL/visual/generative, which does not unit-test cleanly. Automated coverage is Playwright-level (element presence, `speechSynthesis`/`audio` spies, screenshot thresholds); the look itself (tile, background, presenter) is gated by **owner visual sign-off**, called out per task. The one hard backend risk was retired by production recon (spec §9).
