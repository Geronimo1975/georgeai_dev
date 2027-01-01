# Cinematic hero polish — design doc

**Date:** 2026-12-28
**Branch:** refactor/frontend-isolation
**Scope owner decision:** George (owner), via brainstorming session 2026-12-28
**Status:** DRAFT — awaiting owner approval (HARD-GATE: nothing is built until approved)

---

## 1. Intent & why

The live home page at `georgeai.de/cinematic/de/` (and its `/#<service>-<floor>` floors)
is the immersive "agent district": a Three.js hero where each tower is a service, each
floor is a room, and an AI "guide" greets the visitor and answers questions. The owner
rated the current page **6/10** and wants it at **10/10**.

This is George's **job-search portfolio; audience #1 is employers** (international, English,
remote). A janky immersive experience actively hurts that goal; a polished one is a strong
differentiator. The concept is **not** in question — the owner explicitly wants to keep the
immersive room idea and present it as a *normal, professional* site.

### Explicitly out of scope (owned elsewhere)
- **URL / "cinematic" naming / sitemap / cinematic-at-root** — a separate session/agent owns
  this (see the sitemap-IA design doc, 2026-12-27). We do **not** rename paths or touch routing.
- **Full Qdrant + n8n RAG re-platform** — the separate approved "Avatar RAG → Qdrant + n8n"
  project. We deliberately avoid depending on it (see Workstream 4).

---

## 2. Goals / non-goals / anti-goals

**Goals**
1. **Avatar looks professional.** Replace the current in-scene cut-out guide with a clean,
   framed presenter and a newly generated, professional persona clip.
2. **The guide actually interacts.** Pressing a quick-question chip (e.g. „Was passiert hier?")
   makes the guide **respond and speak** — audibly — not just drop text. Typed questions too.
3. **The background helps, not hurts.** The scene reads as an intentional, atmospheric room,
   never as "unfinished / weird / sectioned."
4. **„Senden" returns real answers** (typed free-text questions), via the simplest backend
   that works today.

**Non-goals**
- No change to the immersive concept, the tower/floor metaphor, or the hash routing.
- No URL/path/sitemap changes.
- No build-out of the Qdrant vector store or the n8n agent workflow.

**Anti-goals (would make this a failure even if it "works")**
- A guide that still reads as a pasted cut-out, or an uncanny/amateur AI face.
- Audio that fires without respecting the „Ton" (sound) control or `prefers-reduced-motion`.
- A background that trades one artifact (hard seam) for another (empty void behind torn geometry).
- Breaking the WebGL-off fallback (flat poster) or the other four languages.

---

## 3. Current state (verified in code, 2026-12-28)

- **The page** is the generated home page `frontend/src/pages/cinematic/<lang>/index.html`.
  `#software-1` = tower `software`, floor index 1, resolved by `route()` in `district.js:64-78`.
- **Background** is a **Three.js WebGL scene** (`district.js:gl()` L194-351), not an image:
  sky + mirrored city haze (collaged by `city.py`) + animated water + nine extruded towers;
  the *room* is a single photo `iNN.webp` + depth map `iNNz.png` rebuilt as a displaced mesh
  + point cloud ("LiDAR").
- **"Sectioned" has three confirmed causes:**
  1. `district.css:6` — `.d-view{background:linear-gradient(#021a4c 50%,#070d1c 50%)}` — a hard
     50/50 color band (literal horizontal seam).
  2. `district.js:255` — the room surface shader `if(fwidth(Z)/Z>.045)discard;` tears at every
     depth edge → the "torn LiDAR" look that reads as unfinished.
  3. Skyline mirror seams — `p.x=abs(p.x)` at `district.js:207/210/214` → vertical center seam.
- **Avatar/guide** is **not** `assets/avatar/face.webp` (that's a *separate* floating chat
  widget, `assets/avatar.js`). On this page the guide is `agent-<lang>.mp4` + `agent-idle.mp4`,
  drawn as a WebGL plane via a **color|alpha side-by-side matte shader** (`district.js:264-273`),
  warm-graded and positioned in the room every frame (`drawRoom` L317-334). The imperfect matte
  edge + AI-clip quality = the "amateur cut-out" complaint. Clips exist for **en/de/ro only**
  (`VID={en,de,ro}` L110; no `agent-fr.mp4`/`agent-ar.mp4`).
- **Speaking is dead.** `voice.json` is empty (`{"en":[],"de":[],...}`), so `speak()`
  (`district.js:123-127`) early-returns: chips render text, the guide is mute. By design,
  browser TTS is **never** used today (comment L116). Voice is pre-recorded clips only, keyed
  by an FNV-1a hash of the exact answer text → `voice/<lang>/<hash>.mp3`, produced via `voice.py`.
- **„Senden"** (`district.js:150-156`) POSTs to `/api/agent` → `backend/towers/views.py` →
  `answer.py`. `answer.py:87-103` switches on `AGENT_BACKEND`: **`qdrant_n8n`** (Django → n8n
  webhook; needs n8n + Qdrant up) **or `anthropic`** (Django → Claude directly; needs only
  `ANTHROPIC_API_KEY`). The django.log 410/429/502 entries are **mostly the test suite**
  (`testserver` host, Dec 26, same-millisecond bursts), so the live state is **unconfirmed** —
  but the `n8n RequestError` entries show n8n-mode pointed at infra that isn't up.
- **Generation:** `district.js`, `district.css`, and `assets/district/*` are **hand-authored**
  (NOT emitted by `gen.py`) — edit them directly. Page *copy* (FAQ/chips text) **is** generated;
  changing it means editing `frag/hero.html` + `district_i18n.py` and re-running `gen.py` +
  `translate.py`.

---

## 4. Approaches considered & chosen (owner picks, 2026-12-28)

### WS1 — Avatar
- **A (chosen): Framed tile + new clip.** Pull the guide out of WebGL into a clean DOM video
  "call tile"; generate a new professional presenter clip (own backdrop, no matte needed).
- B — Reframe only, reuse current clip. (Cheaper, but keeps the dated persona.)
- C — Swap clip only, keep full-body in-scene. (Rejected: matte cut-out edge remains.)
**Why A:** removes the cut-out problem at the root, is more robust (survives WebGL issues), and
reads as a deliberate "live guide" tile — professional. Trade-off accepted: the guide no longer
stands *inside* the 3D room.

### WS2 — Voice
- **Chosen: Both.** (a) Pre-recorded **premium clips** for the fixed chip answers (the system's
  intended path, via `voice.py` + the chosen voice). (b) **Browser `speechSynthesis` fallback**
  for anything without a clip — which is every *typed* answer (dynamic text can't be pre-recorded)
  and fr/ar until clips exist.
**Why both:** hash-keyed clips can only cover fixed text; the fallback covers the rest, so every
answer is audible without waiting on a full recording pass.

### WS3 — Background
- **Chosen: Polish + clean room default, LiDAR as opt-in.** Replace the hard 50/50 CSS band with
  a smooth gradient; ensure a solid/atmospheric backdrop sits behind the room so depth-tears show
  atmosphere not void; make the clean textured room the default and the torn "LiDAR" point-cloud
  an effect the existing „LiDAR-Ansicht" button opts into; soften the center mirror seam.
- Alternatives: CSS-only quick fix (leaves the torn look); full asset regeneration (slow).

### WS4 — „Senden" backend
- **Chosen: fix it now, via the cheapest working path = `anthropic`-direct.** Run
  `AGENT_BACKEND=anthropic` so Django answers with Claude directly (needs only `ANTHROPIC_API_KEY`,
  no n8n/Qdrant). Browser TTS (WS2) then voices the typed answer.
- The owner picked "include it now"; the **recommended** way to honor that without blocking on the
  unbuilt RAG is anthropic-direct. The full Qdrant+n8n path stays the separate project.
- **Open for owner confirmation** (see §7): anthropic-direct carries a per-query Claude API cost.

---

## 5. The "how" — decided design per workstream

### WS1 — Framed guide tile + new presenter
- **Rendering change in `district.js`:** stop drawing the `guide` mesh / `gu` uniforms / guide
  shader (L264-274) and its per-frame placement (L324-333). Keep the `video` (talk) and `idle`
  `<video>` elements, but mount them in a **DOM card** overlaid on `.d-stage`.
- **The card (new DOM + CSS in `district.css`):** a bottom-right / right-side "video-call" tile —
  rounded corners, 1px hairline border, soft drop shadow, subtle inner vignette; a small name/role
  label; an unobtrusive "talking" indicator. Uses brand tokens (near-black canvas `#02060a`,
  accent `#fb5e31`/`#b23c0a`). Responsive: smaller + repositioned on phones (today the guide moves
  above the chat on `small()`).
- **Asset:** new talking-head clip per language (de/en/ro/fr/ar) + an idle loop, with a chosen
  professional persona + matching voice, each a normal video with its own backdrop. Replaces
  `agent-*.mp4` / `agent-idle.mp4` (adds the missing fr/ar).
- **Disclaimer:** update "…und Guide sind KI-generiert" if the presenter concept changes
  (copy lives in the generated page → `frag/hero.html` + i18n, re-run gen/translate).
- **UI work gate:** invoke `ui-ux-pro-max` + `DESIGN-claude.md`/`brand/palette.json` before writing
  the card CSS; produce a visual mockup for owner sign-off before generating the (paid) clips.

### WS2 — Guide speaks
- **Premium clips:** run `tools/cinematic/voice.py` to emit `voice/<lang>.csv`; record each line
  in the chosen voice; drop `<hash>.mp3` into `assets/district/voice/<lang>/`; re-run `voice.py`
  to fill `voice.json`. Covers greeting + per-floor "what" + the 3 FAQ answers × 5 languages.
- **Browser fallback in `speak()` (`district.js:123-127`):** when `!clips.has(key(t))`, instead
  of returning, synthesize with `speechSynthesis` — pick a voice matching `lang`, respect the
  `sound` flag and `prefers-reduced-motion`, drive the talking video while speaking, stop on
  `onend`/`hush()`. (Relax the L116 "never browser voice" rule deliberately, as a graceful
  fallback only.)
- **Typed path (`d-ask.onsubmit` L150-156):** already calls `speak(a)` on success — the fallback
  makes it audible once WS4 returns real answers.

### WS3 — Background
- `district.css:6` → replace the 50/50 `linear-gradient` with a smooth multi-stop vertical
  gradient on the brand canvas; verify against the poster + WebGL-off fallback.
- Room: confirm/strengthen the `fill` backdrop plane (`district.js:256`) so it's visible behind
  the torn `surf`; make the default view the clean surface and gate the point-cloud/scan
  intensity on `scanOn` (the „LiDAR-Ansicht" button already toggles `scanOn` at L159); optionally
  ease the `discard` threshold (L255) for a cleaner default.
- Soften the skyline center mirror seam (L207/210/214) with a center blend/vignette.
- **UI work gate:** `ui-ux-pro-max`; mockup/preview before/after for owner sign-off.

### WS4 — „Senden" via anthropic-direct
- Confirm production `AGENT_BACKEND` + whether `ANTHROPIC_API_KEY` is set (read-only: ssh to VPS
  container env / live `curl /api/agent`). Do **not** restart shared infra (auto-mode rule).
- Set `AGENT_BACKEND=anthropic` + ensure `ANTHROPIC_API_KEY` present, so `/api/agent` answers
  without n8n/Qdrant. Confirm the non-Qdrant retrieval path in `knowledge.py` (Qdrant is only used
  under `qdrant_n8n`, `knowledge.py:124`) actually returns context in anthropic-mode.
- Verify end-to-end against a real floor question; confirm the frontend `askAgent` retry/timeout
  and the `PERSONAL[...]` fallback still behave.

### Small wiring fixes (builder's call, no decision needed)
- „Gratis-Audit" fallback URL (`script.js:70`) is not locale-/`cinematic`-aware → fix to a valid
  path on the live DE site.
- Make the guide visibly switch idle→talking whenever it answers (both clip and TTS paths).

---

## 6. Constraints
- **Clips are hash-keyed by exact text** — any copy change to a voiced line requires re-recording
  that line. Keep copy stable before a recording pass.
- **One voice per persona** — the voice must match the new avatar; don't mix engines (`voice.py`
  warns of this explicitly).
- **`district.*` + `assets/district/*` are hand-authored**; page copy is generated — edit the
  right layer and re-run generators only when copy changes.
- **Production runs Django** (confirmed in memory); ship via `deploy.sh --no-content` (re-applies
  idempotent layers) plus the district asset sync. Verify tool paths after the frontend-isolation
  move (`voice.py` ROOT resolves to `frontend/src` — spot-check before a recording pass).
- **Auto-mode:** shared-infra restarts (`gethub-traefik`, `gethub-postgres`) are blocked — avoid.
- **Five languages** (de/en/ro/fr/ar), RTL for ar; WebGL-off must still show the flat poster.
- **Asset generation costs credits/money** (HeyGen/ElevenLabs or higgsfield) — gated on owner
  approval of persona + budget.

## 7. What's left to the owner ("theirs")
1. **Avatar persona + tool — RESOLVED (owner, 2026-12-28):** design doc **approved**; proceed to
   plan + implementation. Presenter is a **male / neutral-corporate** figure (changed from the
   current female guide). Generated with **higgsfield**, driven in-session: produce **candidate
   stills first → owner picks one → then generate the talking clip(s)**. No HeyGen; voice becomes a
   higgsfield/chosen voice that matches the new male persona (update `voice.py`'s voice id).
2. **Still-selection** sign-off (the one remaining look decision) happens in the stills round, as the
   first implementation step.
3. **Disclaimer wording** if the presenter concept changes. (Minor; settle at build time.)

## 8. What's left to the builder
- Exact card layout/animation, gradient stops, shader threshold tuning — within `ui-ux-pro-max` +
  brand tokens, with mockups for sign-off.
- The `speechSynthesis` voice selection per language and the talking-video drive.
- The deploy/verify steps.

---

## 9. Production recon results (2026-12-28) — authoritative; supersedes conflicting notes above

Read-only checks against prod (`georgeai-app` container) + a live `/api/agent` call, run after the
builder review. These close the review's two biggest risks and shrink the scope:

- **WS4 is already working — no backend work needed.** Prod runs `AGENT_BACKEND=local` (the
  Claude-direct path; `answer.py:87` treats anything ≠ `qdrant_n8n` as this path), `ANTHROPIC_API_KEY`
  is set, `QDRANT_URL`/`N8N_AGENT_URL` are unset. A live POST to `/api/agent`
  (`room=software, lang=de, "Wie lange dauert ein typisches Projekt?"`) returned **HTTP 200 with a
  real German answer**. The Dec-26 log errors were the test suite, not prod. **WS4 reduces to: add
  voice (WS2) so the already-correct answer is spoken; no config change, no n8n, no cost decision.**
- **Knowledge base is populated:** 9 towers / 36 floors / 85 documents / **223 chunks** / 174 FAQs /
  1 avatar. The review's "empty-KB deflection" risk does not apply.
- **All 9 frontend tower slugs exist as `Tower` rows** (`avatars, voice, seo, automation, software,
  calls, machine-learning, leads, assistants`). The review's "3 towers 410" risk came from an
  archived import map and does **not** apply — no slug migration.
- **Deploy path confirmed:** `frontend/build.sh:apply_pages()` copies `frontend/src/pages/.` into
  `frontend/dist/` on every build (incl. `--no-content`), so `district.js/.css` edits and new
  `assets/district/*` clips ship via `deploy.sh`. (`qdrant` + `rag-service` containers also run on
  the VPS — relevant only to the separate RAG project, not here.)

### Builder-review items folded in as design decisions (builder's call)
- **WS1 clip brief (firm requirement):** the talking clip must be a **generic, neutral speaking
  loop** (mouth motion not locked to any script), because `speak()` plays the talk video **muted**
  as a visual while separate audio (mp3 or TTS) plays. A script-locked lip-sync clip would visibly
  mouth the wrong words on every answer. A separate script-synced **greeting** clip (with its own
  baked audio, used by `greet()`) is optional/additional. Put this in the generation brief.
- **WS2 sequencing:** ship **browser-TTS-first** (works the moment the code lands), then add the
  premium hash-keyed clips after the persona/voice is signed off — the clips are gated on the §7.1
  decision and a manual recording pass. "Both" still holds; TTS is the always-available layer.
- **WS2 Ton-control fix:** `enter()` hides `#d-sound` for fr/ar when there's no video and no clips
  (`district.js:185`). That condition must change so the „Ton" control exists wherever TTS can fire,
  or the anti-goal ("audio that fires without respecting Ton") is violated by construction.
- **`voice.py` carries the old "Daphne" ElevenLabs voice id** — update it to the chosen new voice
  before any recording pass (it must match the new avatar; §6).
