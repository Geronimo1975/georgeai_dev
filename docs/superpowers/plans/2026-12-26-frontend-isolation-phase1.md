# Front-end Isolation — Phase 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Gather the marketing front-end + console static shell under one `frontend/` tree that talks to the backend only through `/api/*`, with the build pipeline extracted to `frontend/build.sh`, so a future backend is interchangeable behind the seam.

**Architecture:** Same-origin headless (Variant A). `backend/` stays at the repo root (it anchors Django's `ROOT_DIR`). Each task moves one concern and repoints its path binding in the same commit, so the deploy stays green per commit. The riskiest op (extracting the 46 KB `deploy.sh` build half) is done first, with no file moves, so it is verified in isolation.

**Tech Stack:** Bash (`deploy.sh`/`build.sh` + `apply_*` layers), Python 3 layer scripts, Django 5.2 (django-environ), nginx + Docker Compose, Traefik.

**Spec:** `docs/superpowers/specs/2026-12-26-frontend-isolation-design.md` (read it — this plan argues from it).

## Global Constraints

- `backend/` MUST stay at the repo root — `ROOT_DIR = BASE_DIR.parent` is derived from `backend/backend/settings.py`'s location. Do not nest it.
- The **marketing site stays byte-for-byte** as it renders today (N1). Same-origin only — no CORS, no token auth, no change to `auth.js`.
- `uploads/` (Django `MEDIA_ROOT`) stays at the repo root — backend data, not front-end.
- Every commit leaves the deploy green. Tracked paths move with `git mv`; untracked with `mv`.
- Per-task verification is the **push-blocked local build** (never a real deploy):
  `GEORGEAI_SSH_HOST="nohost.invalid" ./deploy.sh --no-content` — all `apply_*` layers print their `✓`, then it dies at the ssh gate (`✗ cannot reach … over ssh`) before any rsync. Plus `cd backend && python manage.py check`.
- The **prod cutover (Task 6) executes only inside an explicitly authorized deploy** — it cannot be verified under the no-push rule, and needs `deploy/backend.env` values the user supplies.

## Review Focus

- **Half-repointed path → silent layer skip** (the `idn/` lesson: `apply_*` warns + returns 0 instead of failing). Each move task greps the build log for that layer's own `✓` line, not just overall exit. → pinned in Tasks 2, 3, 5.
- **Console session/CSRF after static conversion** → login/logout breaks. → smoke test in Task 5.
- **`/auth.js` route after assets move** → 404 for the injected bridge. → check in Task 3.
- **`generate_service_pages.py` JSON path arg after data move** → service pages vanish from `dist/`. → check in Task 2.
- **Prod bind-mount vs rsync target mismatch** → nginx serves an empty root. → verified by deploy.sh's own health checks in Task 6.

---

### Task 1: Extract `frontend/build.sh` from `deploy.sh` (pure refactor, no moves)

**Files:**
- Create: `frontend/build.sh`
- Modify: `deploy.sh` (move the build phase out; keep arg-parse + ssh + rsync + compose + health)

**Interfaces:**
- Produces: `frontend/build.sh` runs the full local build (unpack + every `apply_*` layer + the template mirror) against the current paths and leaves `./site` ready. `deploy.sh` invokes it (`bash "$PROJECT_DIR/frontend/build.sh" "$@"` or `source`), then does only the remote half. All `*_DIR` paths are UNCHANGED in this task (still `pages/`, `seo/`, … at root; output still `site/`).

- [ ] **Step 1: Baseline** — run the push-blocked build, confirm green, save the layer `✓` lines as the expected output:
  `GEORGEAI_SSH_HOST="nohost.invalid" ./deploy.sh --no-content 2>&1 | tee /tmp/baseline-build.log`
- [ ] **Step 2: Move the build phase** into `frontend/build.sh` — the unpack, all `apply_*` function definitions, the `main()` build section up to "content ready", and the `TEMPLATE_DIR` mirror. Keep the shared header (`set -euo pipefail`, helpers `ok/warn/die/step`, the `*_DIR` var block) in whichever file needs it; `build.sh` needs the vars + helpers, so define them there and have `deploy.sh` re-source or pass through.
- [ ] **Step 3: Thin `deploy.sh`** to: arg-parse (`--no-content`), call `build.sh`, then the existing ssh/rsync/compose/migrate/health block unchanged.
- [ ] **Step 4: Verify identical build** — `GEORGEAI_SSH_HOST="nohost.invalid" ./deploy.sh --no-content 2>&1 | tee /tmp/t1-build.log` then `diff <(grep '✓\|✗\|!' /tmp/baseline-build.log) <(grep '✓\|✗\|!' /tmp/t1-build.log)`. Expected: no diff; dies at ssh gate.
- [ ] **Step 5: Django check** — `cd backend && python manage.py check`. Expected: `System check identified no issues`.
- [ ] **Step 6: Commit** — `git add deploy.sh frontend/build.sh && git commit -m "refactor(deploy): extract build half into frontend/build.sh"`

---

### Task 2: Move marketing source + data + media into `frontend/src/`; repoint `build.sh`

**Files:**
- Move: `exports/`→`frontend/src/export/`, `pages/ seo/ hero/ brand/ images/ blog/ idn/ tools/`→`frontend/src/<same>/`, `Media/`→`frontend/src/media/`, `georgeai_services.json georgeai_work.json`→`frontend/src/data/`
- Modify: `frontend/build.sh` (`SEO_DIR PAGES_DIR BRAND_DIR IMAGES_DIR HERO_DIR IDN_DIR EXPORTS_DIR` + inline `blog/ tools/` refs + the `generate_service_pages.py` JSON arg), `backend/towers/management/commands/import_turnuri.py` (docstring `../agent/module` → note it is archived)

**Interfaces:**
- Consumes: `build.sh` from Task 1.
- Produces: all marketing build inputs live under `frontend/src/`; `build.sh` reads them there; output still `./site` (changed in Task 4).

- [ ] **Step 1: `git mv`** each dir/file above (all are tracked → `git mv`; confirm with `git ls-files --error-unmatch` first).
- [ ] **Step 2: Repoint** every `*_DIR` var in `frontend/build.sh` to `$PROJECT_DIR/frontend/src/<name>`, the `blog/`/`tools/` inline paths, and the `generate_service_pages.py "$PROJECT_DIR/frontend/src/data/georgeai_services.json"` arg + the blog dir arg.
- [ ] **Step 3: Fix the data readers** — update `frontend/src/seo/apply_content.py` and `generate_service_pages.py` if they resolve the JSON relative to themselves; update `frontend/src/tools/cinematic/gen.py`/`merge_frag.py` `parents[2]` anchors (manual-run, not build-critical, but fix now).
- [ ] **Step 4: Build check** — run the push-blocked build; **grep the log for each layer's own `✓`**: `seo files`, `generated … service pages`, `pages:`, `idn:`, `image layer`, `hero`. Expected: all present (no "not found — skipping").
- [ ] **Step 5: Django check** — `cd backend && python manage.py check`. Expected: no issues.
- [ ] **Step 6: Commit** — `git commit -m "refactor(frontend): move marketing source/data/media under frontend/src/"`

---

### Task 3: Move front-end JS (`backend/assets/`) → `frontend/src/assets/`; repoint ASSETS_DIR + the `/auth.js` route

**Files:**
- Move: `backend/assets/{auth.js,audit.js,analytics.js,avatar.js,avatar/}`→`frontend/src/assets/`
- Modify: `frontend/build.sh` (`ASSETS_DIR`), `backend/backend/settings.py` (`ASSETS_DIR`), `backend/backend/views.py` (`auth_js`)

**Interfaces:**
- Produces: the 4 JS clients + `avatar/` live in `frontend/src/assets/`. `build.sh`'s `apply_assets` copies them from there into the site. The Django `/auth.js` route still serves `auth.js`.

- [ ] **Step 1: `git mv`** the 4 JS files + `avatar/` to `frontend/src/assets/`.
- [ ] **Step 2: Repoint build** — `ASSETS_DIR="$PROJECT_DIR/frontend/src/assets"` in `frontend/build.sh`.
- [ ] **Step 3: Repoint Django** — set `ASSETS_DIR = ROOT_DIR / "frontend" / "src" / "assets"` in `settings.py` (it leaves `backend/`, so it is no longer `BASE_DIR/assets`). `auth_js` in `views.py` reads `settings.ASSETS_DIR / "auth.js"` — unchanged logic, new path.
- [ ] **Step 4: Build check** — push-blocked build; grep log for `✓ frontend assets: auth.js audit.js analytics.js avatar.js`. Expected: present.
- [ ] **Step 5: `/auth.js` smoke** — `cd backend && python manage.py shell -c "from django.test import Client; r=Client().get('/auth.js'); print(r.status_code, r['Content-Type'])"`. Expected: `200 text/javascript`.
- [ ] **Step 6: Commit** — `git commit -m "refactor(frontend): move JS API clients to frontend/src/assets/"`

---

### Task 4: Build output → `frontend/dist/`; collapse the `site/` + mirror duplication

**Files:**
- Modify: `frontend/build.sh` (`SITE_DIR`, drop the `TEMPLATE_DIR` mirror), `backend/backend/settings.py` (`FRONTEND_DIR` default), `backend/.env.example`, `deploy.sh` (rsync source), `.gitignore`
- Delete: `site/`, `frontend/template/` (regenerated build output)

**Interfaces:**
- Produces: one build output `frontend/dist/`. Django's `FRONTEND_DIR` defaults to it; `deploy.sh` rsyncs it (remote target renamed in Task 6, not here).

- [ ] **Step 1:** `SITE_DIR="$PROJECT_DIR/frontend/dist"` in `build.sh`; delete the `TEMPLATE_DIR` mirror block (the mirror and the web root are now one dir).
- [ ] **Step 2:** `FRONTEND_DIR` default → `str(ROOT_DIR / "frontend" / "dist")` in `settings.py`; update `backend/.env.example` and the `.gitignore` entries (`site/`, `frontend/template/` → `frontend/dist/`).
- [ ] **Step 3:** `rm -rf site frontend/template` (gitignored build output — safe).
- [ ] **Step 4: Build check** — push-blocked build; expected `✓ content ready: ./frontend/dist` (or the renamed path) and all layers green.
- [ ] **Step 5: Serve smoke** — `cd backend && python manage.py shell -c "from django.test import Client; print(Client().get('/index.html').status_code)"`. Expected: `200` (served from `frontend/dist/`).
- [ ] **Step 6: Commit** — `git commit -m "refactor(frontend): single build output frontend/dist/, drop the template mirror"`

---

### Task 5: Console static → `frontend/src/console/`; convert `index.html` to a static shell

**Files:**
- Move: `backend/console/static/console/{app.js,app.css,fonts/,vendor/,brand-mark.svg}`→`frontend/src/console/` (keep `admin.css` + `brand-mark.svg` where jazzmin/admin needs them — see Step 1)
- Modify: `frontend/build.sh` (copy `frontend/src/console/` into `dist/console-assets/` or similar), `backend/console/templates/console/index.html` (→ static shell), `backend/console/views.py` (`console_page` serves the static shell)

**Interfaces:**
- Consumes: the `/api/console/v1/bootstrap` endpoint (unchanged).
- Produces: `/console/` serves a static shell that loads `app.js` and bootstraps via the API; `backend/` serves only `/api/console/v1/*` + console auth for it.

- [ ] **Step 1: Split admin vs app assets** — `admin.css` + `brand-mark.svg` are referenced by `JAZZMIN_SETTINGS` (`custom_css`, `site_logo`) via `collectstatic`; keep those served by Django static. Move only the console-app assets (`app.js`, `app.css`, `fonts/`, `vendor/`) to `frontend/src/console/`.
- [ ] **Step 2: Write the failing smoke test** in `backend/console/tests.py`:
  ```python
  def test_console_shell_is_static_and_bootstraps(self):
      # shell served without Django template context, app.js referenced by absolute path
      r = self.client.get("/console/")
      self.assertEqual(r.status_code, 200)
      self.assertNotIn(b"{%", r.content)          # no unrendered template tags
      self.assertIn(b"/console/app.js", r.content) # absolute asset path
  ```
- [ ] **Step 3: Run it, verify it fails** — `cd backend && python manage.py test console.tests.<Class>.test_console_shell_is_static_and_bootstraps`. Expected: FAIL.
- [ ] **Step 4: Convert `index.html`** to a static shell: replace `{% static 'console/x' %}` with absolute `/console/x`, drop `{% extends %}`/`{% block %}` (inline base), and inject the CSRF token from the `csrftoken` cookie in JS (as `auth.js` does) instead of `{% csrf_token %}`. `build.sh` copies the converted shell + console-app assets into `dist/`. `console_page` returns it as a file.
- [ ] **Step 5: Run the smoke test + existing console tests** — `python manage.py test console`. Expected: PASS (shell static, auth/login tests still green = A3 satisfied).
- [ ] **Step 6: Build check** — push-blocked build green.
- [ ] **Step 7: Commit** — `git commit -m "refactor(console): serve the SPA shell + assets as static from frontend/"`

---

### Task 6: Prod cutover — compose mounts + rsync target rename  *(executes only in an authorized deploy)*

> **Amended after the final whole-branch review (see ledger "Ruling R4").** The original
> Task 6 renamed only the **web** nginx mount + the rsync target. But Task 5 made the **Django
> app container** (`georgeai-app`) the server for `/console/*`: nginx `^~ /console/`
> (nginx.conf:107) proxies *every* `/console/*` request to Django, and `console_page` returns
> both the console shell and its SPA assets as `FileResponse`s read from
> `settings.FRONTEND_DIR/console/…`. `georgeai-app` builds from `./backend` and today mounts
> **only** `./uploads`, so after cutover `/opt/georgeai/frontend/dist/console/` would not exist
> inside that container and **the whole console (shell + login + landing + assets) would 404**.
> The marketing site is unaffected (nginx serves it from its own `frontend/dist` mount); this
> gap is specific to the Django-served `/console/*` subtree. Fix: bind-mount the *same*
> rsynced `frontend/dist` into `georgeai-app` at `/frontend/dist` — reuses the existing rsync
> delivery, no second copy, and (per R4' below) needs no `backend.env` change. (Alternative not
> taken: an nginx `location` rule serving `/console/*.{js,css,woff2}` statically and proxying
> only the shell — rejected because it reopens the `^~ /console/` block that Task 5's R3
> deliberately left untouched, and splits console serving across two systems.)
>
> **Mechanism refined at cutover (Ruling R4'), after inspecting the live container:**
> `WORKDIR=/app` + `COPY . .` put `backend/` at `/app`, so `BASE_DIR=/app`, `ROOT_DIR=/`, and
> the settings default `FRONTEND_DIR = ROOT_DIR/frontend/dist` = **`/frontend/dist`** in the
> container. `printenv` on the live container shows `FRONTEND_DIR` **UNSET** (also `ASSETS_DIR`,
> `STATIC_ROOT`; `MEDIA_ROOT=/data/uploads` from the Dockerfile). So mounting `frontend/dist` at
> `/frontend/dist` makes the unset default resolve to the real files — **no `backend.env` edit**
> (never touch the unreadable secrets file). `docker compose up -d` recreates both containers on
> the volume-spec change; `nginx.conf` is untouched (it names the container path, not the host
> dir), so no force-recreate/nginx edit.

**Files:**
- Modify: `deploy/docker-compose.yml`:
  - **web** container: `./site:/usr/share/nginx/html` → `./frontend/dist:/usr/share/nginx/html`
  - **app** container (`georgeai-app`): ADD `- ./frontend/dist:/frontend/dist:ro` to `volumes`
    (alongside the existing `./uploads` mount) — the console-404 fix; `/frontend/dist` is the
    container's unset-`FRONTEND_DIR` default (`ROOT_DIR=/` inside the container; see R4').
  - the header comment (compose:6-8) that lists `./site` → `./frontend/dist`.
- Modify: `deploy.sh` (rsync dest `"$SSH_HOST:$REMOTE_DIR/site/"` → `…/frontend/dist/`; the
  `ssh mkdir "$REMOTE_DIR/site"` at the top of step 3 → `…/frontend/dist`; the header `./site`
  doc lines folded in here; the `--help` `sed -n '9,Np'` range set to the real header length).
  NO `nginx.conf` change, NO force-recreate change needed (compose `up -d` recreates on the
  volume-spec change).
- `deploy/backend.env`: **no change** — `FRONTEND_DIR` stays UNSET (verified on the live
  container) so the default `/frontend/dist` (= the new app mount) applies;
  `MEDIA_ROOT=/data/uploads` is baked into the Dockerfile, unchanged.

**Interfaces:**
- Consumes: `frontend/dist/` from Task 4 (the rsynced build output on the server host).
- Produces: prod nginx serves `frontend/dist/` as the web root; the Django container sees the
  same `frontend/dist/` at `FRONTEND_DIR`, so `console_page` and `serve_frontend` resolve.

**Note — the vestigial `/auth.js` Django route (final-review Minor):** `auth_js`
(views.py) reads `settings.ASSETS_DIR` = `frontend/src/assets` (SOURCE), which the deploy
never rsyncs (only `frontend/dist` ships). So Django's `/auth.js` route would 404
server-side even with the dist mount. This is **not** a cutover defect: in production nginx
serves `/auth.js` from the web root (`apply_assets` copies it into `frontend/dist`), and
nothing proxies `/auth.js` to Django — the Django route is vestigial in the headless design.
Leave it for a Phase 2 that makes Django the edge; do not change `ASSETS_DIR` here.

- [ ] **Step 1:** Edit the **web** compose mount, ADD the **app** compose mount
  (`- ./frontend/dist:/frontend/dist:ro`), the `deploy.sh` rsync dest + `ssh mkdir`, and fold in
  the deferred deploy.sh header `./site` → `frontend/dist` doc updates + the `--help` range (R2
  is now satisfiable — this task owns the remote-path rename). No `nginx.conf` change, no
  `backend.env` change.
- [ ] **Step 2: User gate** — authorization only. `FRONTEND_DIR` stays UNSET (verified on the
  live container → default `/frontend/dist` applies), so there are no `backend.env` values to
  collect. **Do not run a real deploy without the user's explicit go.**
- [ ] **Step 3: Authorized deploy** — the user explicitly authorizes a real `./deploy.sh`. It
  rsyncs `frontend/dist/` to the renamed remote path, re-uploads compose, `up -d` recreates
  BOTH containers on the volume-spec change (so the new app mount attaches), runs migrate, runs
  its own health checks (container health, `/api/auth/me`, apex→200, www→301).
- [ ] **Step 4: Verify live** — marketing: `curl -sI https://georgeai.dev | head -5` (200),
  `curl -sI https://www.georgeai.dev/ | grep -i location` (→ apex), spot-check `/cinematic/`,
  `/pricing/`. **Console (proves the app-container mount worked):**
  - `curl -sI https://georgeai.dev/console/app.js` → **200**, `content-type: application/javascript`
  - `curl -sI https://georgeai.dev/console/app.css` → **200**, `content-type: text/css`
  - `curl -sI https://georgeai.dev/console/fonts/<one>.woff2` → **200**
  - `curl -sI https://georgeai.dev/console/` (anon) → **302** to `/console/login/` (a 404/500
    here = the app container still can't see the shell file → the mount/`FRONTEND_DIR` is wrong).
  A single `/console/` check is NOT enough — it only exercises the shell, not the asset branch.
- [ ] **Step 5: Commit** — `git commit -m "chore(deploy): serve frontend/dist/ in production"`

---

## Notes for the executor

- `tests/test_payments_pipeline.py` and `tests/test_pricing_palette.py` reference the pricing page under `pages/` (now `frontend/src/pages/pricing/`). After Task 2, run them (`python3 tests/test_pricing_palette.py`) and update any hardcoded path.
- Task 5 is the only task that changes front-end behavior (console shell); the marketing site is untouched throughout (N1).
- If any task's build check shows a `! … not found — skipping` for a layer you just moved, the repoint is incomplete — fix before committing (Review Focus #1).
