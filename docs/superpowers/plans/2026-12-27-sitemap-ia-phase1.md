# Sitemap & IA — Phase 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Re-architect the crawlable `/services/` SEO pages into a 5-cluster hub-and-spoke taxonomy with keyword slugs, a regenerated sitemap, and 301 redirects from the old flat URLs — without touching the cinematic site, the SPA export, or the towers/RAG.

**Architecture:** `georgeai_services.json` becomes the single source of truth for cluster + slug + legacy-slug data. `generate_service_pages.py` reads it to emit nested pages (`/services/<cluster>/<slug>/`), five cluster hub pages, a grouped top hub, and the sitemap. Django's catch-all serves 301s for old flat URLs, built from the same JSON. The five URL clusters are the migration *target* for the 6 towers and 3 cinematic pillars — not reconciled here.

**Tech Stack:** Python 3 stdlib (the generator and `tests/` are dependency-free), Django 5.2 (redirects + test client).

**Spec:** `docs/superpowers/specs/2026-12-27-sitemap-ia-design.md`

## Global Constraints

- English slugs on both domains + `hreflang` for language (no localized slugs in Phase 1).
- Service `name` stays synced with the design-tool export; only `slug`/`cluster`/`old_slugs` are added.
- **No changes** to: `/` routing, the `/cinematic/` prefix, the SPA export + `deploy.sh apply_*` layers, `backend/towers/*`, Qdrant/RAG, `Page` data.
- `frontend/dist/` is build output (gitignored) — produced by the generator via `deploy.sh`, never hand-edited.
- Redirects ship *with* the new URLs (same change), never after — no 404 window.
- The generator must stay stdlib-only (matches the `tests/` convention).
- Base branch: `refactor/frontend-isolation`.
- 5 clusters, slugs exactly: `software-development`, `automation`, `crm-erp`, `seo-aio-geo`, `ai-solutions`.

## Review Focus

- **Cluster-slug reuse must not self-redirect.** `/services/automation/` and `/services/seo-aio-geo/` are old *service* URLs whose slug equals a *cluster* slug; after Phase 1 they are the live cluster hubs. They must return 200 (hub), never 301 (a self-redirect loop). → test in Task 4.
- **Old flat URLs with a distinct new path must 301** (the other 14, e.g. `/services/django/` → `/services/software-development/django-development/`). → test in Task 4.
- **Sitemap completeness:** the new sitemap must list all 5 hubs + 16 service pages + pricing + blog + the existing `/cinematic/*` entries, and must NOT list any old flat `/services/<slug>/` URL. → test in Task 2.
- **Canonical/breadcrumb depth:** each service page's canonical is its nested URL and its JSON-LD `BreadcrumbList` has 4 levels (Home › Services › Cluster › Service). → test in Task 3.
- **Trailing slash:** old URLs without a trailing slash (`/services/django`) resolve to the same 301 as with it. → test in Task 4.

---

### Task 1: Service catalog — add `clusters`, `slug`, `cluster`, `old_slugs`

**Files:**
- Modify: `frontend/src/data/georgeai_services.json`
- Test: `tests/test_services_catalog.py`

**Interfaces:**
- Produces: top-level `clusters: [{slug, name, intro, description}]` (5 entries, in commercial order); each `services[i]` gains `slug: str`, `cluster: str` (a cluster slug), `old_slugs: [str]` (historical flat slugs). The `categories`/`cat` fields stay for backward compatibility.

Cluster slugs + members (new `slug` ← `old_slugs`):
- `software-development`: python-development←[python-programming], django-development←[django], saas-development←[saas-projects], api-integration←[api-integration-data-analytics]
- `automation`: n8n-automation←[automation], lead-generation←[lead-generation], email-marketing←[email-marketing]
- `crm-erp`: custom-crm←[crm], micro-erp←[micro-erp]
- `seo-aio-geo`: seo-optimization←[seo-aio-geo], conversion-optimization←[web-design-optimization], web-design←[web-design]
- `ai-solutions`: ai-consulting←[ai-consultant], ai-chatbot←[ai-chatbot], ai-phone-agent←[ai-phone-calls], rag-development←[rag]

- [ ] **Step 1: Write the failing test** `tests/test_services_catalog.py`

```python
# Load frontend/src/data/georgeai_services.json and assert the data contract:
def test_every_service_has_cluster_and_slug():   # all 16 have non-empty slug + cluster
def test_clusters_defined_and_ordered():         # 5 clusters, slugs == the 5 above, each has name+intro
def test_cluster_refs_valid():                   # every service.cluster is a defined cluster slug
def test_slugs_unique_within_cluster():          # (cluster, slug) pairs unique
def test_old_slugs_cover_all_legacy():           # union of old_slugs == the 16 current slugify(name) values
```

- [ ] **Step 2: Run to verify it fails** — `python3 tests/test_services_catalog.py` → FAIL (keys missing).
- [ ] **Step 3: Edit `georgeai_services.json`** — add the `clusters` array and the three fields per service, per the table above. Write cluster `intro`/`description` as 1–2 sentence English marketing copy consistent with the existing service taglines.
- [ ] **Step 4: Run to verify it passes** — `python3 tests/test_services_catalog.py` → PASS.
- [ ] **Step 5: Commit** — `git add frontend/src/data/georgeai_services.json tests/test_services_catalog.py && git commit -m "feat(seo): add cluster/slug/old_slugs to service catalog"`

---

### Task 2: Generator — pure structural helpers (URLs, clusters, redirects, sitemap)

**Files:**
- Modify: `frontend/src/seo/generate_service_pages.py`
- Test: `tests/test_sitemap_structure.py`

**Interfaces:**
- Consumes: the Task 1 JSON shape.
- Produces (pure functions, no HTML, no file I/O):
  - `service_url(svc: dict) -> str` → `/services/{cluster}/{slug}/`
  - `cluster_url(cluster_slug: str) -> str` → `/services/{cluster_slug}/`
  - `redirect_map(data: dict) -> dict[str, str]` → `{"/services/{old}/" : service_url(svc)}` for every `old_slug`, **skipping any whose old path equals its own cluster hub path** (`old == svc.cluster`).
  - `sitemap_entries(data, posts, extra) -> list[tuple]` → `(loc, priority[, alts])` for home, services hub, 5 cluster hubs, 16 service pages, pricing, blog hub+posts, plus `extra` (existing `/cinematic/*` from `page_urls`), with priorities per the spec table. Absolute URLs (`BASE + path`).

- [ ] **Step 1: Write the failing test** `tests/test_sitemap_structure.py`

```python
# Import helpers from the generator; load the real services.json.
def test_service_url_is_nested():        # service_url(django svc) == "/services/software-development/django-development/"
def test_cluster_url():                  # cluster_url("automation") == "/services/automation/"
def test_redirect_map_maps_legacy():     # "/services/django/" -> "/services/software-development/django-development/"
def test_redirect_map_skips_hub_collisions():  # "/services/automation/" and "/services/seo-aio-geo/" NOT in map
def test_redirect_map_no_self_targets(): # no key == its value
def test_sitemap_has_hubs_and_services():# BASE+"/services/automation/" and BASE+".../n8n-automation/" present
def test_sitemap_excludes_old_flat():    # BASE+"/services/django/" (flat) NOT present
```

- [ ] **Step 2: Run to verify it fails** — `python3 tests/test_sitemap_structure.py` → FAIL (ImportError / functions undefined).
- [ ] **Step 3: Implement the four helpers** in `generate_service_pages.py`. `redirect_map` skip rule: `if old == svc["cluster"]: continue`. Keep them pure so `main()` composes them.
- [ ] **Step 4: Run to verify it passes** → PASS.
- [ ] **Step 5: Commit** — `git commit -am "feat(seo): nested URL + cluster + redirect-map helpers"`

---

### Task 3: Generator — render nested pages, 5 cluster hubs, grouped top hub, 4-level breadcrumbs

**Files:**
- Modify: `frontend/src/seo/generate_service_pages.py`
- Test: `tests/test_sitemap_structure.py` (add render-level tests)

**Interfaces:**
- Consumes: Task 2 helpers.
- Produces:
  - `cluster_hub_body(data, cluster_slug) -> str` — cluster intro + `<ul>` of its services linking to `service_url`.
  - `cluster_hub_jsonld(data, cluster_slug, canonical) -> dict` — `CollectionPage` + `ItemList` (child services) + `BreadcrumbList` (Home › Services › Cluster).
  - Updated `service_jsonld` — `BreadcrumbList` gains the cluster level (4 items; `item` URLs absolute).
  - Updated `service_body` — breadcrumb `Services / <cluster name> / <service>`; canonical uses `service_url`.
  - Updated `hub_body`/`hub_jsonld` — top hub groups by cluster and links to `cluster_url` hubs; `ItemList` uses nested service URLs.
  - Updated `main()` — writes `site/services/<cluster>/index.html` and `site/services/<cluster>/<slug>/index.html`; sitemap from `sitemap_entries`; **no** flat `site/services/<slug>/` output.

- [ ] **Step 1: Write the failing tests** (call render fns directly — they don't need the cinematic frame):

```python
def test_service_jsonld_breadcrumb_has_four_levels():   # positions 1..4, pos 3 == cluster name
def test_service_body_links_cluster_and_canonical():    # body has cluster name in crumbs; canonical arg == service_url
def test_cluster_hub_lists_its_services():              # cluster_hub_body("crm-erp", ...) contains custom-crm + micro-erp links
def test_cluster_hub_jsonld_is_collectionpage():        # @type CollectionPage + ItemList with the cluster's services
```

- [ ] **Step 2: Run to verify they fail** → FAIL.
- [ ] **Step 3: Implement** the hub render fns + the `service_jsonld`/`service_body`/`hub_*`/`main()` edits. Reuse `page_shell`/`shell()` unchanged for the frame.
- [ ] **Step 4: Run to verify they pass** → PASS. Then regenerate locally against the built cinematic dir and spot-check one nested page + one hub render without error: `python3 frontend/src/seo/generate_service_pages.py frontend/src/data/georgeai_services.json /tmp/site_out frontend/src/blog` (expects nested dirs + 5 hub index.html + sitemap.xml). Grep `/tmp/site_out/sitemap.xml` for a nested URL and confirm no flat `/services/django/`.
- [ ] **Step 5: Commit** — `git commit -am "feat(seo): cluster hubs, nested service pages, grouped hub, 4-level breadcrumbs"`

---

### Task 4: Django — 301 redirects for legacy flat URLs

**Files:**
- Create: `backend/backend/redirects.py`
- Modify: `backend/backend/settings.py` (add `SERVICES_JSON = ROOT_DIR / "frontend" / "src" / "data" / "georgeai_services.json"`), `backend/backend/views.py:serve_frontend` (redirect check before the 404), 
- Test: `backend/backend/tests.py`

**Interfaces:**
- Consumes: Task 1 JSON (via the same `redirect_map` logic — import it from the generator, or re-implement the identical skip rule in `redirects.py`; prefer a shared pure function).
- Produces: `REDIRECTS: dict[str, str]` (module-level, built once from `settings.SERVICES_JSON`). `serve_frontend` returns `HttpResponsePermanentRedirect(REDIRECTS[p])` when the normalized request path (with trailing slash) is a key, before the file lookup / 404.

- [ ] **Step 1: Write the failing test** `backend/backend/tests.py` (Django `TestCase`, `self.client`):

```python
def test_legacy_service_url_301s_to_nested():      # GET /services/django/ -> 301, Location == /services/software-development/django-development/
def test_legacy_without_trailing_slash_301s():     # GET /services/django -> 301 to the nested URL
def test_cluster_hub_url_not_redirected():         # GET /services/automation/ -> not 301 (served/404 by catch-all, no loop)
def test_unknown_path_still_404s():                # GET /services/nope/ -> 404 (no spurious redirect)
```

- [ ] **Step 2: Run to verify it fails** — `cd backend && DATABASE_URL='sqlite://:memory:' python manage.py test backend` → FAIL.
- [ ] **Step 3: Implement** `redirects.py` (`REDIRECTS` from `settings.SERVICES_JSON` using the skip rule) + the early check in `serve_frontend` + the settings constant.
- [ ] **Step 4: Run to verify it passes** → PASS. Then run the full suite to confirm no regression: `cd backend && DATABASE_URL='sqlite://:memory:' python manage.py test` and `python3 tests/test_services_catalog.py tests/test_sitemap_structure.py` (or `pytest tests/ -q`).
- [ ] **Step 5: Commit** — `git commit -am "feat(seo): 301 redirects for legacy flat service URLs"`

---

## Self-review notes

- **Spec coverage:** taxonomy B nesting (T1–T3), rewritten slugs (T1), 5 cluster hubs (T3), sitemap regen + priorities (T2–T3), 301 redirects incl. the two hub-collision rows (T2 skip rule + T4), cinematic/towers untouched (Global Constraints). `.de`/`/fr/ro/ar`, cinematic-at-root, tower re-model = spec non-goals, no task. ✓
- **Review Focus:** all 5 items mapped to a test (self-redirect loop → T4; distinct 301 → T4; sitemap completeness/exclusion → T2; canonical+breadcrumb depth → T3; trailing slash → T4). ✓
- **Type consistency:** `service_url`/`cluster_url`/`redirect_map`/`sitemap_entries` names used identically in T2→T3→T4. ✓
- **Proportion:** plan ≈ the spec's length; code blocks are test names/assertions + signatures, no bodies. ✓
- **Open builder call (from the spec):** redirect mechanism = Django here (production serves via Django); an ops team may additionally mirror these as nginx `location` 301s at the edge — out of scope, non-blocking.
