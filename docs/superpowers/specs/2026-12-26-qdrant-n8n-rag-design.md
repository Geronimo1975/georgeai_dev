# Design — Avatar RAG on Qdrant + n8n (georgeai.dev)

Date: 2026-12-26
Status: **draft, awaiting approval**
Approach chosen by the owner: **A** (Django feeds Qdrant; n8n owns the live workflow)

## Intent & why

George manages a knowledge base (service descriptions, Q&A, company/pricing/legal
notes) and wants the site avatar to answer any customer question from it. Today that
already works end-to-end in Django (`towers` app: folders → `import_turnuri` → Postgres
`Chunk` vectors → local fastembed + NumPy search → `answer.py` → Claude). The owner
wants to re-platform the knowledge onto **Qdrant** (a dedicated vector DB) and run the
live answering **as an n8n workflow**, while continuing to upload/manage the knowledge
from a **Django dashboard**.

The driver is not a scaling problem (the corpus is a few thousand passages; local search
answers in milliseconds). It is stack preference: Qdrant + n8n is George's house pattern
for RAG and the thing he can see/edit visually and connect to other automations (lead
capture, email). This design therefore optimizes for *reusing what already works* while
moving the knowledge store to Qdrant and the generation workflow to n8n.

## Goals

1. Documents uploaded in the Django dashboard are parsed, chunked, embedded, and
   **written to Qdrant**, so Qdrant is the vector store the live agent reads from.
2. The live answer path runs through an **n8n workflow** (`georgeai-agent`) — at minimum
   the model call + automation hooks; see the retrieval-location decision below.
3. The avatar on every site page keeps answering across all topics, in the visitor's
   language, with today's behavior preserved: per-page routing, prepared answers,
   off-topic deflection (built 2026-12-26 via TDD), rate limits, usage logging (no
   question text stored).
4. Re-indexable: Qdrant can be rebuilt from Django at any time; no data lives *only* in
   Qdrant.

## Non-goals

- Not replacing the design-tool content pipeline. Page *content* (visible HTML) stays in
  the design-tool export; this project is only about the **agent's knowledge + answering**.
- Not building a client-sellable, fully n8n-native RAG template (that was approach B,
  not chosen). If that becomes the goal, revisit the retrieval-location decision.
- Not changing the knowledge *source of truth* layout (`agent/module/<tower>/<floor>/`
  folders + `import_turnuri`).

## Anti-goals (how this fails even if it "works")

- The old n8n agent (`agent/_n8n-vechi/`) shipped but was **switched off because the
  Anthropic account in n8n had no credit**. Re-creating that dead-on-arrival state —
  wiring everything but having no funded model behind n8n — is failure. Funded model
  access in n8n is a launch precondition, not an afterthought.
- Answer latency ballooning from cross-VPS round-trips (Django ↔ n8n ↔ Qdrant on two
  machines). A design that chats across the internet 3–4 times per answer is a failure
  even if correct.
- Embedding drift: the query embedded with a different model than the chunks → silent
  garbage retrieval. Must be impossible by construction.

## Constraints (hard facts the build must respect)

- **Two VPSs.** Django/site on `85.215.69.83` (behind shared `gethub-traefik`, Postgres
  in shared `gethub-postgres`). n8n on `app.n8n-studio.com` (George's own VPS). Qdrant
  must be reachable for **writes from the Django VPS** and **reads from the n8n VPS**.
- **Embedding model** today is `fastembed` `paraphrase-multilingual-MiniLM-L12-v2`,
  **384-dim, L2-normalized**, runs locally in Django, no external service. It is
  multilingual (DE/EN/FR/RO/AR cross-lingual) — a property the current UX depends on.
- **The `/api/agent` contract already exists** and is what `avatar.js` calls. The old
  n8n agent also sat behind `/api/agent`. This seam is stable and should be preserved.
- Today's `answer.py` logic (added via TDD 2026-12-26): off-topic (`best_score < KNOWN`,
  KNOWN=.35) → no model call → prepared answer if one fits else a per-language deflection;
  `Usage` row per answered question with `known`/`ok`/tokens, never the text.
- Knowledge is public marketing content → **low privacy stakes** (Qdrant Cloud is
  acceptable from a data-sensitivity standpoint; the constraint is operational, not legal).

## Approaches considered

- **A — Django feeds Qdrant; n8n runs the live workflow (CHOSEN).** Reuses the dashboard,
  the tested PDF/docx/txt parsing + chunking (`knowledge.py`), and local embeddings.
  Changes the *storage target* to Qdrant and moves generation (and optionally retrieval)
  into n8n. Least rebuilt; preserves today's guardrails.
- **B — n8n owns everything (ingestion + answering); Django is a thin uploader.** Whole
  RAG becomes a portable n8n template. Rejected for now: throws away the tested document
  parsing/chunking and the guardrail logic, makes Django a dumb file store, more moving
  parts. Right only if the primary goal is a client-sellable template.
- **C — Qdrant as a drop-in vector store, keep Django answering, no n8n.** Rejected: the
  owner explicitly wants the workflow in n8n.

## The design (Approach A)

### Component split

- **Django (site VPS) owns:**
  - The management dashboard (`towers` admin) — unchanged.
  - Document parsing/chunking (`knowledge.py`) and embedding (fastembed) — unchanged.
  - **Ingestion to Qdrant:** `knowledge.index(doc)` additionally upserts the doc's chunks
    into Qdrant (and deletes the doc's old points first). Postgres `Chunk` **stays** as
    source of truth (keeps the admin "Întreabă avatarul" tool working offline and lets us
    rebuild Qdrant).
  - A `reindex_qdrant` management command: wipe + repopulate the collection from Postgres.
  - **Embedding stays in-process** (fastembed) for *both* ingest and query, because under
    D2-chosen Django issues the Qdrant query itself. One model, one process → embedding
    drift is impossible by construction, and no `/api/embed` HTTP endpoint is needed.
    (An `/api/embed` endpoint becomes necessary only if D2-alt is later chosen, i.e. n8n
    embeds queries.)
  - `/api/agent` stays the throttled front door (DRF `AnonRateThrottle`, page→tower/
    floor/avatar resolution, `Usage` logging) and calls the n8n workflow for generation.

- **Qdrant** (location: see decision D1): one collection `georgeai_knowledge`,
  vectors 384-dim cosine, **payload** mirroring the current SQL filters:
  `{doc_id, doc_active, tower_slug, tower_active, floor_id, floor_active, page, title, text}`.
  Point id = chunk id (stable; enables per-doc delete + idempotent upsert).

- **n8n (`app.n8n-studio.com`) owns** the `georgeai-agent` workflow: the live
  generation + automation. See the retrieval-location decision for exactly where the
  Qdrant query runs.

### Retrieval-location decision (D2) — **my call, flagged for veto**

Retrieval and the off-topic/prepared guardrails are entangled (the guardrail needs the
top score). Two ways to split:

- **D2-chosen — retrieval in Django, generation in n8n.** Django issues the Qdrant query
  (reusing `knowledge.search`'s filters + the own-tower/floor `+.06` boost + "own floor's
  3 best"), applies today's off-topic/known/prepared logic **unchanged**, assembles the
  system prompt + passages, and sends that to the n8n `georgeai-agent` webhook, which
  owns the model call, per-module model choice, automations, and returns the text. Qdrant
  holds the knowledge (requirement met); n8n holds the workflow (requirement met);
  today's TDD logic is reused verbatim; one cross-VPS hop per answer.
- **D2-alt — retrieval in n8n.** Django sends only the query embedding; n8n queries
  Qdrant and does generation. The guardrail (known/off-topic/prepared) logic then also
  moves into n8n. Choose this only if the n8n workflow must be a self-contained,
  client-reusable RAG template (approach-B-like goal).

**Recommended: D2-chosen** — honors "Qdrant + n8n" and "foarte simplu", reuses the most,
single hop. Revisit if the goal shifts to a sellable template.

### Live request flow (D2-chosen)

```
avatar.js → POST /api/agent (Django, VPS A)
  ├─ throttle + validate + resolve page→tower/floor/avatar
  ├─ embed query (fastembed, local)  ── already in-process
  ├─ Qdrant search (filters + boosts) → hits
  ├─ if best < KNOWN: prepared-answer-or-deflection  (no n8n, no model)  ← today's TDD
  └─ else: POST n8n webhook {system, passages, question, lang} (VPS B)
             └─ n8n: call model → {answer, tokens_in, tokens_out, model}
  → Usage.create(..., tokens_in, tokens_out) ; return {answer}
```

**Webhook response contract:** `{answer, tokens_in, tokens_out, model}`. Django reads the
token counts off this response (as `answer.py` reads them off the Anthropic SDK today) so
per-answer cost accounting in `Usage` survives the move. If n8n returns no token counts,
`Usage` records 0 — acceptable but lossy, so the contract requires them.

### Ingestion flow

```
dashboard upload / import_turnuri → knowledge.index(doc)
  ├─ parse + chunk + embed (unchanged) → Postgres Chunk (source of truth)
  └─ Qdrant: delete points where doc_id=? ; upsert new points (id=chunk.id, payload)
```

### v1 scope decisions (settled — my calls, owner may veto at approval)

- **Single model, no per-module selection.** Today `answer.py` uses one model
  (`claude-haiku-5-5`) for everything; there is no per-tower model field. v1 keeps one
  model, configured **once in the n8n workflow** (the model chosen in D3). No Django
  model field, no `model` key in the webhook payload. A per-module override (a `Tower`
  field + admin UI) is a clean later addition, deferred to keep "foarte simplu".
- **Generation only in the live path; automations are later hooks.** The n8n workflow v1
  does retrieval-context-in → model-out, nothing else per answer. Lead capture / email
  already run as a *separate* n8n flow off `audit.js`; the avatar answer path must not
  block on side-effects (protects the latency/error budget). The workflow leaves an
  obvious seam to add per-answer automations later.
- **Retrieval parity, not ANN approximation.** Today's ranking (`+.06` own-tower/floor
  boost, "own floor's 3 best always included") is an exact scan over the whole corpus.
  Against Qdrant: fetch the filtered candidate set (Qdrant filter on active/tower/floor)
  and **re-rank in Django** to reproduce the exact boosts and the own-floor rule. The
  corpus is a few thousand passages, so this is cheap and preserves today's behavior
  exactly, rather than silently changing it via top-k ANN.

## Decisions resolved by the owner (2026-12-26)

### D1 — Qdrant runs self-hosted on the **site VPS** (85.215.69.83).
A `georgeai-qdrant` container alongside the rest, on the shared `gethub` network. Django
reaches it locally (fast ingest writes). n8n (app.n8n-studio.com) reads it cross-VPS,
exposed via `gethub-traefik` over HTTPS with an API key (never public-anonymous).
Builder: give the collection a persistent volume, and restrict reach to a bearer key /
the n8n VPS only.

### D3 — The n8n workflow calls **Claude Haiku** (`claude-haiku-5-5`), as today.
Keeps the tuned multilingual behavior; one model for all modules (see v1 scope).
**Open launch precondition (not a build blocker):** the Anthropic account configured
*inside n8n* must be funded — the previous agent shipped dead because it was not. The
owner has **not yet confirmed** funding; verify before flipping `AGENT_BACKEND` to
`qdrant_n8n`.

## What's left to the builder

- Exact Qdrant client choice (qdrant-client in Django; the n8n **Qdrant Vector Store**
  node or HTTP). See the `qdrant` skill family for deployment/sizing; the `georgeai-n8n`
  skill for the n8n instance conventions.
- Collection creation/migration mechanics and the `reindex_qdrant` command details.
- The n8n webhook auth (shared secret / header), and how n8n-side usage (if any) is
  recorded vs. Django's `Usage`.
- Test strategy: keep Django tests offline by faking the Qdrant client (as `fastembed`
  is faked today); the admin "try" tool keeps using local Postgres search so it needs no
  Qdrant. Preserve the current `towers` test suite green.
- Keeping `answer.py` as the admin "try" path + reference implementation of the guardrails.

## Rollout / safety

- Build behind a flag: `AGENT_BACKEND = "local" | "qdrant_n8n"`. Default stays `local`
  until the n8n flow is funded and verified, so production is never half-migrated.
- `reindex_qdrant` must be run (and verified via the admin "try" parity) before flipping
  the flag.
- Postgres `Chunk` remains the source of truth, so a rollback is just flipping the flag.
