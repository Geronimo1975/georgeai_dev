# Design — „Vreau și eu acest sistem": calea de comandă per turn

> Sub-proiectul **1 din 4** al programului de evoluție a interfeței cu turnurile.
> Ordinea programului (aprobată): **1) calea de comandă** → 2) Jarvis care acționează (n8n+MCP)
> → 3) avatar vorbitor (HeyGen+voce) → 4) backbone RAG (LiteLLM→vector DB) + observabilitate.

## Intenție și de ce

Site-ul are deja „exemplele" (portofoliul `/work/`, demo-urile live, serviciile), dar nu are
**butonul de comandă**. Scopul, în cuvintele proprietarului: *„exemplele pe care le am pe site
să fie comandate și de alți clienți — alți clienți să spună «Vreau și eu acest exemplu, acest
sistem.»"*

Steaua polară e **conversia**: demo → dorință → comandă. Acest sub-proiect transformă fiecare
suprafață comandabilă într-un punct de captură a intenției: un vizitator spune „vreau sistemul X",
devine un **lead calificat** (știm *care* sistem și *cine*), iar lead-ul ajunge la George prin
conducta n8n existentă.

## Obiective (goals)

- Un CTA vizibil **„Vreau și eu acest sistem"** pe **fiecare pagină** (widget flotant global),
  cu sistemul-țintă **preselectat din pagina curentă**.
- Mapare pagină → sistem pentru cele trei suprafețe alese:
  - `/work/<slug>` → unul din cele 5 exemple din `georgeai_work.json`.
  - demo-uri live → produsul corespunzător (`assistant`/Jarvis → `chatbot`; `n8n` → `autopilot`;
    asistent telefonic → `phone-24-7`).
  - `/services/<slug>` → serviciul respectiv (5 categorii).
  - orice altă pagină → „sistem custom" generic.
- Un formular mic: **nume + contact + sistem (preselectat) + mesaj opțional + limbă** → `POST /api/order`.
- Endpoint **Django `/api/order`** în app-ul `towers`: validează, **înregistrează** lead-ul
  (model `Order`), **forward-ează** la webhook-ul n8n, răspunde `{ok:true}`.
- **5 limbi** (en/de/fr/ro/ar), consecvent cu `avatar.js` / `audit.js`.
- **TDD** de la cap la coadă (în stilul testelor `towers` existente).

## Non-obiective (non-goals)

- Fără checkout Stripe instant în acest sub-proiect (lead întâi; `/pricing/` își păstrează link-urile Stripe).
- Fără atingeri la district-ul 3D sau la agentul RAG (`/api/agent`).
- Fără HeyGen / voce / MCP (acelea sunt sub-proiectele 2–4).

## Anti-obiective (ce îl face eșec chiar dacă „merge tehnic")

- Un CTA care colectează date **înainte de consimțământ** sau care încalcă postura GDPR/Abmahnung
  a site-ului (fonturi self-hosted, analytics consent-gated). Formularul trebuie să poarte nota de
  confidențialitate + link, ca `audit.js`.
- Un lead **care nu spune George CARE sistem** → lead inutil. Maparea pagină→sistem e esențială.
- Să strice fluxul de lead existent (`audit.js` → `georgeai-free-audit`) sau agentul.
- Să **modifice sistemul de turnuri din frontend** (district-ul 3D, `pages/cinematic/`,
  `avatar.js`, `jarvis.js`). CTA-ul e un widget **pur aditiv**, injectat separat la deploy; nu
  atinge randarea turnurilor existente. *(cerință explicită a proprietarului, 2026-12-26)*

## Constrângeri

- Paginile cinematice sunt **statice**, servite de nginx; `/api/` e deja proxy-at către Django,
  deci `/api/order` merge în producție **fără modificări de nginx**.
- Front-end-ul trebuie **injectat la deploy** (ca `avatar.js` prin `seo/inject_widget.py`) ca să
  supraviețuiască re-exportului și să acopere și paginile generate. Injecția e **idempotentă** (marker).
- n8n e la `app.n8n-studio.com` (VPS-ul lui George), nu `n8n.rotocon.world`.
- `Order` stochează PII (date lăsate voluntar de vizitator) — spre deosebire de `Usage` care nu
  stochează niciodată textul. Deci: acces doar din admin + notă de retenție.

## Abordări considerate

1. **Pur front-end → webhook n8n** (refolosind tiparul `audit.js`). Cea mai ușoară, fără back-end,
   se potrivește cu ce e live. Compromis: **netestabilă cu TDD**, fără evidență pe server, nu avansează
   direcția „viitor Django", mapare/validare mai fragile.
2. **Endpoint Django `/api/order` în `towers` + widget global** — **ALEASĂ**. Testabilă (TDD, ca
   `/api/agent`), înregistrează lead-urile (`Order`), forward la n8n, se aliniază cu viitorul Django.
   Compromis: puțin mai mult de lucru (model+migrare+endpoint) decât un simplu POST la webhook.
   Aleasă pentru că servește direct direcția programului și premisa `/django-tdd`.
3. **Checkout Stripe direct per exemplu.** Respinsă pentru acest sub-proiect: cele 5 exemple din
   `/work/` sunt sisteme custom, high-ticket — acolo „lasă-ți datele, te contactez" convertește mai
   bine. Produsele fixe de pe `/pricing/` își păstrează checkout-ul Stripe; legătura se poate adăuga ulterior.

## Ce s-a decis (cum le-am stabilit împreună)

- Abordarea **#2** (endpoint Django + widget global).
- **Lead întâi**, nu Stripe.
- **Toate cele patru suprafețe**, livrate ca **un CTA global** cu tabel de mapare pagină→sistem.
- Refolosim tiparul **shadow-DOM + 5 limbi** din `avatar.js`.
- Forward către **n8n**.

## Piese de implementat (schiță pentru builder)

### Back-end (`backend/towers/`)
- **Model `Order`**: `created_at`, `system` (slug + etichetă lizibilă), `source`
  (`work`/`demo`/`service`/`general`), `name`, `contact`, `message` (opțional), `lang`, `page`,
  `status` (`new`/`sent`/`handled`), `note` (rezultat forward n8n). Admin-only; înregistrat în admin.
- **Endpoint `order`** (`towers/views.py`, DRF `@api_view(["POST"])`, `AllowAny`, throttle scope
  `order`): validează (`name`, `contact`, `system`, `lang`) ca în `agent`; creează `Order`;
  POST la webhook n8n cu timeout, tolerant la eșec (înregistrează lead-ul chiar dacă n8n e jos,
  marcat `new` pentru re-trimitere); `400` input greșit, `429` rate-limit, `200 {ok:true}` succes.
- **URL**: `path("api/order", order, name="order")` în `backend/backend/urls.py`.
- **Migrare** pentru `Order`.

### Front-end (`backend/assets/order.js`)
- Buton flotant „Vreau și eu acest sistem" (shadow DOM, 5 limbi), colț opus față de `avatar.js`
  ca să nu se suprapună.
- La click: formular (nume, contact, mesaj) cu **sistemul preselectat** dedus din `location.pathname`
  prin tabelul de mapare (încorporat sau dedus din cale).
- `POST /api/order` cu `credentials:"omit"`; mesaje succes/eșec; notă de confidențialitate + link.
- Se retrage (ca `avatar.js`) când district-ul 3D umple ecranul? — **de decis** (vezi „întrebări").

### Deploy
- Injector nou (extindere `seo/inject_widget.py` sau `seo/inject_order.py`) + copiere `order.js` în
  `site/`, idempotent prin marker; adăugat ca strat în `deploy.sh`, rulează și cu `--no-content`.

### Teste (TDD, `towers/tests.py`)
- Lead valid → `Order` creat + forward n8n apelat (webhook mock-uit, ca `anthropic` în testele
  existente).
- Input greșit → `400`; rate-limit → `429`.
- Maparea pagină→sistem produce slug-ul corect pentru `/work/<slug>`, demo-uri, `/services/<slug>`,
  pagină generică.
- n8n jos → lead-ul tot se înregistrează (`status=new`), endpoint-ul nu pică.

## Lăsat în seama builder-ului (decizii minore / de verificat)

- Câmpurile exacte ale `Order` și dacă `contact` e un singur câmp sau `email`+`telefon`.
- Slug-urile exacte pentru cele 5 exemple `/work/` (de citit din `georgeai_work.json`) și pentru servicii.
- Dacă există o **pagină dedicată de demo telefonic**; dacă nu, `phone-24-7` se mapează pe serviciul/
  secțiunea relevantă.
- **Webhook n8n**: refolosim `georgeai-free-audit` sau creăm `georgeai-order` (recomandat: nou, ca n8n
  să rute ze comenzile separat) — sub-sarcină n8n.
- Copy-ul în 5 limbi + textul exact de consimțământ + ținta link-ului de confidențialitate.
- Pragurile de rate-limit.
