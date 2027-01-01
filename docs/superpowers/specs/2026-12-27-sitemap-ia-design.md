# Design — Sitemap & Information Architecture (georgeai.dev)

Date: 2026-12-27
Status: **draft, awaiting approval**
Program: standardize every page → per-page content → per-page isolated RAG via n8n.
**This doc = Phase 1 only: the URL taxonomy, slugs, cluster hubs, sitemap, and 301 redirects on the crawlable SEO pages.** Scope narrowed after a builder-review check (see "Current reality" below). Owner decisions on 2026-12-27: Phase 1 = SEO/URL layer only; cinematic-at-root deferred to a separate step.

## Intent & why

Two audiences, one taxonomy:

1. **Employers (audience #1).** The live site *and this repository* are a portfolio piece — architecture must *read* as deliberate senior work. The sitemap is itself a deliverable sent to employers.
2. **Search & AI engines (SEO / AIO / GEO).** One canonical, crawlable URL per commercial topic, with descriptive intent-matching slugs, grouped into topical clusters so Google and AI answer-engines can find and cite them.

**North-star (NOT a Phase-1 precondition):** the same 5-cluster taxonomy eventually becomes the backbone of the per-page RAG and the cinematic navigation — "one tree, three jobs." Today those three layers disagree (see below); Phase 1 establishes the **target** taxonomy on the SEO layer, and later phases migrate the other two toward it.

## Current reality — three divergent groupings (the correction)

A builder-review check found the same 16 services are grouped **three different ways** in the repo today. An earlier draft of this doc wrongly claimed they were already 1:1. They are not:

| Grouping | Source | Count | Shape |
|---|---|---|---|
| **Cinematic** (live UX) | `frontend/src/tools/cinematic/gen.py` | **3 pillars** | AI Automation (`#automation`) · AI Visibility (`#visibility`) · Web Systems (`#web`), on one `/cinematic/services/` page with anchors — **no per-service pages** |
| **SEO / `cat`** (static pages) | `frontend/src/data/georgeai_services.json` | **5 categories** | the clusters this doc adopts |
| **Towers / RAG** | `backend/towers/.../import_turnuri.py` (`PAGES`) | **6 towers** | `assistants, calls, automation, software, leads, seo` — partitioned differently |

Concrete conflicts with the 5-cluster target: CRM is in tower `leads` (target: crm-erp); Micro ERP in `software` (target: crm-erp); API Integration in `automation` (target: software-development); the four AI services split across `assistants` + `calls` (target: one ai-solutions cluster).

**Consequence:** full unification needs, in later phases, a tower re-model (6→5, including re-slugging *published* `Tower.slug` values — the admin warns "don't change after publishing" — plus re-chunk/re-index the RAG and migrate `Page.path`), and a cinematic rebuild (3→5 pillars + 16 new cinematic service pages across 5 generators, ~235 KB). Pulling that into "make a sitemap" is scope-explosion and production risk — hence Phase 1 is the SEO layer only.

## Goals (Phase 1)

1. 5 topical **clusters** (hub-and-spoke) on the crawlable `/services/` tree: one hub page per cluster + nested service pages.
2. Descriptive, keyword/intent **English slugs** (+ `hreflang` for language — owner-confirmed).
3. Regenerated `sitemap.xml` — complete, prioritized, hreflang-linked — the artifact sent to employers.
4. **301 redirects** from every old flat `/services/<slug>/` URL to its new nested URL — no link or ranking loss.
5. Cluster hub pages are real crawlable content (cluster intro + child-service list + JSON-LD `CollectionPage`/`ItemList`/`BreadcrumbList`), not empty folders.

## Non-goals (Phase 1 — explicitly deferred)

- **Cinematic-at-root / dropping the `/cinematic/` prefix / root routing / SPA-export fate** — deferred to a separate step alongside the in-progress `refactor/frontend-isolation` (owner decision). `serve_frontend` and `deploy.sh`'s `apply_*` export layers are untouched here.
- **Tower re-model (6→5) + RAG re-index + `Page.path` migration** — later phase.
- **Cinematic 3→5 restructure + new cinematic service pages** — later phase.
- **Per-page body content** (Phase 2) and the **isolated per-page RAG / n8n workflow** (Phase 3, see `2026-12-26-qdrant-n8n-rag-design.md`).
- **Nested German tree on `georgeai.de`** — deferred (depends on Phase-2 German content). Phase 1 keeps `.de` as today (German landing; the generated service/hub pages are English, `inLanguage: en`, canonical on `.dev`).
- Visual/cinematic look, palette, Stripe/pricing, lead-capture.

## Anti-goals (how this fails even if it "works")

- A sitemap listing URLs that return un-rendered content to crawlers. (The generated `/services/*` pages are already crawlable HTML — keep them so; don't list the JS-only SPA export.)
- **Broken old links** — shipping new nested URLs without the 301s from the old flat slugs.
- **Over-engineering** beyond the 5 clusters, or clever slugs that hide intent — the structure must read as obviously-correct to an employer.
- Claiming an alignment that isn't real (the mistake this revision fixes). The doc now states clusters are the *target*, and URL clusters may differ from the 6 towers until a later phase.

## Constraints (hard facts the build must respect)

- **Slugs are auto-derived** from the service name today (`slugify(name)`), which is why they're weak. Controlling them needs explicit **`slug` + `cluster`** fields per service in `georgeai_services.json`; `name` stays (synced with the export per `CLAUDE.md`).
- **The generated pages already share the cinematic frame** (`generate_service_pages.py:shell()` slices header/footer from the built cinematic pages) and are crawlable — so new hub/nested pages inherit the look for free.
- **No 301s exist in `deploy/nginx.conf` today** — the entire redirect map is net-new (nginx `location`s and/or Django; builder's call).
- Work lands on `refactor/frontend-isolation` (mid-cutover `site/` → `frontend/dist/`), the intended base branch.
- `frontend/dist/` is build output (gitignored) — regenerate via `deploy.sh`, never hand-edit.

## Approaches considered

- **A — Flat, keyword-optimized slugs.** Minimal migration; no topical clustering; least legible to an employer. Rejected.
- **B — Category-clustered hub-and-spoke (CHOSEN).** 5 cluster hubs + nested service pages; the taxonomy is visible in the URL and is the migration target for towers/cinematic. Costs: 5 hub pages, nesting, a redirect map. Chosen because goal #1 is that the structure *read* as deliberate architecture.
- **C — Hybrid: flat URLs + 5 crawlable hubs + grouped sitemap.** SEO-purist, lowest migration; clustering stays "logical" not in the URL. Kept as the fallback if the nested migration proves too costly.

## The design (Approach B, Phase 1)

### 1. Canonical SEO tree (`georgeai.dev`, English, crawlable) — what Phase 1 changes

```
/services/                                   hub (links all 5 clusters)
├─ /services/software-development/           cluster hub 1   → target Tower "software"
│   ├─ python-development/
│   ├─ django-development/
│   ├─ saas-development/
│   └─ api-integration/
├─ /services/automation/                     cluster hub 2   → target Tower "automation"
│   ├─ n8n-automation/
│   ├─ lead-generation/
│   └─ email-marketing/
├─ /services/crm-erp/                        cluster hub 3   → target Tower "crm-erp" (new)
│   ├─ custom-crm/
│   └─ micro-erp/
├─ /services/seo-aio-geo/                    cluster hub 4   → target Tower "seo"
│   ├─ seo-optimization/
│   ├─ conversion-optimization/
│   └─ web-design/
└─ /services/ai-solutions/                   cluster hub 5   → target Tower "ai-solutions" (merges assistants+calls)
    ├─ ai-consulting/
    ├─ ai-chatbot/
    ├─ ai-phone-agent/
    └─ rag-development/
/pricing/        (unchanged)
/blog/ + /blog/<post>/   (unchanged)
```

**Unchanged in Phase 1** (stay as today, listed in the sitemap as-is; moved in a later phase): the site root `/` (console landing) and all `/cinematic/...` pages (home, about, work, contact, assistant, configurator, n8n, legal) in 5 languages.

**Slug rewrites (old service name → new slug):** python-development, django-development, saas-development, api-integration, n8n-automation, lead-generation, email-marketing, custom-crm, micro-erp, seo-optimization, conversion-optimization (was "Web Design Optimization"), web-design, ai-consulting, ai-chatbot, ai-phone-agent, rag-development.

### 2. Old → new redirect map (301)

| Old (flat) | New (nested) |
|---|---|
| `/services/python-programming/` | `/services/software-development/python-development/` |
| `/services/django/` | `/services/software-development/django-development/` |
| `/services/saas-projects/` | `/services/software-development/saas-development/` |
| `/services/api-integration-data-analytics/` | `/services/software-development/api-integration/` |
| `/services/automation/` | `/services/automation/n8n-automation/` |
| `/services/lead-generation/` | `/services/automation/lead-generation/` |
| `/services/email-marketing/` | `/services/automation/email-marketing/` |
| `/services/crm/` | `/services/crm-erp/custom-crm/` |
| `/services/micro-erp/` | `/services/crm-erp/micro-erp/` |
| `/services/seo-aio-geo/` | `/services/seo-aio-geo/seo-optimization/` |
| `/services/web-design-optimization/` | `/services/seo-aio-geo/conversion-optimization/` |
| `/services/web-design/` | `/services/seo-aio-geo/web-design/` |
| `/services/ai-consultant/` | `/services/ai-solutions/ai-consulting/` |
| `/services/ai-chatbot/` | `/services/ai-solutions/ai-chatbot/` |
| `/services/ai-phone-calls/` | `/services/ai-solutions/ai-phone-agent/` |
| `/services/rag/` | `/services/ai-solutions/rag-development/` |

**Two cluster-slug reuses** (`automation`, `seo-aio-geo`) collide with an old *service* slug. My call: the new cluster **hub** occupies that URL (200), the old service's inbound links land on the hub, which prominently links to the specific service — no 404, a minor signal reshuffle. The builder may instead pick distinct hub slugs for clean 301s.

### 3. Language / domain (Phase 1)

Unchanged from today: generated pages are English-canonical on `georgeai.dev`, `hreflang` en/de carried as now; `sitemap-de.xml` keeps the German landing only. The "German canonical on `georgeai.de`" topology and `/fr/ /ro/ /ar/` prefixes belong to the deferred cinematic-at-root + German-content phases.

### 4. sitemap.xml priorities

| Priority | Pages |
|---|---|
| 1.0 | Home (`/`) |
| 0.9 | Services hub, Pricing |
| 0.8 | 5 cluster hubs, Blog hub |
| 0.7 | 16 service pages, blog posts |
| as today | existing `/cinematic/*` pages (via `page_urls`) |

`changefreq`: weekly for home, monthly otherwise; hreflang alternates per entry as the generator already does.

## Later phases (roadmap — not built here, shown for the employer-facing story)

1. **Cinematic-at-root** (with `refactor/frontend-isolation`): `/` → cinematic, drop `/cinematic/` prefix, demote/retire the SPA export + its `apply_*` layers, add the prefix-removal 301s.
2. **Cinematic 3→5**: restructure pillars to the 5 clusters, add 16 cinematic service pages across the 5 generators.
3. **Tower/RAG alignment (6→5)**: remap services to the 5 clusters (proposed: merge `assistants`+`calls`→`ai-solutions`; new `crm-erp`; move API Integration→software, CRM→crm-erp, Micro ERP→crm-erp, Lead Generation→automation), re-slug towers, re-index Qdrant/RAG, migrate `Page.path`.
4. **German canonical on `georgeai.de`** + `/fr/ /ro/ /ar/`.
5. **Per-page content** (Phase 2) and **per-page isolated RAG via n8n** (Phase 3).

## What's left to the builder (Phase 1)

- Add explicit `slug` + `cluster` fields to every service in `georgeai_services.json` (keep `name` synced with the export).
- Rework `generate_service_pages.py`: nested output paths, 5 cluster-hub pages (body + JSON-LD), nested breadcrumbs, grouped hub, sitemap entries + priorities.
- Implement the 301 map (nginx and/or Django), including the two cluster-slug-reuse rows.
- Update internal links/nav in the generated pages + any JSON-LD `@id` that encodes a service URL.
- Verify with the `georgeai-seo` curl checks + crawl a sample of new URLs (expect real HTML, no `{{ }}`), and confirm old URLs 301.

## Rollout / safety

- Redirects ship *with* the new URLs, never after — no 404 window.
- `deploy.sh` layers are idempotent; apply with `--no-content`.
- Postgres/towers untouched in Phase 1, so there is no RAG/data risk; the tower alignment is a separate, later, reversible phase.
