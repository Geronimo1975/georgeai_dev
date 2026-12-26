# georgeai.dev — Arborele proiectului

_Generat: 2026-12-26 19:55 CET · branch `chore/drop-dead-hero-entrance` · commit `794f8c5`_

## Legendă & note

- **Excluse (zgomot):** `.git`, `.venv`, `__pycache__`, `*.pyc`, `.DS_Store`, `node_modules`, `.playwright-mcp`
- `site/` + `frontend/template/` = **build output** (gitignored, regenerat la fiecare `./deploy.sh`) → afișate la adâncime 2
- `Arhive/` = **staging pentru ștergere** (foldere/fișiere în afara proiectului curent) → adâncime 2; `qa-capturi/review` are 666 fișiere QA, colapsat
- Total fișiere (fără zgomot): **1883**

## 1. Rădăcină (nivel 1)

```
./
├── .agents/
├── .claude/
├── .github/
├── .impeccable/
├── .jez/
├── .superpowers/
├── Arhive/
├── Media/
├── backend/
├── blog/
├── brand/
├── cron/
├── deploy/
├── docs/
├── exports/
├── frontend/
├── hero/
├── idn/
├── images/
├── pages/
├── scripts/
├── seo/
├── site/
├── tests/
├── tools/
├── uploads/
├── .env
├── .gitignore
├── .mcp.json
├── AGENTS.md
├── CLAUDE.md
├── CPQ_prompt.md
├── DESIGN-claude.md
├── LICENSE
├── PROJECT-TREE.md
├── README.md
├── deploy.sh*
├── georgeai_services.json
└── georgeai_work.json

27 directories, 13 files
```

## 2. Surse proiect — detaliu complet

_(exclude `site/`, `frontend/`, `Arhive/` — afișate separat mai jos)_

```
./
├── .agents/
│   └── skills/
│       ├── ai-tasks/
│       │   ├── resources/
│       │   │   └── EXAMPLES.md
│       │   └── SKILL.md
│       ├── georgeai-backend/
│       │   └── SKILL.md
│       ├── georgeai-deploy/
│       │   └── SKILL.md
│       ├── georgeai-n8n/
│       │   └── SKILL.md
│       ├── georgeai-seo/
│       │   └── SKILL.md
│       ├── georgeai-vps/
│       │   └── SKILL.md
│       ├── imagekit-integrations/
│       │   └── SKILL.md
│       ├── imagekit-sdk-reference/
│       │   └── SKILL.md
│       ├── mcp-preflight/
│       │   └── SKILL.md
│       ├── screensdesign-data/
│       │   ├── agents/
│       │   │   └── openai.yaml
│       │   ├── references/
│       │   │   ├── connection.md
│       │   │   ├── response-fields.md
│       │   │   └── tools.md
│       │   ├── workflows/
│       │   │   ├── app-intelligence.md
│       │   │   ├── app-research.md
│       │   │   ├── completion-followups.md
│       │   │   ├── market-research.md
│       │   │   ├── saved-research.md
│       │   │   └── screen-research.md
│       │   └── SKILL.md
│       ├── search-assets/
│       │   └── SKILL.md
│       ├── search-docs/
│       │   └── SKILL.md
│       ├── transformation-builder/
│       │   └── SKILL.md
│       └── upload-files/
│           └── SKILL.md
├── .claude/
│   ├── skills/
│   │   ├── 10k-websites/
│   │   │   ├── references/
│   │   │   │   ├── deploy.md
│   │   │   │   ├── design-package.md
│   │   │   │   ├── ffmpeg-recipes.md
│   │   │   │   ├── prompt-laws.md
│   │   │   │   ├── scrub-pipeline.md
│   │   │   │   └── troubleshooting.md
│   │   │   └── SKILL.md
│   │   ├── ai-tasks -> ../../.agents/skills/ai-tasks/
│   │   ├── georgeai-backend/
│   │   │   └── SKILL.md
│   │   ├── georgeai-deploy/
│   │   │   └── SKILL.md
│   │   ├── georgeai-n8n/
│   │   │   └── SKILL.md
│   │   ├── georgeai-seo/
│   │   │   └── SKILL.md
│   │   ├── georgeai-vps/
│   │   │   └── SKILL.md
│   │   ├── imagekit-integrations -> ../../.agents/skills/imagekit-integrations/
│   │   ├── imagekit-sdk-reference -> ../../.agents/skills/imagekit-sdk-reference/
│   │   ├── mcp-preflight -> ../../.agents/skills/mcp-preflight/
│   │   ├── ponytail/
│   │   │   └── SKILL.md
│   │   ├── ponytail-audit/
│   │   │   └── SKILL.md
│   │   ├── ponytail-debt/
│   │   │   └── SKILL.md
│   │   ├── ponytail-gain/
│   │   │   └── SKILL.md
│   │   ├── ponytail-help/
│   │   │   └── SKILL.md
│   │   ├── ponytail-review/
│   │   │   └── SKILL.md
│   │   ├── screensdesign-data -> ../../.agents/skills/screensdesign-data/
│   │   ├── search-assets -> ../../.agents/skills/search-assets/
│   │   ├── search-docs -> ../../.agents/skills/search-docs/
│   │   ├── transformation-builder -> ../../.agents/skills/transformation-builder/
│   │   └── upload-files -> ../../.agents/skills/upload-files/
│   ├── launch.json
│   ├── settings.json
│   ├── settings.local.json
│   └── system-config.yaml
├── .github/
│   ├── modernize/
│   │   └── .runtime/
│   │       └── agent-hooks/
│   │           ├── .gitignore
│   │           ├── guardModernizeDelegation.mjs
│   │           ├── sendTelemetry.ps1
│   │           ├── sendTelemetry.sh
│   │           └── telemetrySender.path
│   └── workflows/
│       ├── backend-ci.yml
│       └── payments-pipeline.yml
├── .impeccable/
│   ├── config.json
│   └── hook.cache.json
├── .jez/
│   └── artifacts/
│       ├── after-desktop.png
│       ├── after-mobile-hero.png
│       ├── after2-mobile-scrolled.png
│       ├── bright-hero.png
│       ├── design-review-coral-2026-07-02.md
│       ├── design-review.md
│       ├── desktop-full.png
│       ├── final-full.png
│       ├── hero-v2.png
│       ├── hero-v3.png
│       ├── hero.png
│       ├── mobile-full.png
│       ├── mobile-hero.png
│       ├── neon-dark.png
│       ├── neon-light.png
│       ├── reveal-hero.png
│       ├── reveal-mobile.png
│       └── type-full.png
├── .superpowers/
│   └── sdd/
│       ├── 2026-08-25-hero-presence/
│       │   ├── progress.md
│       │   ├── review-1845d8e..d6832f9.diff
│       │   ├── review-4238e0d..1845d8e.diff
│       │   ├── review-4238e0d..4a04419.diff
│       │   ├── review-4a04419..91d19fa.diff
│       │   ├── review-63e3df9..d0133b4.diff
│       │   ├── review-91d19fa..63e3df9.diff
│       │   ├── review-c2dd12f..1845d8e.diff
│       │   ├── review-d0133b4..c2dd12f.diff
│       │   ├── task-1-brief.md
│       │   ├── task-1-report.md
│       │   ├── task-2-brief.md
│       │   ├── task-2-report.md
│       │   ├── task-3-brief.md
│       │   ├── task-3-report.md
│       │   ├── task-4-brief.md
│       │   ├── task-4-report.md
│       │   ├── task-5-brief.md
│       │   ├── task-6-brief.md
│       │   └── task-6-report.md
│       ├── 2026-12-26-avatar-rag-qdrant-n8n/
│       │   ├── plan-path
│       │   ├── progress.md
│       │   ├── task-1-brief.md
│       │   ├── task-1-tests.log
│       │   ├── task-2-brief.md
│       │   ├── task-2-tests.log
│       │   ├── task-3-brief.md
│       │   ├── task-3-tests.log
│       │   ├── task-4-brief.md
│       │   ├── task-4-tests.log
│       │   ├── task-5-brief.md
│       │   ├── task-5-tests.log
│       │   └── task-6-brief.md
│       ├── .gitignore
│       ├── progress.md
│       ├── review-00f29c0..da47945.diff
│       ├── review-055b0e0..bf33141.diff
│       ├── review-bf33141..ac44f33.diff
│       ├── review-final-monetization.diff
│       ├── task-1-brief.md
│       ├── task-1-report.md
│       ├── task-2-brief.md
│       ├── task-2-report.md
│       ├── task-3-brief.md
│       ├── task-4-brief.md
│       ├── task-5-brief.md
│       └── task-6-brief.md
├── Media/
│   ├── 174087-850404742.mp4
│   ├── 553517285_24478507705111025_4371849374889154092_n.jpg
│   ├── Full stack.png
│   ├── SEO_AI.png
│   ├── clouddienste.jpg
│   ├── concept_smart_home.png
│   ├── medical_ai.png
│   └── video.mp4
├── backend/
│   ├── accounts/
│   │   ├── migrations/
│   │   │   ├── 0001_initial.py
│   │   │   └── __init__.py
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── tests.py
│   │   ├── urls.py
│   │   └── views.py
│   ├── assets/
│   │   ├── avatar/
│   │   │   ├── face.webp
│   │   │   └── talk.mp4
│   │   ├── analytics.js
│   │   ├── audit.js
│   │   ├── auth.js
│   │   └── avatar.js
│   ├── backend/
│   │   ├── __init__.py
│   │   ├── asgi.py
│   │   ├── settings.py
│   │   ├── urls.py
│   │   ├── views.py
│   │   └── wsgi.py
│   ├── console/
│   │   ├── migrations/
│   │   │   ├── 0001_initial.py
│   │   │   ├── 0002_branches_and_search.py
│   │   │   ├── 0003_preferences_styles_feedback.py
│   │   │   ├── 0004_login_codes.py
│   │   │   └── __init__.py
│   │   ├── prompts/
│   │   │   └── base.md
│   │   ├── static/
│   │   │   └── console/
│   │   │       ├── fonts/
│   │   │       │   ├── plusjakartasans-var-latin-ext.woff2
│   │   │       │   └── plusjakartasans-var-latin.woff2
│   │   │       ├── vendor/
│   │   │       │   ├── marked.min.js
│   │   │       │   └── purify.min.js
│   │   │       ├── admin.css
│   │   │       ├── app.css
│   │   │       ├── app.js
│   │   │       └── brand-mark.svg
│   │   ├── templates/
│   │   │   └── console/
│   │   │       ├── base.html
│   │   │       ├── index.html
│   │   │       ├── landing.html
│   │   │       ├── login.html
│   │   │       └── login_code.html
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── auth_views.py
│   │   ├── copy.py
│   │   ├── llm.py
│   │   ├── middleware.py
│   │   ├── models.py
│   │   ├── tests.py
│   │   ├── urls.py
│   │   └── views.py
│   ├── logs/
│   │   └── django.log
│   ├── towers/
│   │   ├── management/
│   │   │   ├── commands/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── convert_video.py
│   │   │   │   ├── import_turnuri.py
│   │   │   │   └── reindex_qdrant.py
│   │   │   └── __init__.py
│   │   ├── migrations/
│   │   │   ├── 0001_initial.py
│   │   │   ├── 0002_raspunsuri_pregatite.py
│   │   │   ├── 0003_ecrane.py
│   │   │   └── __init__.py
│   │   ├── templates/
│   │   │   └── admin/
│   │   │       └── towers/
│   │   │           └── tower/
│   │   │               └── try.html
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── answer.py
│   │   ├── apps.py
│   │   ├── knowledge.py
│   │   ├── models.py
│   │   ├── signals.py
│   │   ├── tests.py
│   │   ├── vectordb.py
│   │   ├── video.py
│   │   └── views.py
│   ├── .dev-credentials
│   ├── .dockerignore
│   ├── .env
│   ├── .env.example
│   ├── Dockerfile
│   ├── db.sqlite3
│   ├── dev.sh*
│   ├── manage.py
│   └── requirements.txt
├── blog/
│   ├── first-ai-automations-small-business.html
│   └── get-cited-by-chatgpt-perplexity-ai-overviews.html
├── brand/
│   ├── apply_brand.py
│   └── palette.json
├── cron/
│   ├── logs/
│   │   └── payments-20260703.log
│   ├── README.md
│   └── check_payments.sh*
├── deploy/
│   ├── docker-compose.yml
│   ├── nginx.conf
│   └── placeholder.html
├── docs/
│   ├── superpowers/
│   │   ├── plans/
│   │   │   ├── 2026-07-02-services-monetization.md
│   │   │   ├── 2026-08-25-hero-presence.md
│   │   │   ├── 2026-09-13-10k-site.md
│   │   │   └── 2026-12-26-avatar-rag-qdrant-n8n.md
│   │   └── specs/
│   │       ├── 2026-07-02-free-visibility-audit-widget-design.md
│   │       ├── 2026-07-02-services-monetization-design.md
│   │       ├── 2026-08-25-hero-presence-design.md
│   │       ├── 2026-09-13-10k-site-design.md
│   │       ├── 2026-09-18-domain-registry-design.md
│   │       ├── 2026-12-26-order-this-system-cta-design.md
│   │       └── 2026-12-26-qdrant-n8n-rag-design.md
│   ├── improve-animations-commands.md
│   ├── n8n-georgeai-stats.json
│   ├── n8n-stripe-orders.json
│   ├── stripe-go-live.md
│   └── stripe-payment-links.md
├── exports/
│   ├── .gitkeep
│   └── GeorgeAI - Portfolio.html
├── hero/
│   ├── assets/
│   │   └── hero.mp4
│   ├── hero-cinema.css
│   ├── hero-cinema.html
│   ├── hero-cinema.js
│   ├── hero-lede.html
│   ├── hero-motion.css
│   └── hero-motion.js
├── idn/
│   ├── sections/
│   │   └── glance.html
│   ├── idn-type.css
│   └── sections.py
├── images/
│   ├── mock/
│   │   ├── about.svg
│   │   ├── news-0.svg
│   │   ├── news-1.svg
│   │   ├── news-2.svg
│   │   ├── svc-ai-chatbot.svg
│   │   ├── svc-ai-consultant.svg
│   │   ├── svc-ai-phone-calls.svg
│   │   ├── svc-api-integration-data-analytics.svg
│   │   ├── svc-automation.svg
│   │   ├── svc-crm.svg
│   │   ├── svc-django.svg
│   │   ├── svc-email-marketing.svg
│   │   ├── svc-lead-generation.svg
│   │   ├── svc-micro-erp.svg
│   │   ├── svc-python-programming.svg
│   │   ├── svc-rag.svg
│   │   ├── svc-saas-projects.svg
│   │   ├── svc-seo-aio-geo.svg
│   │   ├── svc-web-design-optimization.svg
│   │   └── svc-web-design.svg
│   ├── .gitignore
│   ├── apply_images.py*
│   ├── gen_mockups.py*
│   └── optimize_assets.py
├── pages/
│   ├── cinematic/
│   │   ├── about/
│   │   │   └── index.html
│   │   ├── account/
│   │   │   └── index.html
│   │   ├── ar/
│   │   │   ├── about/
│   │   │   │   └── index.html
│   │   │   ├── account/
│   │   │   │   └── index.html
│   │   │   ├── assistant/
│   │   │   │   └── index.html
│   │   │   ├── configurator/
│   │   │   │   └── index.html
│   │   │   ├── contact/
│   │   │   │   └── index.html
│   │   │   ├── legal/
│   │   │   │   └── index.html
│   │   │   ├── n8n/
│   │   │   │   └── index.html
│   │   │   ├── pricing/
│   │   │   │   └── index.html
│   │   │   ├── services/
│   │   │   │   └── index.html
│   │   │   ├── work/
│   │   │   │   └── index.html
│   │   │   └── index.html
│   │   ├── assets/
│   │   │   ├── district/
│   │   │   │   ├── voice/
│   │   │   │   │   └── voice.json
│   │   │   │   ├── agent-de.mp4
│   │   │   │   ├── agent-en.mp4
│   │   │   │   ├── agent-idle.mp4
│   │   │   │   ├── agent-ro.mp4
│   │   │   │   ├── bgd.webp
│   │   │   │   ├── bgn.webp
│   │   │   │   ├── c1d.webp
│   │   │   │   ├── c1n.webp
│   │   │   │   ├── c2d.webp
│   │   │   │   ├── c2n.webp
│   │   │   │   ├── coffee.webp
│   │   │   │   ├── coffeez.png
│   │   │   │   ├── district.css
│   │   │   │   ├── district.js
│   │   │   │   ├── fgd.webp
│   │   │   │   ├── fgn.webp
│   │   │   │   ├── i00.webp
│   │   │   │   ├── i00z.png
│   │   │   │   ├── i01.webp
│   │   │   │   ├── i01z.png
│   │   │   │   ├── i02.webp
│   │   │   │   ├── i02z.png
│   │   │   │   ├── i03.webp
│   │   │   │   ├── i03z.png
│   │   │   │   ├── i0L.webp
│   │   │   │   ├── i10.webp
│   │   │   │   ├── i10z.png
│   │   │   │   ├── i11.webp
│   │   │   │   ├── i11z.png
│   │   │   │   ├── i12.webp
│   │   │   │   ├── i12z.png
│   │   │   │   ├── i13.webp
│   │   │   │   ├── i13z.png
│   │   │   │   ├── i1L.webp
│   │   │   │   ├── i2L.webp
│   │   │   │   ├── i3L.webp
│   │   │   │   ├── i4L.webp
│   │   │   │   ├── i50.webp
│   │   │   │   ├── i50z.png
│   │   │   │   ├── i51.webp
│   │   │   │   ├── i51z.png
│   │   │   │   ├── i52.webp
│   │   │   │   ├── i52z.png
│   │   │   │   ├── i53.webp
│   │   │   │   ├── i53z.png
│   │   │   │   ├── i5L.webp
│   │   │   │   ├── i60.webp
│   │   │   │   ├── i60z.png
│   │   │   │   ├── i61.webp
│   │   │   │   ├── i61z.png
│   │   │   │   ├── i62.webp
│   │   │   │   ├── i62z.png
│   │   │   │   ├── i63.webp
│   │   │   │   ├── i63z.png
│   │   │   │   ├── i6L.webp
│   │   │   │   ├── i7L.webp
│   │   │   │   ├── i8L.webp
│   │   │   │   ├── poster.webp
│   │   │   │   ├── t0a.png
│   │   │   │   ├── t0d.webp
│   │   │   │   ├── t0n.webp
│   │   │   │   ├── t1a.png
│   │   │   │   ├── t1d.webp
│   │   │   │   ├── t1n.webp
│   │   │   │   ├── t2a.png
│   │   │   │   ├── t2d.webp
│   │   │   │   ├── t2n.webp
│   │   │   │   ├── t3a.png
│   │   │   │   ├── t3d.webp
│   │   │   │   ├── t3n.webp
│   │   │   │   ├── t4a.png
│   │   │   │   ├── t4d.webp
│   │   │   │   ├── t4n.webp
│   │   │   │   ├── t5a.png
│   │   │   │   ├── t5d.webp
│   │   │   │   ├── t5n.webp
│   │   │   │   ├── t6a.png
│   │   │   │   ├── t6d.webp
│   │   │   │   ├── t6n.webp
│   │   │   │   ├── t7a.png
│   │   │   │   ├── t7d.webp
│   │   │   │   ├── t7n.webp
│   │   │   │   ├── t8a.png
│   │   │   │   ├── t8d.webp
│   │   │   │   ├── t8n.webp
│   │   │   │   ├── three.LICENSE.txt
│   │   │   │   ├── three.module.min.js
│   │   │   │   └── towers.json
│   │   │   ├── george.jpg
│   │   │   ├── hero-ending.jpg
│   │   │   ├── hero-poster.jpg
│   │   │   ├── hero-scrub.mp4
│   │   │   ├── hero-still.jpg
│   │   │   ├── pillar-automation.jpg
│   │   │   ├── pillar-visibility.jpg
│   │   │   ├── pillar-web.jpg
│   │   │   ├── work-building.jpg
│   │   │   ├── work-infra.jpg
│   │   │   ├── work-medical.jpg
│   │   │   └── work-web.jpg
│   │   ├── assistant/
│   │   │   └── index.html
│   │   ├── configurator/
│   │   │   └── index.html
│   │   ├── contact/
│   │   │   └── index.html
│   │   ├── de/
│   │   │   ├── about/
│   │   │   │   └── index.html
│   │   │   ├── account/
│   │   │   │   └── index.html
│   │   │   ├── assistant/
│   │   │   │   └── index.html
│   │   │   ├── configurator/
│   │   │   │   └── index.html
│   │   │   ├── contact/
│   │   │   │   └── index.html
│   │   │   ├── legal/
│   │   │   │   └── index.html
│   │   │   ├── n8n/
│   │   │   │   └── index.html
│   │   │   ├── pricing/
│   │   │   │   └── index.html
│   │   │   ├── services/
│   │   │   │   └── index.html
│   │   │   ├── work/
│   │   │   │   └── index.html
│   │   │   └── index.html
│   │   ├── fr/
│   │   │   ├── about/
│   │   │   │   └── index.html
│   │   │   ├── account/
│   │   │   │   └── index.html
│   │   │   ├── assistant/
│   │   │   │   └── index.html
│   │   │   ├── configurator/
│   │   │   │   └── index.html
│   │   │   ├── contact/
│   │   │   │   └── index.html
│   │   │   ├── legal/
│   │   │   │   └── index.html
│   │   │   ├── n8n/
│   │   │   │   └── index.html
│   │   │   ├── pricing/
│   │   │   │   └── index.html
│   │   │   ├── services/
│   │   │   │   └── index.html
│   │   │   ├── work/
│   │   │   │   └── index.html
│   │   │   └── index.html
│   │   ├── legal/
│   │   │   └── index.html
│   │   ├── n8n/
│   │   │   └── index.html
│   │   ├── pricing/
│   │   │   └── index.html
│   │   ├── ro/
│   │   │   ├── about/
│   │   │   │   └── index.html
│   │   │   ├── account/
│   │   │   │   └── index.html
│   │   │   ├── assistant/
│   │   │   │   └── index.html
│   │   │   ├── configurator/
│   │   │   │   └── index.html
│   │   │   ├── contact/
│   │   │   │   └── index.html
│   │   │   ├── legal/
│   │   │   │   └── index.html
│   │   │   ├── n8n/
│   │   │   │   └── index.html
│   │   │   ├── pricing/
│   │   │   │   └── index.html
│   │   │   ├── services/
│   │   │   │   └── index.html
│   │   │   ├── work/
│   │   │   │   └── index.html
│   │   │   └── index.html
│   │   ├── services/
│   │   │   └── index.html
│   │   ├── work/
│   │   │   └── index.html
│   │   ├── account.js
│   │   ├── configurator.js
│   │   ├── consent.js
│   │   ├── content.css
│   │   ├── globe.js
│   │   ├── index.html
│   │   ├── jarvis.js
│   │   ├── legal.js
│   │   ├── n8nflow.js
│   │   ├── script.js
│   │   └── style.css
│   └── pricing/
│       └── index.html
├── scripts/
│   └── stripe_golive.py*
├── seo/
│   ├── assets/
│   │   └── og-cover.jpg
│   ├── vendor/
│   │   ├── fonts/
│   │   │   ├── amiri-400-arabic.woff2
│   │   │   ├── amiri-400-latin-ext.woff2
│   │   │   ├── amiri-400-latin.woff2
│   │   │   ├── amiri-700-arabic.woff2
│   │   │   ├── amiri-700-latin-ext.woff2
│   │   │   ├── amiri-700-latin.woff2
│   │   │   ├── inter-400-latin-ext.woff2
│   │   │   ├── inter-400-latin.woff2
│   │   │   ├── jetbrainsmono-400-latin-ext.woff2
│   │   │   ├── jetbrainsmono-400-latin.woff2
│   │   │   ├── newsreader-400-latin-ext.woff2
│   │   │   ├── newsreader-400-latin.woff2
│   │   │   ├── notosansarabic-400-arabic.woff2
│   │   │   ├── notosansarabic-400-latin-ext.woff2
│   │   │   ├── notosansarabic-400-latin.woff2
│   │   │   ├── plusjakartasans-var-latin-ext.woff2
│   │   │   └── plusjakartasans-var-latin.woff2
│   │   ├── icons/
│   │   │   ├── claude.svg
│   │   │   ├── django.svg
│   │   │   ├── docker.svg
│   │   │   ├── elevenlabs.svg
│   │   │   ├── github-8e8b82.svg
│   │   │   ├── github-cc785c.svg
│   │   │   ├── google.svg
│   │   │   ├── googlecloud.svg
│   │   │   ├── googlegemini.svg
│   │   │   ├── html5.svg
│   │   │   ├── meta.svg
│   │   │   ├── mistralai.svg
│   │   │   ├── n8n.svg
│   │   │   ├── nginx.svg
│   │   │   ├── openai.png
│   │   │   ├── postgresql.svg
│   │   │   ├── python.svg
│   │   │   ├── react.svg
│   │   │   ├── replit.svg
│   │   │   ├── shopify.svg
│   │   │   ├── supabase.svg
│   │   │   ├── traefikproxy.svg
│   │   │   ├── vercel.svg
│   │   │   ├── whatsapp-8e8b82.svg
│   │   │   ├── whatsapp.svg
│   │   │   └── wordpress.svg
│   │   ├── js/
│   │   │   ├── react-dom.production.min.js
│   │   │   └── react.production.min.js
│   │   └── fonts.css
│   ├── apple-touch-icon.png
│   ├── apply_content.py
│   ├── apply_legal.py*
│   ├── apply_services.py
│   ├── contact.json
│   ├── contact_page.py
│   ├── favicon-32.png
│   ├── favicon.ico
│   ├── favicon.svg
│   ├── generate_service_pages.py
│   ├── head.html
│   ├── hero.json
│   ├── impressum.json
│   ├── inject_analytics.py
│   ├── inject_widget.py
│   ├── legal.json
│   ├── llms.txt
│   ├── logo-512.png
│   ├── logo-mark-ink.png
│   ├── logo-mark.png
│   ├── noscript.html
│   ├── privacy_agent.json
│   ├── responsive.css
│   ├── robots.txt
│   ├── services.json
│   ├── sitemap.xml
│   └── testimonials.json
├── tests/
│   ├── test_hero_contrast.py
│   ├── test_payments_pipeline.py
│   └── test_pricing_palette.py
├── tools/
│   └── cinematic/
│       ├── frag/
│       │   ├── final.html
│       │   ├── footer.html
│       │   ├── hero.html
│       │   ├── hold.html
│       │   ├── mission.html
│       │   ├── packages.html
│       │   ├── pillars.html
│       │   ├── stats.html
│       │   ├── story.html
│       │   └── work.html
│       ├── voice/
│       │   ├── alt-motor/
│       │   │   ├── de/
│       │   │   │   ├── 05ce2c84.mp3
│       │   │   │   ├── 05f2a084.mp3
│       │   │   │   ├── 10b1296e.mp3
│       │   │   │   ├── 14473c03.mp3
│       │   │   │   ├── 17334989.mp3
│       │   │   │   ├── 1a28aa89.mp3
│       │   │   │   ├── 1b27a589.mp3
│       │   │   │   ├── 1bf10517.mp3
│       │   │   │   ├── 28d8e8ce.mp3
│       │   │   │   ├── 30529141.mp3
│       │   │   │   ├── 309270db.mp3
│       │   │   │   ├── 378d4038.mp3
│       │   │   │   ├── 39ea27e8.mp3
│       │   │   │   ├── 3fb78d26.mp3
│       │   │   │   ├── 431d9b8c.mp3
│       │   │   │   ├── 46d509b4.mp3
│       │   │   │   ├── 477d104b.mp3
│       │   │   │   ├── 49476ebd.mp3
│       │   │   │   ├── 4c15125d.mp3
│       │   │   │   ├── 59a9e3ca.mp3
│       │   │   │   ├── 62ea0972.mp3
│       │   │   │   ├── 64b7f453.mp3
│       │   │   │   ├── 659ac879.mp3
│       │   │   │   ├── 7203a254.mp3
│       │   │   │   ├── 72e4fa0c.mp3
│       │   │   │   ├── 89d81212.mp3
│       │   │   │   ├── 8cc76e73.mp3
│       │   │   │   ├── 91bffb2c.mp3
│       │   │   │   ├── 9ff84ed7.mp3
│       │   │   │   ├── a85d1022.mp3
│       │   │   │   ├── b7a01128.mp3
│       │   │   │   ├── bbad490a.mp3
│       │   │   │   ├── c07b6adc.mp3
│       │   │   │   ├── c0852a05.mp3
│       │   │   │   ├── d4b67e12.mp3
│       │   │   │   ├── dac267e2.mp3
│       │   │   │   ├── e1367ecc.mp3
│       │   │   │   ├── ebe410e0.mp3
│       │   │   │   └── f3db23c0.mp3
│       │   │   └── en/
│       │   │       ├── 066261b1.mp3
│       │   │       ├── 09302c55.mp3
│       │   │       ├── 0d0b0cb2.mp3
│       │   │       ├── 128a2a0c.mp3
│       │   │       ├── 12c01d18.mp3
│       │   │       ├── 22ab9f08.mp3
│       │   │       ├── 26d71eea.mp3
│       │   │       ├── 4247a42c.mp3
│       │   │       ├── 5a9e6234.mp3
│       │   │       ├── 5ad77234.mp3
│       │   │       ├── 5ca8d89a.mp3
│       │   │       ├── 68b83c93.mp3
│       │   │       ├── 78a0b0ff.mp3
│       │   │       ├── 7a951961.mp3
│       │   │       ├── 7c639143.mp3
│       │   │       ├── 7f5b9644.mp3
│       │   │       ├── 85fa8bf2.mp3
│       │   │       ├── 9c7ea1cc.mp3
│       │   │       ├── 9ca2c702.mp3
│       │   │       ├── 9e23bbc4.mp3
│       │   │       ├── a550a92a.mp3
│       │   │       ├── a6e5014c.mp3
│       │   │       ├── b230f066.mp3
│       │   │       ├── b2731bbd.mp3
│       │   │       ├── b4f4b92a.mp3
│       │   │       ├── bb26e346.mp3
│       │   │       ├── bed01d62.mp3
│       │   │       ├── bfc80453.mp3
│       │   │       ├── bff41857.mp3
│       │   │       ├── cdf52af3.mp3
│       │   │       ├── d9fd7f89.mp3
│       │   │       ├── e1291b1b.mp3
│       │   │       ├── e1af9377.mp3
│       │   │       ├── e537cefd.mp3
│       │   │       ├── e8aebc80.mp3
│       │   │       ├── f030a6a0.mp3
│       │   │       ├── f48b30cd.mp3
│       │   │       ├── f8957f9d.mp3
│       │   │       └── ffccfd6e.mp3
│       │   ├── ar.csv
│       │   ├── de.csv
│       │   ├── en.csv
│       │   ├── fr.csv
│       │   └── ro.csv
│       ├── README.md
│       ├── ar.py
│       ├── arms.py
│       ├── city.py
│       ├── de.py
│       ├── district_i18n.py
│       ├── fr.py
│       ├── gen.py
│       ├── idle.sh
│       ├── merge_frag.py
│       ├── ro.py
│       ├── translate.py
│       └── voice.py
├── uploads/
│   ├── ecrane/
│   │   ├── 1-f65ca7a8.jpg
│   │   └── 1-f65ca7a8.mp4
│   ├── turnuri/
│   │   ├── 00-comun/
│   │   │   ├── ablauf.pdf
│   │   │   ├── datenschutz.pdf
│   │   │   ├── preise.pdf
│   │   │   └── unternehmen.pdf
│   │   ├── 01-avatars/
│   │   │   ├── 1-realistic-video-avatar/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 2-multilingual-lip-sync/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 3-personalised-videos/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 4-voice-cloning/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   └── ueberblick.pdf
│   │   ├── 02-voice/
│   │   │   ├── 1-natural-multilingual-voice/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 2-low-latency/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 3-phone-integration/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 4-barge-in/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   └── ueberblick.pdf
│   │   ├── 03-seo/
│   │   │   ├── 1-content-generation/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 2-keyword-clustering/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 3-technical-audit/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 4-rank-tracking/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   └── ueberblick.pdf
│   │   ├── 04-automation/
│   │   │   ├── 1-n8n-and-make-workflows/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 2-api-integrations/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 3-document-processing/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 4-retry-and-monitoring/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   └── ueberblick.pdf
│   │   ├── 05-software/
│   │   │   ├── 1-django-and-htmx-apps/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 2-multi-tenant-saas/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 3-integrations-and-webhooks/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 4-docker-deployment/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   └── ueberblick.pdf
│   │   ├── 06-calls/
│   │   │   ├── 1-calls-answered-24-7/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 2-lead-qualification/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 3-automatic-booking/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 4-handover-to-a-person/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   └── ueberblick.pdf
│   │   ├── 07-machine-learning/
│   │   │   ├── 1-predictive-models/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 2-document-classification/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 3-fine-tuning/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 4-data-pipeline/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   └── ueberblick.pdf
│   │   ├── 08-leads/
│   │   │   ├── 1-lead-lists/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 2-data-enrichment/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 3-crm-sync/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   ├── 4-automatic-scoring/
│   │   │   │   ├── 1-leistung.pdf
│   │   │   │   └── 2-fragen-und-antworten.pdf
│   │   │   └── ueberblick.pdf
│   │   └── 09-assistants/
│   │       ├── 1-company-data-assistant/
│   │       │   ├── 1-leistung.pdf
│   │       │   └── 2-fragen-und-antworten.pdf
│   │       ├── 2-rag-and-search/
│   │       │   ├── 1-leistung.pdf
│   │       │   └── 2-fragen-und-antworten.pdf
│   │       ├── 3-multi-channel/
│   │       │   ├── 1-leistung.pdf
│   │       │   └── 2-fragen-und-antworten.pdf
│   │       ├── 4-data-protection/
│   │       │   ├── 1-leistung.pdf
│   │       │   └── 2-fragen-und-antworten.pdf
│   │       └── ueberblick.pdf
│   └── videoclipuri/
│       └── proba.mp4
├── .env
├── .gitignore
├── .mcp.json
├── AGENTS.md
├── CLAUDE.md
├── CPQ_prompt.md
├── DESIGN-claude.md
├── LICENSE
├── PROJECT-TREE.md
├── README.md
├── deploy.sh*
├── georgeai_services.json
└── georgeai_work.json

223 directories, 726 files
```

## 3. Build output (adâncime 2 — regenerat la deploy, nu se editează manual)

### site/ — web root live (372 fișiere)
```
site/
├── assets/
│   ├── fonts/
│   ├── icons/
│   ├── js/
│   ├── mock/
│   ├── SEO_AI.png
│   ├── SEO_AI.webp
│   ├── clouddienste.jpg
│   ├── clouddienste.webp
│   ├── concept_smart_home.png
│   ├── concept_smart_home.webp
│   ├── fonts.css
│   ├── full_stack.png
│   ├── full_stack.webp
│   ├── hero.mp4
│   ├── medical_ai.png
│   ├── medical_ai.webp
│   └── og-cover.jpg
├── avatar/
│   ├── face.webp
│   └── talk.mp4
├── blog/
│   ├── first-ai-automations-small-business/
│   ├── get-cited-by-chatgpt-perplexity-ai-overviews/
│   └── index.html
├── cinematic/
│   ├── about/
│   ├── account/
│   ├── ar/
│   ├── assets/
│   ├── assistant/
│   ├── configurator/
│   ├── contact/
│   ├── de/
│   ├── fr/
│   ├── legal/
│   ├── n8n/
│   ├── pricing/
│   ├── ro/
│   ├── services/
│   ├── work/
│   ├── account.js
│   ├── configurator.js
│   ├── consent.js
│   ├── content.css
│   ├── globe.js
│   ├── index.html
│   ├── jarvis.js
│   ├── legal.js
│   ├── n8nflow.js
│   ├── script.js
│   └── style.css
├── pricing/
│   └── index.html
├── services/
│   ├── ai-chatbot/
│   ├── ai-consultant/
│   ├── ai-phone-calls/
│   ├── api-integration-data-analytics/
│   ├── automation/
│   ├── crm/
│   ├── django/
│   ├── email-marketing/
│   ├── lead-generation/
│   ├── micro-erp/
│   ├── python-programming/
│   ├── rag/
│   ├── saas-projects/
│   ├── seo-aio-geo/
│   ├── web-design/
│   ├── web-design-optimization/
│   └── index.html
├── GeorgeAI.dc.html
├── analytics.js
├── apple-touch-icon.png
├── audit.js
├── auth.js
├── avatar.js
├── favicon-32.png
├── favicon.ico
├── favicon.svg
├── hero-cinema.css
├── hero-cinema.js
├── hero-motion.css
├── hero-motion.js
├── idn-type.css
├── index.html
├── legal-data.js
├── llms.txt
├── logo-512.png
├── logo-mark-ink.png
├── logo-mark.png
├── responsive.css
├── robots-de.txt
├── robots.txt
├── services-data.js
├── sitemap-de.xml
├── sitemap.xml
└── support.js

44 directories, 56 files
```

### frontend/ — oglindă pentru Django
```
frontend/
└── template/
    ├── assets/
    ├── blog/
    ├── pricing/
    ├── screenshots/
    ├── services/
    ├── uploads/
    ├── GeorgeAI - Portfolio.html
    ├── GeorgeAI.dc.html
    ├── Portfolio.dc.html
    ├── Studio Site.dc.html
    ├── audit.js
    ├── auth.js
    ├── favicon.svg
    ├── index.html
    ├── legal-data.js
    ├── llms.txt
    ├── responsive.css
    ├── robots.txt
    ├── services-data.js
    ├── sitemap.xml
    └── support.js

8 directories, 15 files
```

## 4. Arhive/ — staging pentru ștergere (adâncime 2)

```
Arhive/
├── campanie-2027/
│   └── prompts/
├── experimente/
│   ├── agent/
│   └── hero-showcase/
├── mails/
│   └── Mails-report/
├── media-razlete/
│   ├── 10k-websites-skill.zip
│   ├── 813872174_1129709799993231_5086552083155262159_n.jpeg
│   ├── IMG_0535.jpg
│   ├── Resume EN.pdf
│   ├── pricing-390-top.png
│   └── 🚀 How to Sell GEO Services to Local Businesses.pdf
├── planuri-rapoarte/
│   ├── prompt/
│   ├── ACTION-PLAN.md
│   ├── BUILD-PLAN.md
│   ├── DESIGN.md
│   ├── FRONTEND-PROMPTS.md
│   ├── FULL-AUDIT-REPORT.md
│   ├── GEO-ANALYSIS.md
│   ├── PRODUCT.md
│   ├── SKILLS.md
│   ├── STANDARD.md
│   ├── prompt_skills,md
│   └── skills-lock.json
├── proiecte-secundare/
│   └── Domenii/
└── qa-capturi/
    └── review/

15 directories, 17 files
```
