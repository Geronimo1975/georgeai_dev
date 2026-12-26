# Design: Front-end isolation (same-origin headless) + console isolation

_Date: 2026-12-26 · Status: **APPROVED (Phase 1)** by user 2026-12-26 · Branch: `chore/drop-dead-hero-entrance`_

## Intent & why

Rearrange the repository so the **front-end becomes an isolated unit that talks to the
backend only through `/api/*`**, so the **future backend is interchangeable** behind that
seam. The marketing site is kept **byte-for-byte as it renders today**; the console
front-end is **deliberately converted** from Django-rendered to static as part of isolating
it (user decision).

Today the front-end source is scattered across ~11 top-level dirs plus `backend/assets/`,
the backend both serves HTML (`serve_frontend`, console templates) and hosts front-end JS,
and the build pipeline is fused into a 46 KB `deploy.sh`. The goal is one `frontend/` tree,
one `backend/` API, a split `build.sh`, and a declared API contract.

## User decisions (from brainstorming, 2026-12-26)

1. **Variant A — same-origin isolation** (not cross-origin B, not repo split C).
2. **Prod cutover is in scope** (not local-only): the remote serving layout changes too.
3. **`deploy.sh` is split** into `frontend/build.sh` (build) + root `deploy.sh` (orchestration).
4. **Console is isolated too** (not left as a Django app).
5. _(author's call)_ **`uploads/` stays at repo root** as MEDIA_ROOT (backend data, zero-touch).

## Phasing (this is two projects — do in order)

The console splits into an easy half and a hard half (see Constraints). Rather than one
oversized change, split the work:

- **Phase 1 (this design):** marketing-site isolation into `frontend/`; `deploy.sh` →
  `build.sh` + orchestrator; prod cutover; console **static assets** move to `frontend/`;
  console **SPA shell `index.html`** converted to static (thin — 10 structural Django tags).
- **Phase 2 (separate design, brainstormed later):** convert `landing.html` (273 lines, 36
  server-side i18n refs, bound to `HostLanguageMiddleware`) to static + client-side i18n —
  or consciously keep it Django-rendered. This is a front-end architecture change and is the
  only piece that truly touches "keep the front-end."

## Goals (Phase 1)

- **G1** — All marketing front-end source, data, assets and the build pipeline live under
  one `frontend/` tree, including a `frontend/build.sh`.
- **G2** — `backend/` keeps only API/admin; the 4 site JS clients (`auth.js`, `audit.js`,
  `analytics.js`, `avatar.js`) and the console static assets move to the front-end.
- **G3** — The front-end↔backend boundary is the documented `/api/*` contract.
- **G4** — The live site keeps working after every step (deploy stays green).
- **G5** — Collapse `site/` + `frontend/template/` into one build output `frontend/dist/`.
- **G6** — The console SPA (`index.html`) is served as a static shell that bootstraps via
  `/api/console/v1/bootstrap`; the backend serves only `/api/console/v1/*` + auth for it.

## Non-goals

- **N1** — No change to how the **marketing site** renders or authenticates (session-cookie +
  CSRF, same-origin). Cross-origin/token auth is Variant B, deferred.
- **N2** — No split into separate git repositories.
- **N3** — Not building the future backend here — only preparing the seam.
- **N4** — `landing.html` i18n conversion is **Phase 2**, not here.

## Anti-goals (failure even if it "works")

- **A1** — Breaking the live deploy because a `deploy.sh`/compose/nginx path was missed (the
  `idn/` lesson: silent degradation hides breakage).
- **A2** — Moving a Django-bound dir without updating its binding (backend 500s / serves nothing).
- **A3** — Converting the console SPA shell in a way that breaks its session/CSRF auth.

## Constraints (load-bearing)

**Django path contract** (`settings.py`): `ROOT_DIR = backend/.parent` → **`backend/` stays at
repo root**. `FRONTEND_DIR` (env ✅) → repoint to `frontend/dist/`. `ASSETS_DIR = backend/assets`
(hardcoded) → assets leave → edit settings / drop the `/auth.js` route. `MEDIA_ROOT = ROOT_DIR/uploads`
(env ✅) → **uploads/ stays**. `STATIC_ROOT` (hardcoded) → still holds console static for whitenoise
unless console assets are served as plain files from `dist/`.

**Prod serving (cutover scope):** `deploy.sh:883` rsyncs to `$REMOTE_DIR/site/`; `docker-compose.yml`
bind-mounts `./site:/usr/share/nginx/html`, `./uploads:/data/uploads`, `./uploads/ecrane:...`.
Cutover = rename the rsync target + the `./site` mount to `frontend/dist`, re-upload compose,
restart the container. **Cannot be verified under the no-push rule** → executes only in an
**authorized deploy**, and needs `deploy/backend.env` values (`FRONTEND_DIR`, `MEDIA_ROOT`),
which are unreadable from here — the user provides them or runs that step.

**Console coupling:** `index.html` = thin shell (10 structural Django tags; `{% static %}`,
`{% csrf_token %}`) + `app.js` already calls `/api/console/v1/*` → easy static conversion
(absolute asset paths, CSRF from cookie). `landing.html` = 36 server-side i18n refs → Phase 2.
Console static lives in `backend/console/static/console/` (app.js, app.css, fonts, vendor,
brand-mark.svg) — these move to the front-end.

**Verified safe:** the backend reads **no** front-end source dir or the two JSON data files at
runtime; `backend/assets/` holds exactly the 4 JS files + `avatar/`; the build-critical JSON
reader (`generate_service_pages.py`) takes its path as an argument (one edit). The cinematic
generator (`tools/cinematic/gen.py`) reads JSON via hardcoded `parents[2]` and is **not** run by
`deploy.sh` (manual) — its paths update when data moves, builder-decidable.

## Approaches considered

- **A — Same-origin isolation (CHOSEN, full version).** One `frontend/` tree; `backend/` API-only
  in structure; nginx serves `frontend/dist/` and proxies `/api/*`; one origin → no CORS, no
  marketing-site auth rewrite. Now includes prod cutover + `build.sh` split + console isolation.
- **B — Cross-origin decoupled.** Rejected: CORS + token auth → marketing-site rewrite (violates N1).
- **C — Two git repos.** Rejected: overkill; loses single-deploy.

## Target structure (Phase 1)

> Internal naming under `frontend/` is the author's proposal, easy to adjust. Three zones:
> `frontend/` (static site + console shell), `backend/` (API), shared ops at root.

```
frontend/
  src/
    export/      # was exports/
    pages/  seo/  hero/  brand/  images/  blog/  idn/  tools/   # was the root dirs
    assets/      # was backend/assets/ (auth.js, audit.js, analytics.js, avatar.js, avatar/)
    console/     # was backend/console/static/console/ (app.js, app.css, fonts, vendor, svg)
                 #  + index.html converted to a static shell (login.html later if trivial)
    data/        # was georgeai_services.json, georgeai_work.json
    media/       # was Media/
  build.sh       # extracted build half of deploy.sh (unpack + ~15 apply_* layers + mirror→dist)
  dist/          # build output (was site/ AND frontend/template/) — gitignored

backend/         # API + admin + console API/auth (stays at repo root — ROOT_DIR anchor)
                 #  console/ keeps: views (api), auth_views, copy, llm, middleware, models, prompts,
                 #  templates/console/landing.html (Phase 2), admin templates. Static assets leave.

deploy.sh        # orchestration: calls frontend/build.sh, rsync frontend/dist + backend, compose, health
deploy/  tests/  cron/  scripts/  docs/  .github/   uploads/   # shared ops + backend data at root
CLAUDE.md  AGENTS.md  README.md  Arhive/
```

### API seam (survives a backend swap)

| From | Endpoint | Purpose |
|---|---|---|
| `auth.js` | `POST /api/auth/{signup,login,logout}`, `GET /api/auth/me` | session auth |
| `avatar.js` | `POST /api/agent`, `GET /api/agent/info`, `/api/agent/screens` | site avatar (towers) |
| console `app.js` | `/api/console/v1/*` (bootstrap, conversations, messages, search, styles…) | console SPA |
| `audit.js` | external n8n webhook | lead audit (already backend-independent) |
| `analytics.js` | GA4 (consent-gated) | analytics (no backend) |

## Decided vs left to the builder

**Decided:** all 5 user decisions above; phasing; one `frontend/` tree + `build.sh`; the 4 JS +
console static move; `index.html` → static shell; `uploads/` stays; the API seam; `site/` + mirror
→ `frontend/dist/`.

**Left to the implementation plan (writing-plans):**
- Exact per-file/dir move list (tracked → `git mv`, untracked → `mv`).
- `deploy.sh` → `frontend/build.sh` extraction (the ~15 `apply_*`, unpack, mirror) + the thinned
  orchestrator; keep idempotency + green-deploy per commit.
- Settings/compose/nginx edits: `FRONTEND_DIR` default + `.env.example`; `ASSETS_DIR`/`auth.js`
  route fate; console static serving (whitenoise vs plain files from `dist/`); compose `./site`
  mount + rsync target rename; `deploy/backend.env` prod values (**user-provided**).
- `index.html` static conversion (absolute asset paths, CSRF-from-cookie) without breaking auth (A3).
- Cleanup: `import_turnuri.py` docstring points at `../agent/module` (now archived).
- Verification per step: local push-blocked build (`GEORGEAI_SSH_HOST=…invalid ./deploy.sh --no-content`)
  + `python manage.py check`; the prod cutover runs only in an authorized deploy.
- Sequencing so each commit leaves the deploy green.

## Open items for the user (at approval)

- **O1 (Phase 2 trigger):** `landing.html` — convert to static + client-side i18n, or keep it
  Django-rendered? Decides whether `serve_frontend` + `HostLanguageMiddleware` stay. Brainstormed
  as a separate design after Phase 1.
- **O2 (blocks only the prod cutover):** confirm `deploy/backend.env` `FRONTEND_DIR` / `MEDIA_ROOT`,
  or run the prod step yourself — unreadable from here, and the no-push rule blocks verifying it.
