# Avatar RAG on Qdrant + n8n — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Serve the `towers` avatar's RAG from Qdrant (knowledge store) with generation run by an n8n workflow, behind a flag, without changing today's behavior.

**Architecture:** Approach A. Django keeps the dashboard, parsing/chunking, local embeddings, retrieval ranking, and all guardrails; it dual-writes chunk vectors to Qdrant and, when `AGENT_BACKEND="qdrant_n8n"`, reads candidates from Qdrant and sends the assembled prompt to an n8n webhook for the model call. Postgres `Chunk` stays the source of truth; Qdrant is a serving index; the whole switch hides behind `AGENT_BACKEND` (default `local`).

**Tech Stack:** Django 5.2, DRF, `qdrant-client` (in-memory mode for tests), `fastembed` (existing, 384-dim), `httpx` (existing), n8n (`app.n8n-studio.com`) + Anthropic Claude Haiku.

**Spec:** `docs/superpowers/specs/2026-12-26-qdrant-n8n-rag-design.md`

## Global Constraints

- Tests use Django's `TestCase` (no pytest). Run: `cd backend && DATABASE_URL='sqlite://:memory:' .venv/bin/python manage.py test towers` (offline; see `backend-local-test-run` memory).
- Embeddings: `fastembed` `paraphrase-multilingual-MiniLM-L12-v2`, **384-dim, L2-normalized**. Qdrant collection: **384-dim, Cosine distance**.
- `knowledge.search(...)` return type stays **`list[tuple[float, Chunk]]`** — `answer.py`, `views.py`, and the admin "try" view must not need changes.
- Postgres `Chunk` is the source of truth; Qdrant is rebuildable from it. No data lives only in Qdrant.
- Model call: `claude-haiku-5-5`, `max_tokens=1500`, timeout 17s (match `answer.py` today).
- `AGENT_BACKEND` default `"local"` → production behavior is unchanged until the flag is flipped. Tests that exercise the new path set it via `override_settings`.
- Secrets via `django-environ` env vars only; never in source. New vars: `AGENT_BACKEND`, `QDRANT_URL`, `QDRANT_API_KEY`, `QDRANT_COLLECTION`, `N8N_AGENT_URL`, `N8N_AGENT_KEY`.
- Tests fake Qdrant with `QDRANT_URL=":memory:"` and fake embeddings by patching `knowledge.embed` (as the existing suite does).

## Review Focus

1. **Qdrant unreachable at query time (flag on)** → retrieval falls back to the local Postgres/NumPy path so the avatar still answers. — pinned in Task 3 (`test_qdrant_unreachable_falls_back_to_local`).
2. **n8n webhook error/timeout** → behaves exactly like a provider failure today: `Usage.ok=False`, `Unavailable(502)`, and the view's prepared-answer/deflection fallback still fires. — Task 4 (`test_n8n_failure_is_clean_like_the_provider`).
3. **Deactivated tower/floor/document still answerable from Qdrant** → excluded by *live* active flags read from Postgres, never from a stale Qdrant payload. — Task 3 (`test_qdrant_search_respects_active_toggles`).
4. **Re-indexing a changed document leaves stale vectors** → point id = chunk id and delete-by-`doc_id` before upsert. — Task 1 (`test_reindex_replaces_points_no_stale`), exercised end-to-end in Task 2 (`test_indexing_a_document_also_writes_qdrant`).
5. **n8n response missing `tokens_in/out`** → `Usage` records 0, no crash. — Task 4 (`test_missing_tokens_record_zero`).

---

### Task 1: Qdrant client wrapper + settings + dependency

**Files:**
- Create: `backend/towers/vectordb.py`
- Modify: `backend/backend/settings.py` (add `AGENT_BACKEND`, `QDRANT_URL`, `QDRANT_API_KEY`, `QDRANT_COLLECTION`)
- Modify: `backend/requirements.txt` (add `qdrant-client>=1.12,<2`)
- Test: `backend/towers/tests.py` (new `VectorDBTests`)

**Interfaces — Produces:**
- `vectordb.get_client() -> QdrantClient` — cached; `QDRANT_URL == ":memory:"` → `QdrantClient(":memory:")`, else `QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)`. Module global `_client`; `None` rebuilds.
- `vectordb.ensure_collection() -> None` — create collection `settings.QDRANT_COLLECTION` (size 384, Cosine) if absent; idempotent.
- `vectordb.upsert_document(doc: Document) -> None` — delete points where `doc_id == doc.pk`, then upsert one point per `doc.chunks` with `id=chunk.id`, `vector=np.frombuffer(chunk.vector, float32)`, payload `{chunk_id, doc_id, tower_id, floor_id, page, title, text}`.
- `vectordb.delete_document(doc_id: int) -> None` — delete all points with that `doc_id`.
- `vectordb.query(vector, limit: int, floor_id: int | None = None) -> list[tuple[float, dict]]` — nearest points (optionally payload-filtered to `floor_id`), each `(score, payload)`.

- [ ] **Step 1: Write failing `VectorDBTests`** in `tests.py`. `setUp`: `override_settings(QDRANT_URL=":memory:")`, set `vectordb._client = None`, patch `knowledge.embed` with `fake_embed`, `vectordb.ensure_collection()`. Tests:
  - `test_ensure_collection_is_idempotent` — call twice; `get_client().get_collection(COLLECTION)` has vector size 384.
  - `test_upsert_then_query_finds_the_passage` — create a `Document(body=...)`, `knowledge.index` it (gives it chunks+vectors), `vectordb.upsert_document(doc)`; `query(fake_embed(["Telefon Paket"])[0], limit=3)` returns a payload whose `text` contains the passage and `doc_id == doc.pk`.
  - `test_reindex_replaces_points_no_stale` — upsert; change `doc.body`, `knowledge.index`, `upsert_document`; `query` returns only the new text (point count for `doc_id` == new chunk count).
  - `test_delete_document_removes_points` — upsert, `delete_document(doc.pk)`, `query` returns nothing for it.

- [ ] **Step 2: Run, verify red**

Run: `cd backend && DATABASE_URL='sqlite://:memory:' .venv/bin/python manage.py test towers.tests.VectorDBTests -v2`
Expected: FAIL (`ModuleNotFoundError: towers.vectordb` / `qdrant_client`).

- [ ] **Step 3: Add `qdrant-client>=1.12,<2` to `requirements.txt` and install** into `.venv`. Add the settings vars (`env(...)` with defaults: `AGENT_BACKEND="local"`, `QDRANT_URL=""`, `QDRANT_API_KEY=""`, `QDRANT_COLLECTION="georgeai_knowledge"`).

- [ ] **Step 4: Implement `backend/towers/vectordb.py`** with the five functions above. `COLLECTION = settings.QDRANT_COLLECTION`. Use `qdrant_client.models.PointStruct`, `VectorParams(size=384, distance=Distance.COSINE)`, `Filter`/`FieldCondition` for the `floor_id` and `doc_id` filters.

- [ ] **Step 5: Run, verify green**

Run: `cd backend && DATABASE_URL='sqlite://:memory:' .venv/bin/python manage.py test towers.tests.VectorDBTests -v2`
Expected: PASS.

- [ ] **Step 6: Commit** — `git add backend/towers/vectordb.py backend/towers/tests.py backend/backend/settings.py backend/requirements.txt && git commit -m "feat(towers): Qdrant client wrapper behind settings"`

---

### Task 2: Dual-write ingestion + `reindex_qdrant` command

**Files:**
- Modify: `backend/towers/knowledge.py` (`index()` upserts to Qdrant)
- Create: `backend/towers/management/commands/reindex_qdrant.py`
- Modify: `backend/towers/models.py` or a new `backend/towers/signals.py` + `apps.py` ready() (Document `post_delete` → `vectordb.delete_document`)
- Test: `backend/towers/tests.py` (extend `VectorDBTests` or new `IngestionQdrantTests`)

**Interfaces — Consumes:** `vectordb.*` (Task 1). **Produces:** `python manage.py reindex_qdrant` (ensure_collection recreated, then upsert every `Document` that has chunks; prints counts).

- [ ] **Step 1: Write failing tests.**
  - `test_indexing_a_document_also_writes_qdrant` — with `QDRANT_URL=":memory:"`, `knowledge.index(doc)` then `vectordb.query(...)` finds the doc without an explicit `upsert_document` call.
  - `test_reindex_qdrant_rebuilds_from_postgres` — create docs+chunks, wipe collection (`ensure_collection` after drop), `call_command("reindex_qdrant")`, `query` finds them; count == total chunks.
  - `test_deleting_a_document_removes_its_qdrant_points` — `doc.delete()` → `query` for its `doc_id` empty.

- [ ] **Step 2: Run, verify red**

Run: `... manage.py test towers.tests.IngestionQdrantTests -v2`
Expected: FAIL (index does not touch Qdrant; command missing).

- [ ] **Step 3: Implement.** In `knowledge.index`, after the Postgres `Chunk` write, guard `if settings.QDRANT_URL: vectordb.upsert_document(doc)` (reuse the just-written chunk vectors). Add the `post_delete` signal. Write `reindex_qdrant` command (recreate collection, loop `Document.objects.filter(chunks__isnull=False).distinct()`, `upsert_document`).

- [ ] **Step 4: Run, verify green** — same command. Expected PASS. Also run the whole suite to confirm the existing `KnowledgeTests` stay green with `QDRANT_URL` unset (guard off).

- [ ] **Step 5: Commit** — `git commit -m "feat(towers): dual-write chunks to Qdrant + reindex_qdrant command"`

---

### Task 3: Flag-aware retrieval with Postgres-parity

**Files:**
- Modify: `backend/towers/knowledge.py` (`search()` gains a Qdrant branch)
- Test: `backend/towers/tests.py` (new `QdrantSearchTests`, mirroring `KnowledgeTests`)

**Interfaces — Consumes:** `vectordb.query`. **Produces:** unchanged `search(question, tower, floor=None, limit=8) -> list[tuple[float, Chunk]]`; behavior identical, source swapped when `AGENT_BACKEND == "qdrant_n8n" and settings.QDRANT_URL`.

**Approach (fixed):** Qdrant branch embeds the query, calls `vectordb.query` for the global top-`limit*5` and (if `floor`) a `floor_id`-filtered top-3, maps payload `chunk_id`→live `Chunk` (`select_related` document/tower/floor), **filters by live active flags** (`document.active`, floor active-or-null, tower null/active/current — same predicate as the SQL `here`), then applies the existing `+.06` own-tower/floor boost and the "own floor's 3 best" rule, returning `[(score, Chunk)]`. On any Qdrant exception: log and fall back to the local path.

- [ ] **Step 1: Write failing `QdrantSearchTests`** (subclass the `Base`/corpus setup used by `KnowledgeTests`; `override_settings(AGENT_BACKEND="qdrant_n8n", QDRANT_URL=":memory:")`, reindex into memory in `setUp`).
  - `test_qdrant_search_matches_local_search` — for several queries, assert `[text for _,c in search(q, tower, floor)]` equals the result of the same call forced through the local path (toggle `AGENT_BACKEND` with `self.settings(...)`). Include a cross-tower query.
  - `test_qdrant_search_respects_active_toggles` — deactivate a tower, a floor, and a document; assert each disappears from Qdrant-path results (live flags, not stale payload).
  - `test_qdrant_search_keeps_own_floor_best` — port `test_own_floor_is_always_among_the_passages` to the Qdrant path.
  - `test_qdrant_unreachable_falls_back_to_local` — monkeypatch `vectordb.query` to raise; assert `search` still returns the local result (no exception).

- [ ] **Step 2: Run, verify red**

Run: `... manage.py test towers.tests.QdrantSearchTests -v2`
Expected: FAIL (search ignores the flag).

- [ ] **Step 3: Implement the Qdrant branch** in `knowledge.search` per the fixed approach. Keep the local branch untouched as the `else`.

- [ ] **Step 4: Run, verify green** — the class above, then the full `towers` suite (the admin "try" test and `AgentTests` must stay green with the flag off).

- [ ] **Step 5: Commit** — `git commit -m "feat(towers): Qdrant-backed retrieval behind AGENT_BACKEND, with local fallback"`

---

### Task 4: Generation via the n8n webhook

**Files:**
- Modify: `backend/towers/answer.py` (the generate step becomes flag-aware)
- Modify: `backend/backend/settings.py` (`N8N_AGENT_URL`, `N8N_AGENT_KEY`)
- Test: `backend/towers/tests.py` (extend `AgentTests` or new `N8nGenerationTests`)

**Interfaces — Produces:** when `AGENT_BACKEND == "qdrant_n8n"`, `ask()` POSTs `{system, messages}` to `N8N_AGENT_URL` (header `X-Agent-Key: N8N_AGENT_KEY`, `httpx`, timeout 17) and reads `{answer, tokens_in, tokens_out}`; everything before the model call (retrieval, off-topic/known, prepared answers, language) is unchanged. Per the spec's v1 decision the **model and `max_tokens` are configured in n8n, not sent** (any `model` in the response is informational — `Usage` has no model field). On any `httpx` error / non-200 / unparseable body → `text=""`, same `reason`/`Usage(ok=False)`/`raise Unavailable(reason, 502)` path as an `anthropic.APIError` today.

- [ ] **Step 1: Write failing tests** (`override_settings(AGENT_BACKEND="qdrant_n8n", N8N_AGENT_URL="http://n8n.test/webhook/agent", QDRANT_URL=":memory:")`; patch `httpx.post`; reindex corpus to memory so an on-topic question reaches generation).
  - `test_generation_goes_to_n8n_when_flag_on` — post an on-topic question; assert `httpx.post` called once with URL + a JSON body with exactly the keys `system` and `messages` (no `model`); response `{"answer":"...","tokens_in":9,"tokens_out":5}` → `{"answer":"..."}` and `Usage` has `tokens_in=9, tokens_out=5, ok=True`.
  - `test_n8n_failure_is_clean_like_the_provider` — `httpx.post` raises `httpx.RequestError`; assert 502 + `{"answer":""}` + `Usage.ok=False`; with a matching `Faq`, the view returns the prepared answer (reuse today's fallback).
  - `test_missing_tokens_record_zero` — response `{"answer":"ok"}` (no tokens) → answer returned, `Usage.tokens_in==0`, no crash.
  - `test_anthropic_path_untouched_when_flag_off` — default flag (`local`): `httpx.post` not called, Anthropic mock used (existing `test_answers_from_the_documents` still green).

- [ ] **Step 2: Run, verify red**

Run: `... manage.py test towers.tests.N8nGenerationTests -v2`
Expected: FAIL (ask always calls Anthropic).

- [ ] **Step 3: Implement** the flag branch in `ask()`'s generate section; add the two settings vars. Keep `MODEL`, `max_tokens=1500`, timeout 17.

- [ ] **Step 4: Run, verify green** — the class above, then the full `towers` suite.

- [ ] **Step 5: Commit** — `git commit -m "feat(towers): route generation through the n8n webhook behind the flag"`

---

### Task 5: Qdrant container + environment (infra; verification, not unit tests)

**Files:**
- Modify: `deploy/docker-compose.yml` (service `georgeai-qdrant`: `qdrant/qdrant` image, named volume for `/qdrant/storage`, on the external `gethub_gethub-network`, `QDRANT__SERVICE__API_KEY` from env, Traefik labels exposing it over HTTPS on a subdomain, **no anonymous access**)
- Modify: `backend/.env.example` (document the six new vars)

- [ ] **Step 1:** Add the service + volume + Traefik labels. `docker compose -f deploy/docker-compose.yml config` validates.
- [ ] **Step 2 (verify):** On the site VPS, container starts; from the **n8n VPS**, `curl -H "api-key: $KEY" https://<qdrant-host>/collections` returns 200; the same without the key returns 401/403.
- [ ] **Step 3: Commit** — `git commit -m "chore(deploy): self-hosted Qdrant container exposed to n8n with API key"`

---

### Task 6: n8n `georgeai-agent` workflow (external; built via the `georgeai-n8n` skill)

Build on `app.n8n-studio.com` (n8n MCP): **Webhook** (POST, path `agent`, validates `X-Agent-Key`) → **Anthropic Chat** node (model from body, `system` + `messages`, `max_tokens`) → **Respond to Webhook** returning `{answer, tokens_in, tokens_out, model}` (map token counts from the Anthropic node's usage). Export to `docs/n8n-georgeai-agent.json`.

- [ ] **Step 1:** Build and export the workflow; commit `docs/n8n-georgeai-agent.json`.
- [ ] **Step 2 (verify):** `curl` the webhook with a sample `{system, messages, model, max_tokens}` → well-formed `{answer, tokens_in, tokens_out}`. **D3 precondition:** confirm the Anthropic credential in n8n is funded (the previous agent shipped dead without credit).
- [ ] **Step 3: Commit** — `git commit -m "feat(n8n): georgeai-agent generation workflow"`

---

## Rollout (after all tasks green; gated on D3 funding — not a code task)

1. Set `QDRANT_URL/API_KEY`, `N8N_AGENT_URL/KEY` on prod; keep `AGENT_BACKEND=local`.
2. `python manage.py reindex_qdrant`; verify parity in the admin "Întreabă avatarul" tool (same passages as before).
3. Confirm the n8n Anthropic credential is funded.
4. Flip `AGENT_BACKEND=qdrant_n8n`, redeploy. **Rollback = flip back to `local`** (Postgres path, unchanged).
