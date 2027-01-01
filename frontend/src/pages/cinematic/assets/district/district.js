/* The agent district: nine photographed towers on real 3D volumes, floors you can hover,
   rooms rebuilt as a LiDAR-style scan from photo + depth map, and a video guide inside.
   Markup and English copy: tools/cinematic/frag/hero.html. Translations: tools/cinematic/district_i18n.py.
   Everything is self-hosted here; without WebGL the photo, the floors and the text still work. */
(async () => {
'use strict';
const root = document.getElementById('hero');
if (!root || !root.classList.contains('district')) return;
const DIR = '/cinematic/assets/district/', $ = id => document.getElementById(id);
const stage = $('stage'), view = $('d-view'), data = $('d-data'), lang = document.documentElement.lang || 'en';
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches, touch = matchMedia('(pointer:coarse)').matches;
const text = (el, s) => el.querySelector(s).textContent.trim();
const A = [...data.querySelectorAll('article')].map(a => ({ id: a.dataset.id, shape: a.dataset.shape, t: text(a, 'h2'), p: text(a, 'p'),
  f: [...a.querySelectorAll('li')].map(l => ({ t: text(l, 'b'), p: text(l, 'span'), room: l.dataset.room, img: l.dataset.room })) }));
const COFFEE = A.pop(), S = Object.fromEntries([...data.querySelectorAll('[data-s]')].map(p => [p.dataset.s, p.textContent.trim()]));
const FAQ = [...document.querySelectorAll('#faq details')].map(d => [text(d, 'summary'), text(d, 'p')]);

/* photo space: centre column, ground row, camera distance (px of the 5440 px original) */
const HX = 2720, GY = 2800, D0 = 5340, DEPTH = [1.03, .97, 1.05, 1, .94, 1.02, .97, 1.04, .99];
const geo = await (await fetch(DIR + 'towers.json')).json();
geo.forEach((g, i) => { const L = g.rows.at(-1); g.cx = (L[1] + L[2]) / 2 - HX; g.w = L[2] - L[1]; g.top = GY - (i === 4 ? 560 : g.rows[0][0]); g.s = DEPTH[i];
  g.d = g.w * (A[i].shape === 'round' ? 1 : .86); g.X = g.s * g.cx; g.Z = D0 * (1 - g.s) - g.s * g.d / 2; });

const cam = { x: 0, y: 0, z: D0, fx: 0, fy: 0, h: 3400 }, goal = { ...cam };
/* light on the skyline: 1 = night, .3 = dusk. Below 1 the daylight photos (…d.webp) are loaded as well. */
const HOME = 1;
let W = 1, H = 1, cur = -1, room = -1, hov = -1, fl = 0, pan = 0, mx = 0, my = 0, yaw = 0, yawGoal = 0, night = 1, last = -1, copyBottom = 280, headBottom = 170, base = 0;
const small = () => W <= 820, narrow = () => W / H < 1.05;
const measure = () => { W = stage.clientWidth; H = stage.clientHeight; const c = $('d-copy'), h = c.querySelector('h1');
  /* the headline fills the width: one line on wide screens, two on phones */
  h.style.cssText = 'font-size:100px;white-space:nowrap;width:max-content'; const em = h.offsetWidth / 100; h.style.cssText = '';
  h.style.fontSize = Math.min(c.clientWidth / em / (narrow() ? .57 : 1) * .995, H * .115).toFixed(1) + 'px'; copyBottom = c.offsetTop + c.offsetHeight; headBottom = c.offsetTop + h.offsetHeight;
  const b = $('cc-banner'); base = b && !b.hidden ? Math.min(b.offsetHeight, H * .3) : 0; stage.style.setProperty('--base', base + 'px'); };   // the cookie banner never covers the controls
/* off-axis ("shift lens") projection: verticals stay vertical, like architecture photography */
const project = (x, y, z) => { const k = cam.z / (cam.z - z), s = H / cam.h; return [W / 2 + (cam.x + (x - cam.x) * k - cam.fx) * s, H / 2 - (cam.y + (y - cam.y) * k - cam.fy) * s, k * s]; };
function frame() {
  if (cur < 0) {
    const a = W / H, ground = (narrow() ? 146 : 98) + base, need = narrow() ? (H - ground - copyBottom - 14) / 2690 : Math.min((H - ground - headBottom - 4) / 2240, (H - ground - copyBottom - 10) / 1740);   // the tall roof ends below the headline (only its spire crosses it), the others below the intro on the left
    const s = Math.max(.05, Math.min(need, narrow() ? 1 : W / 5380));
    goal.h = H / s; const lim = Math.max(0, 2620 - goal.h * a / 2); pan = Math.max(-lim, Math.min(lim, pan));
    goal.fx = pan; goal.fy = goal.h / 2 - ground / s; goal.x = pan + (calm ? 0 : mx * 330); goal.y = calm ? 0 : -my * 60; goal.z = D0;
  } else {
    const g = geo[cur], m = small(), D = D0 * .8, k = g.s * D / (D - g.Z);
    goal.z = D; goal.x = g.X + (calm ? 0 : mx * 60); goal.h = m ? 1330 * k / .42 : 1420 * k; goal.y = g.top * g.s - 1200;
    const px = goal.h / H, topY = goal.y + (g.top * g.s - goal.y) * D / (D - g.Z);
    goal.fy = topY + (m ? 160 : 186) * px - goal.h / 2; goal.fx = g.X - ((m ? .2 : .16) * W - W / 2) * px;
  }
}

/* ---------- interface ---------- */
const icons = [...$('d-icons').children];
const setHov = i => { if (i === hov) return; hov = i; icons.forEach((b, j) => b.classList.toggle('on', j === i)); };
icons.forEach((b, i) => { b.onclick = () => go(A[i].id); b.onpointermove = b.onfocus = () => { setHov(i); if (narrow() && b.matches(':focus-visible')) pan = geo[i].X; }; b.onpointerleave = b.onblur = () => setHov(-1); });
const go = h => { if (location.hash.slice(1) !== h) { history.pushState(null, '', h ? '#' + h : location.pathname + location.search); route(); } };
const back = () => go(room >= 0 ? A[cur].id : '');
$('d-back').onclick = back;
addEventListener('popstate', route); addEventListener('hashchange', route);
document.addEventListener('keydown', e => {
  if (cur < 0 || scrollY > innerHeight * .6 || e.target.closest('input')) return;
  if (e.key === 'Escape') back();
  if (room < 0 && (e.key === 'ArrowUp' || e.key === 'ArrowDown')) { e.preventDefault(); floor(Math.max(0, Math.min(5, fl + (e.key === 'ArrowUp' ? 1 : -1)))); }
});
let F = [], tags = [], heading = '';
function route() {
  const m = /^#([a-z-]+?)(?:-([1-5]))?$/.exec(location.hash) || [], i = A.findIndex(a => a.id === m[1]), r = i >= 0 && m[2] ? +m[2] : -1;
  const key = i + ':' + r; if (key === heading) return; heading = key;   // popstate and hashchange both land here
  const was = cur, wasRoom = room;
  const apply = () => {
    if (i !== cur) {
      cur = i; setHov(-1);
      if (i < 0) { yawGoal = 0; yaw = Math.atan2(Math.sin(yaw), Math.cos(yaw)); if (was >= 0) icons[was].focus({ preventScroll: true }); }
      else { yaw = 0; yawGoal = -.52; last = i; build(i); }
    }
    room = r; stage.classList.toggle('at-tower', i >= 0 && r < 0); stage.classList.toggle('at-room', r >= 0);
    if (r >= 0) { floor(r); enter(); } else if (wasRoom >= 0) leave();
  };
  if ((r >= 0) !== (wasRoom >= 0) && !calm) { stage.classList.add('cutting'); setTimeout(() => { apply(); setTimeout(() => stage.classList.remove('cutting'), 120); }, 300); } else apply();
}
function build(i) {
  F = [{ t: A[i].t, p: A[i].p, img: `i${i}L` }, ...A[i].f, { t: COFFEE.t, p: COFFEE.p, img: 'coffee', room: 'coffee', talk: true }];
  const box = $('d-floors'); box.replaceChildren(...F.map((f, j) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = f.t; b.onpointermove = b.onfocus = b.onclick = () => { if (j !== fl) floor(j); }; return b; }));
  tags = [...box.children]; $('d-pic').replaceChildren(); floor(0);
  F.forEach(f => { new Image().src = DIR + f.img + '.webp'; });
}
function floor(j) {
  fl = j; const f = F[j]; tags.forEach((b, k) => { b.classList.toggle('on', k === j); b.setAttribute('aria-pressed', k === j); });
  $('d-title').textContent = f.t; $('d-text').textContent = f.p; $('d-enter').hidden = !f.room; $('d-talk').hidden = !!f.talk; $('d-book').hidden = !f.talk;
  $('d-enter').classList.toggle('btn-ghost', !!f.talk);
  const P = $('d-pic'), im = new Image(); im.src = DIR + f.img + '.webp'; im.alt = ''; P.append(im);
  im.decode().catch(() => {}).then(() => { if (P.lastChild === im) [...P.children].forEach(c => c.classList.toggle('on', c === im)); });
  setTimeout(() => [...P.children].forEach(c => { if (c !== P.lastChild) c.remove(); }), 650);
}
$('d-enter').onclick = () => go(A[cur].id + '-' + fl);
$('d-pic').onclick = () => { if (F[fl].room) go(A[cur].id + '-' + fl); };
$('d-talk').onclick = () => { floor(5); tags[5].focus(); };
const zone = j => { const g = geo[cur], t = GY - g.top + (small() ? 70 : 85), h = Math.min(1080, small() ? 1060 : (H - 216 - base) * 1420 / H - 85) / 6; return [t + (5 - j) * h, t + (6 - j) * h]; };
const poster = $('d-view').querySelector('img');   // the still photo follows the same projection, so it lines up with the icons before 3D starts and without WebGL
function place() {
  { const [x, y, k] = project(0, 0, 0), q = k / 0.30045; poster.style.cssText = `width:3000px;height:1000px;max-width:none;transform-origin:0 0;transform:translate(${(x - 1500 * q).toFixed(1)}px,${(y - 902 * q).toFixed(1)}px) scale(${q.toFixed(4)})`; }
  if (cur < 0) geo.forEach((g, i) => { const [x, y] = project(g.X, 0, g.Z), w = icons[i].offsetWidth || 52; icons[i].style.transform = `translate(${(x - w / 2).toFixed(1)}px,${(y + 28).toFixed(1)}px)`; });
  else if (room < 0) {
    const g = geo[cur]; let rx = 0;
    tags.forEach((b, j) => { const z = zone(j), [x, y, k] = project(g.X, (GY - (z[0] + z[1]) / 2) * g.s, g.Z); rx = x + g.w * g.s * .68 * k + 10; b.style.transform = `translate(${rx.toFixed(1)}px,${(y - 22).toFixed(1)}px)`; });
    stage.style.setProperty('--rl', Math.round(W * .16 + g.w * .68 * H / 1420 + 10 + 190 + 34) + 'px');
    stage.style.setProperty('--fw', small() ? Math.max(120, W - rx - 16) + 'px' : '190px');
  }
}

/* ---------- the guide: greeting in video, answers from the page's own FAQ (or your endpoint) ---------- */
const VID = { en: 1, de: 1, ro: 1, fr: 1, ar: 1 }, endpoint = root.dataset.endpoint || '';
const video = document.createElement('video'); video.playsInline = true; video.preload = 'none'; video.crossOrigin = 'anonymous';
/* between two sentences she keeps looking at the visitor: a calm silent loop (tools/cinematic/idle.sh), never a frozen picture */
const idle = document.createElement('video'); idle.playsInline = idle.muted = idle.loop = true; idle.preload = 'auto'; idle.crossOrigin = 'anonymous';
const alive = () => { if (!idle.src) idle.src = DIR + 'agent-idle.mp4?v=2'; if (!calm) idle.play().catch(() => {}); };
let sound = true, talkT = 0, nod = 0;
/* one voice only: the guide's own, recorded (tools/cinematic/voice.py). A text without a recording stays text; the browser's voice is never used. */
const audio = new Audio(); let clips = new Set(); audio.preload = 'none';
fetch(DIR + 'voice/voice.json').then(r => r.json()).then(j => { clips = new Set(j[lang]); }).catch(() => {});
const key = t => { let h = 0x811c9dc5; for (let i = 0; i < t.length; i++) h = Math.imul(h ^ t.charCodeAt(i), 0x01000193); return (h >>> 0).toString(16).padStart(8, '0'); };
const say = (t, me) => { const p = document.createElement('p'); p.textContent = t; if (me) { p.className = 'me'; $('d-asks').parentElement.classList.add('talked'); } const l = $('d-log'); l.append(p); l.scrollTop += p.getBoundingClientRect().top - l.getBoundingClientRect().top; };
const rest = () => { clearTimeout(talkT); video.pause(); };
const hush = () => { audio.onerror = audio.onended = null; audio.pause(); rest(); };
function speak(t) {
  hush(); if (!sound || !clips.has(key(t))) return;
  video.muted = true; video.loop = true; video.currentTime = .8; video.play().catch(() => {});
  audio.src = `${DIR}voice/${lang}/${key(t)}.mp3`; audio.onended = audio.onerror = rest; audio.play().catch(e => { if (e.name === 'NotAllowedError') talkT = setTimeout(rest, 6000); });
}
function greet() {
  say(S.hello);
  if (!VID[lang]) { speak(S.hello); return; }
  video.loop = false; video.muted = !sound; video.currentTime = 0;
  video.play().catch(() => { video.muted = true; video.play().catch(() => {}); });
}
function chips() {
  const f = F[room], q = f.talk ? [] : [[S.what, `${f.t}. ${f.p}`]];
  [0, 2, 4].forEach(i => FAQ[i] && q.push(FAQ[i]));
  const list = q.map(([t, a]) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = t; b.onclick = () => { b.disabled = true; const here = heading; say(t, 1); setTimeout(() => { say(a); nod = 1; speak(a); if (heading === here) maybeOffer(jsWantsContact(t) || jsWantsContact(a)); }, 350); }; return b; });
  const c = document.createElement('a'); c.href = $('d-book').href; c.textContent = $('d-book').textContent; $('d-asks').replaceChildren(...list, c);
}
/* Shown only when a configured endpoint fails twice. Kept here, not in the HTML: crawlers and AI assistants read hidden markup as page text. */
const PERSONAL = { en: 'George is the best person to answer that. Write to him and he will reply personally.', de: 'Das beantwortet Ihnen George am besten persönlich. Schreiben Sie ihm, er meldet sich bei Ihnen.',
  fr: 'George est le mieux placé pour vous répondre. Écrivez-lui, il vous répondra personnellement.', ro: 'La asta vă răspunde cel mai bine George. Scrieți-i și vă răspunde personal.', ar: 'جورج هو أفضل من يجيبك عن ذلك. راسله وسيرد عليك شخصيًا.' };
/* ---------- the contact form: offered once per visit when the visitor shows buying interest ---------- */
/* The lead config (enabled + the localized texts) comes from an /api/agent answer and is kept across rooms.
   A suggested-question chip is answered client-side without the backend; if no answer has arrived yet, the
   config is fetched once with GET /api/agent/lead?room=…&lang=… (read-only, no personal data). */
let leadCfg = null, leadShown = false;
const INTEREST = {   // mirrors leads.py: specific phrases for price/cost, duration, how to start, quote, contact. Whole words/phrases only.
  en: ['cost', 'costs', 'price', 'prices', 'pricing', 'quote', 'quoted', 'how much', 'how long', 'duration', 'how to start', 'how do i start', 'how can i start', 'get started', 'contact me', 'contact you', 'get in touch', 'call me', 'reach you', 'book a call'],
  de: ['kosten', 'kostet', 'preis', 'preise', 'angebot', 'wie lange', 'wie viel kostet', 'wie starte ich', 'wie fange ich an', 'wie kann ich starten', 'kontaktieren', 'kontakt aufnehmen', 'rufen sie mich', 'zurückrufen'],
  fr: ['prix', 'coût', 'coûte', 'coute', 'combien coûte', 'combien coute', 'combien ça coûte', 'devis', 'combien de temps', 'durée', 'duree', 'comment commencer', 'comment démarrer', 'me contacter', 'vous contacter', 'contactez-moi', 'prendre contact'],
  ro: ['preț', 'pret', 'prețul', 'pretul', 'cost', 'costă', 'costa', 'cât costă', 'cat costa', 'ofertă', 'oferta', 'cât durează', 'cat dureaza', 'durată', 'durata', 'cum încep', 'cum incep', 'cum pot începe', 'cum să încep', 'contactați-mă', 'contactati-ma', 'mă contactați', 'ma contactati'],
  ar: ['سعر', 'السعر', 'أسعار', 'تكلفة', 'التكلفة', 'كم التكلفة', 'كم تكلفة', 'عرض سعر', 'كم يستغرق', 'كم من الوقت', 'المدة', 'كيف أبدأ', 'كيف ابدأ', 'تواصل معي', 'اتصل بي', 'راسلني'],
};
const esc = w => w.replace(/[.*+?^$()|[\]{}]/g, '\\$&');
const INTEREST_RE = Object.fromEntries(Object.entries(INTEREST).map(([k, ws]) => [k, new RegExp('(^|[^\\p{L}\\p{N}])(' + ws.map(esc).join('|') + ')($|[^\\p{L}\\p{N}])', 'iu')]));
function jsWantsContact(t) {   // does this question or answer signal buying interest? (chip text is always in the page language)
  t = (t || '').toLowerCase();
  if (t.includes('€')) return true;
  return (INTEREST_RE[lang] || INTEREST_RE.en).test(t);
}
async function maybeOffer(interested) {   // offer the contact once, only when the lead config is known and switched on
  if (leadShown || !interested) return;
  const here = heading, slug = A[cur] && A[cur].id;
  if (!leadCfg && slug) {   // a suggested-question button answered in the browser: ask the backend for the switch and texts once
    try { const q = await fetch('/api/agent/lead?room=' + encodeURIComponent(slug) + '&lang=' + encodeURIComponent(lang), { signal: AbortSignal.timeout(8000) }); if (q.ok) leadCfg = await q.json(); } catch {}
  }
  if (heading !== here || leadShown || !leadCfg || !leadCfg.enabled) return;
  showLeadInvite();
}
const CONTACT_BTN = { en: 'Contact me', de: 'Kontakt aufnehmen', fr: 'Me contacter', ro: 'Contactați-mă', ar: 'تواصل معي' };
let leadDialog = null;
function showLeadInvite() {   // a compact line under the answer; the answer stays visible, the form opens on request
  if (leadShown || !leadCfg || !leadCfg.enabled) return;
  leadShown = true;   // offered once per visit
  const c = leadCfg, log = $('d-log');
  const wrap = document.createElement('div'); wrap.className = 'd-lead-offer';
  const invite = document.createElement('p'); invite.className = 'd-lead-invite'; invite.textContent = c.invite || c.title || '';
  const row = document.createElement('div'); row.className = 'd-lead-offer-row';
  const open = document.createElement('button'); open.type = 'button'; open.className = 'btn d-lead-open'; open.textContent = CONTACT_BTN[lang] || CONTACT_BTN.en;
  open.onclick = () => openLeadForm(open);
  const x = document.createElement('button'); x.type = 'button'; x.className = 'd-lead-dismiss'; x.textContent = '\u00d7'; x.setAttribute('aria-label', (PLAY[1] || 'Close'));
  x.onclick = () => { wrap.remove(); ($('d-ask').hidden ? $('d-back') : $('d-ask').elements.q).focus({ preventScroll: true }); };
  row.append(open, x); wrap.append(invite, row); log.append(wrap); log.scrollTop = log.scrollHeight;
}
function openLeadForm(opener) {
  if (leadDialog || !leadCfg) return;
  const c = leadCfg, note = $('d-note').querySelector('a'), slug = A[cur].id, level = room;
  const dlg = document.createElement('dialog'); dlg.className = 'd-lead'; dlg.setAttribute('aria-labelledby', 'ld-title');
  leadDialog = dlg;
  const x = document.createElement('button'); x.type = 'button'; x.className = 'd-lead-x'; x.textContent = '\u00d7'; x.setAttribute('aria-label', PLAY[1]);
  const title = document.createElement('h3'); title.className = 'd-lead-title'; title.id = 'ld-title'; title.textContent = c.title || c.invite || '';
  const form = document.createElement('form'); form.className = 'd-lead-form'; form.noValidate = true;
  const field = (name, label, type, extra) => {
    const d = document.createElement('div'); d.className = 'd-lead-field d-lead-' + name;
    const l = document.createElement('label'); l.htmlFor = 'ld-' + name; l.textContent = label;
    const el = document.createElement(type === 'textarea' ? 'textarea' : 'input'); el.id = 'ld-' + name; el.name = name;
    if (type !== 'textarea') el.type = type; Object.assign(el, extra || {}); d.append(l, el); return d;
  };
  const nameF = field('name', c.name || 'Name', 'text', { autocomplete: 'name', maxLength: 120 });
  const emailF = field('email', c.email || 'Email', 'email', { autocomplete: 'email', inputMode: 'email', maxLength: 254 });
  const phoneF = field('phone', c.phone || 'Phone', 'tel', { autocomplete: 'tel', inputMode: 'tel', maxLength: 40 });
  const msgF = field('message', c.message || 'Message', 'textarea', { rows: 2, maxLength: 2000 });
  const hp = document.createElement('input'); hp.name = 'website'; hp.className = 'd-lead-hp'; hp.tabIndex = -1; hp.autocomplete = 'off'; hp.setAttribute('aria-hidden', 'true');
  const consent = document.createElement('label'); consent.className = 'd-lead-consent';
  const cb = document.createElement('input'); cb.type = 'checkbox'; cb.name = 'consent'; cb.required = true;
  const ctext = document.createElement('span'); ctext.textContent = (c.consent || '') + ' ';
  const link = document.createElement('a'); link.href = note ? note.getAttribute('href') : '/cinematic/legal/#privacy'; link.textContent = note ? note.textContent.trim() : 'Privacy policy'; link.target = '_blank'; link.rel = 'noopener';
  ctext.append(link); consent.append(cb, ctext);
  const submit = document.createElement('button'); submit.type = 'submit'; submit.className = 'btn d-lead-submit'; submit.textContent = c.submit || 'Send';
  const msg = document.createElement('p'); msg.className = 'd-lead-msg'; msg.setAttribute('role', 'status'); msg.setAttribute('aria-live', 'polite');
  form.append(nameF, emailF, phoneF, msgF, hp, consent, submit, msg);
  dlg.append(x, title, form); document.body.append(dlg);
  const close = () => { if (dlg.open) dlg.close(); };
  x.onclick = close;
  dlg.addEventListener('click', e => { if (e.target === dlg) close(); });
  dlg.addEventListener('close', () => { dlg.remove(); leadDialog = null; if (opener && opener.isConnected) opener.focus({ preventScroll: true }); });
  dlg.showModal();   // Esc closes it natively; focus stays inside while open
  if (!touch) emailF.querySelector('input').focus({ preventScroll: true });
  const emailEl = emailF.querySelector('input'), phoneEl = phoneF.querySelector('input');
  form.onsubmit = async ev => {
    ev.preventDefault(); msg.textContent = ''; emailEl.setAttribute('aria-invalid', 'false'); phoneEl.setAttribute('aria-invalid', 'false');
    const email = emailEl.value.trim(), phone = phoneEl.value.trim();
    if (!cb.checked) { cb.focus(); msg.textContent = c.error || ''; return; }
    if (!email && !phone) { emailEl.setAttribute('aria-invalid', 'true'); phoneEl.setAttribute('aria-invalid', 'true'); emailEl.focus(); msg.textContent = c.error || ''; return; }
    submit.disabled = true;
    const body = JSON.stringify({ name: nameF.querySelector('input').value.trim(), email, phone, message: msgF.querySelector('textarea').value.trim(), consent: true, lang, room: slug, level, source: location.pathname + location.hash, website: hp.value });
    try {
      const r = await fetch('/api/agent/lead', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body, signal: AbortSignal.timeout(20000) });
      const j = await r.json().catch(() => ({}));
      if (r.ok && j.ok) {
        const ok = document.createElement('p'); ok.className = 'd-lead-done'; ok.setAttribute('role', 'status'); ok.textContent = j.message || c.success || '';
        dlg.replaceChildren(x, ok); x.focus({ preventScroll: true });
        const offer = document.querySelector('.d-lead-offer'); if (offer) { const done = document.createElement('p'); done.className = 'd-lead-done'; done.textContent = ok.textContent; offer.replaceChildren(done); }
      } else { msg.textContent = j.error || c.error || ''; submit.disabled = false; }
    } catch { msg.textContent = c.error || ''; submit.disabled = false; }
  };
}
const askAgent = async body => {   // 20 s per try, one retry; a refusal (switched off, over the limit) is final
  for (let n = 0; ; n++) try {
    const r = await fetch(endpoint, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body, signal: AbortSignal.timeout(20000) });
    if (r.status >= 400 && r.status < 500) n = 1;
    const j = await r.json(); if (!r.ok || !String(j.answer || '')) throw 0; return j;   // the whole object: {answer, lead?, offer_contact?}
  } catch (e) { if (n) throw e; await new Promise(f => setTimeout(f, 800)); }
};
$('d-ask').onsubmit = async e => {
  e.preventDefault(); const i = e.target.elements.q, q = i.value.trim(), log = $('d-log'), here = heading; if (!q || log.querySelector('.wait')) return;
  const history = [...log.children].filter(el => el.tagName === 'P').slice(-6).map(p => ({ me: p.className === 'me', text: p.textContent })); i.value = ''; say(q, 1); hush(); say('…'); log.lastChild.className = 'wait';   // only the chat lines, never the lead form
  const done = () => { log.querySelector('.wait')?.remove(); return heading === here; };   // the visitor may have left the room meanwhile
  try { const j = await askAgent(JSON.stringify({ room: A[cur].id, level: room, floor: F[room].t, lang, question: q, history, lead_offered: leadShown })); if (j.lead) leadCfg = j.lead; if (done()) { say(j.answer); nod = 1; speak(j.answer); maybeOffer(!!j.offer_contact); } }
  catch { if (done()) { say(PERSONAL[lang] || PERSONAL.en); } }   // the field stays: the next question may work again
};
$('d-sound').onclick = e => { sound = !sound; e.currentTarget.setAttribute('aria-pressed', sound); if (!sound && !audio.paused) hush(); video.muted = !sound || video.loop; };
let scan = 0, scanOn = false;
$('d-scan').onclick = e => { scanOn = !scanOn; e.currentTarget.setAttribute('aria-pressed', scanOn); };
/* a screen in the room (panel: Etaje → ecran în cameră, videoclip): projected or on a TV, muted; the button or a click opens it with sound */
const PLAY = { en: ['Watch the film', 'Close'], de: ['Film ansehen', 'Schließen'], fr: ['Voir le film', 'Fermer'], ro: ['Vezi filmul', 'Închide'], ar: ['شاهد الفيلم', 'إغلاق'] }[lang] || ['Watch the film', 'Close'];
const screens = fetch('/api/agent/screens').then(q => q.ok ? q.json() : {}).catch(() => ({}));
const film = document.createElement('video'); film.playsInline = film.muted = film.loop = true; film.preload = 'auto';
let show = null; const filmBtn = document.createElement('button'); filmBtn.type = 'button'; filmBtn.id = 'd-film'; filmBtn.hidden = true;
filmBtn.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M7 4.5v15l12-7.5z"/></svg><span></span>';
filmBtn.lastChild.textContent = PLAY[0]; $('d-scan').before(filmBtn);
const roll = () => { if (show && !calm) film.play().catch(() => {}); };
async function hang() {
  const here = F[room], n = A[cur].f?.findIndex(f => f.t === here.t && f.room === here.room) + 1, f = (await screens)[A[cur].id]?.[n];
  if (!f || room < 0 || F[room] !== here) return;
  show = f; film.src = f.src; filmBtn.hidden = false; filmBtn.title = f.title; roll();
}
function unhang() { show = null; filmBtn.hidden = true; film.pause(); film.removeAttribute('src'); film.load(); }
function watch() {
  if (!show) return; hush(); film.pause();
  const d = document.createElement('dialog'), v = document.createElement('video'), x = document.createElement('button');
  d.className = 'd-cinema'; d.setAttribute('aria-label', show.title); v.src = show.src; v.poster = show.poster; v.controls = v.playsInline = v.autoplay = true; x.type = 'button'; x.textContent = PLAY[1];
  x.onclick = () => d.close(); d.onclick = e => { if (e.target === d) d.close(); }; d.onclose = () => { v.pause(); d.remove(); roll(); filmBtn.focus({ preventScroll: true }); };
  d.append(v, x); document.body.append(d); d.showModal();
}
filmBtn.onclick = watch;
let R3 = null;
function enter() {
  unhang(); hang();
  $('d-log').replaceChildren(); $('d-asks').parentElement.classList.remove('talked'); $('d-rtitle').textContent = F[room].t; chips(); $('d-ask').hidden = $('d-note').hidden = !endpoint; $('d-sound').hidden = !VID[lang] && !clips.size; $('d-back').focus({ preventScroll: true });
  if (!video.src) video.src = DIR + `agent-${VID[lang] ? lang : 'en'}.mp4?v=3`;
  alive(); scanOn = false; $('d-scan').setAttribute('aria-pressed', false); hush(); lx = ly = 0; mx = my = 0;
  R3?.load(F[room].room); setTimeout(() => { if (room >= 0) greet(); }, calm || !R3 ? 0 : 1500);
}
function leave() { hush(); unhang(); idle.pause(); $('d-enter').focus({ preventScroll: true }); }

/* ---------- WebGL ---------- */
let draw = () => {}, pick = () => null, onScreen = () => false, lx = 0, ly = 0;
async function gl() {
  const T = await import(DIR + 'three.module.min.js');
  const r = new T.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' }); r.outputColorSpace = T.LinearSRGBColorSpace;   // photos pass through untouched
  r.setPixelRatio(Math.min(devicePixelRatio, 2)); view.append(r.domElement);
  const sc = new T.Scene(), c = new T.PerspectiveCamera(), L = new T.TextureLoader(), an = r.capabilities.getMaxAnisotropy();
  const tex = async (n, o = {}) => { const t = await L.loadAsync(DIR + n); t.colorSpace = T.NoColorSpace; t.anisotropy = an; return Object.assign(t, o); };
  const N = { value: 0 }, tm = { value: 0 }, FLAT = 'varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}';
  const pair = async n => { const k = await tex(n + 'n.webp?v=2'); return [HOME < 1 ? await tex(n + 'd.webp') : k, k]; };
  const plate = async (n, y0, y1, z, frag, alpha) => {
    const [d, k] = await pair(n), s = (D0 - z) / D0;
    const m = new T.Mesh(new T.PlaneGeometry(1, 1), new T.ShaderMaterial({ transparent: !!alpha, depthWrite: !alpha, uniforms: { d: { value: d }, k: { value: k }, N, t: tm }, vertexShader: FLAT, fragmentShader: 'varying vec2 u;uniform sampler2D d,k;uniform float N,t;' + frag }));
    m.scale.set(16320 * s, (y1 - y0) * s, 1); m.position.set(0, (GY - (y0 + y1) / 2) * s, z); sc.add(m); return m; };
  // sky: mirrored left and right, clamped upwards
  (await plate('bg', -6000, 2840, -9000, 'void main(){vec2 p=vec2(u.x*3.-1.,1.-((1.-u.y)*8840.-6000.)/2840.);p.x=abs(p.x);p.x=1.-abs(1.-p.x);p=clamp(p,.001,.999);gl_FragColor=vec4(mix(texture2D(d,p).rgb,texture2D(k,p).rgb,N),1.);}')).renderOrder = -3;
  // the city behind: two hazy layers, composed from the facades of the same photo (tools/cinematic/city.py)
  for (const [n, z, o] of [['c1', -5200, -2], ['c2', -2400, -1]]) {
    const m = await plate(n, 1300, 2800, z, 'void main(){vec2 p=vec2((u.x-.5)*1.5+.5,u.y);p.x=abs(p.x);p.x=1.-abs(1.-p.x);vec4 a=texture2D(d,p);gl_FragColor=vec4(mix(a.rgb,texture2D(k,p).rgb,N),a.a);}');
    Object.assign(m.material, { depthWrite: false, blending: T.CustomBlending, blendSrc: T.SrcAlphaFactor, blendDst: T.OneMinusSrcAlphaFactor, blendSrcAlpha: T.ZeroFactor, blendDstAlpha: T.OneFactor }); m.renderOrder = o;   // drawn before the towers, so their edges blend over it
  }
  // shore and water: the water continues as its own reflection below the photo
  (await plate('fg', 2700, 3816, 60, 'void main(){float y=(1.-u.y)*1116.,w=max(0.,y-192.),f=min(1.,w/60.);vec2 p=vec2(u.x*3.-1.,0.);p.x+=(sin(y*.16+t*1.1)*.0007+sin(y*.43-t*1.7)*.0004)*f;float q=y+sin(p.x*90.+t*.8)*2.*f;q=q>372.?744.-q:q;q=q<192.&&y>372.?384.-q:q;p.x=abs(p.x);p.x=1.-abs(1.-p.x);p.y=1.-clamp(q/372.,.003,.997);gl_FragColor=vec4(mix(texture2D(d,p).rgb,texture2D(k,p).rgb,N)*(1.-smoothstep(300.,900.,y)*.75),smoothstep(20.,88.,y));}', 1)).renderOrder = 2;
  /* entrance build-up (threejs-towers skill: one rising clipping line, everything below is finished work).
     The "plane" is a uniform in the towers' own shader — not Three's clipping, to leave the day/night + alpha
     + band passes untouched — rising through the photo-y space (ro) shared by all nine towers, so the short
     towers finish first and the spire last. Entrance only, visibility-gated (the loop runs only on-screen),
     it latches, and reduced motion starts on the finished frame. */
  const Y0 = Math.min(...geo.map(g => g.rows[0][0])), CUT_HI = GY + 80, CUT_LO = Y0 - 120;
  const cutU = { value: calm ? CUT_LO : CUT_HI };   // shared by every tower material
  let built = calm, bprog = -0.12;   // -0.12 = a short hold while the poster cross-fades out before the build
  const towers = await Promise.all(geo.map(async (g, i) => {
    const [[d, k], a] = await Promise.all([pair('t' + i), tex(`t${i}a.png`)]);
    const P = [], U = [], Q = [], I = [], round = A[i].shape === 'round', M = round ? 48 : 8, n = round ? M + 1 : 8, wd = g.x1 - g.x0, ht = g.y1 - g.y0;
    g.rows.forEach(([y, l, e]) => { const cx = (l + e) / 2 - HX - g.cx, hw = (e - l) / 2, hd = hw * g.d / g.w;
      for (let j = 0; j < n; j++) { let x, z, f;
        if (round) { const t = j / M * 2 * Math.PI; x = Math.sin(t); z = Math.cos(t); f = .5 + .4925 * x; }
        else { const q = j >> 1, b = j & 1; x = [[-1, 1], [1, 1], [1, -1], [-1, -1]][q][b]; z = [[1, 1], [1, -1], [-1, -1], [-1, 1]][q][b]; f = b; }
        P.push(cx + x * hw, GY - y, z * hd); U.push((l + f * (e - l) - g.x0) / wd, 1 - (y - g.y0) / ht); Q.push(y); } });
    for (let y = 0; y < g.rows.length - 1; y++) for (let j = 0; j < M; j += round ? 1 : 2) { const p = y * n + j, q = p + n; I.push(p, q, p + 1, p + 1, q, q + 1); }
    const G = new T.BufferGeometry(); G.setAttribute('position', new T.Float32BufferAttribute(P, 3)); G.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); G.setAttribute('row', new T.Float32BufferAttribute(Q, 1)); G.setIndex(I); G.computeVertexNormals();
    const m = new T.Mesh(G, new T.ShaderMaterial({ side: T.DoubleSide, uniforms: { d: { value: d }, k: { value: k }, al: { value: a }, N: { value: 0 }, dim: { value: 1 }, b: { value: new T.Vector2() }, on: { value: 0 }, cut: cutU, box: { value: round ? 0 : 1 }, am: { value: ht / g.al } },
      vertexShader: 'varying vec2 u;varying float s,ro;uniform float box;attribute float row;void main(){u=uv;ro=row;vec3 n=normalize(mat3(modelMatrix)*normal);s=mix(1.,.56+.44*smoothstep(-.1,1.,n.z)-.1*max(n.x,0.),box);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader: `varying vec2 u;varying float s,ro;uniform sampler2D d,k,al;uniform float N,dim,on,am,cut;uniform vec2 b;
        void main(){if(ro<cut)discard;float h=(1.-u.y)*am;if(h<.985&&texture2D(al,vec2(u.x,1.-h)).r<.5)discard;
        vec3 e=texture2D(d,u).rgb,c=mix(e,texture2D(k,u).rgb,N);
        float I=smoothstep(b.x,b.x+3.,ro)*(1.-smoothstep(b.y-3.,b.y,ro))*on,g=smoothstep(.16,.62,dot(e,vec3(.3,.5,.2)));
        c=mix(c*(1.-.34*on),c*1.25+vec3(1.,.66,.34)*(.10+.62*g),I);
        float ln=(1.-smoothstep(1.2,2.6,abs(ro-b.x)))+(1.-smoothstep(1.2,2.6,abs(ro-b.y)));
        c=mix(c,vec3(.984,.369,.192),clamp(ln,0.,1.)*on);
        c=mix(c,vec3(.984,.369,.192),(1.-smoothstep(0.,46.,ro-cut))*.85);   // warm edge at the rising build line; self-extinguishes once below the base
        gl_FragColor=vec4(c*mix(s,1.,I*.35)*dim*(gl_FrontFacing?1.:.45),1.);}` }));
    m.scale.setScalar(g.s); m.position.set(g.X, 0, g.Z); m.userData.i = i; sc.add(m); return m; }));
  const ray = new T.Raycaster(), v = new T.Vector3();
  pick = (x, y) => { v.set(x / W * 2 - 1, 1 - y / H * 2, .5).applyMatrix4(c.projectionMatrixInverse).applyMatrix4(c.matrixWorld); ray.ray.origin.copy(c.position); ray.ray.direction.copy(v).sub(c.position).normalize();
    const h = ray.intersectObjects(towers)[0]; return h ? { i: h.object.userData.i, row: GY - h.point.y / geo[h.object.userData.i].s } : null; };

  /* ----- room: every pixel goes back to its distance; the scan front travels away from the visitor ----- */
  const rs = new T.Scene(), rc = new T.PerspectiveCamera(50, 1, .05, 40), TAN = .42, NEAR = 1.3, FAR = 7.5;
  const ru = { p: { value: null }, z: { value: null }, front: { value: 0 }, scan: { value: 0 }, size: { value: 2 }, t: tm, on: { value: 0 }, R: { value: 1 }, L: { value: new T.Vector3() }, C: { value: new T.Vector3() } };
  const DISP = `uniform sampler2D z;varying vec2 u;varying float Z;vec3 pos(vec2 q){float d=texture2D(z,q).r;Z=1./mix(1./${FAR.toFixed(1)},1./${NEAR.toFixed(1)},d);return vec3((q.x-.5)*2.*${(TAN * 16 / 9).toFixed(4)}*Z,(q.y-.5)*2.*${TAN}*Z,-Z);}`;
  const surf = new T.Mesh(new T.PlaneGeometry(1, 1, touch ? 240 : 400, touch ? 135 : 225), new T.ShaderMaterial({ transparent: true, uniforms: ru, vertexShader: DISP + 'varying vec3 w;void main(){u=uv;w=pos(uv);gl_Position=projectionMatrix*modelViewMatrix*vec4(w,1.);}',
    // L: the film's light on the room, strongest near the screen
    fragmentShader: 'uniform sampler2D p;uniform float front,scan,on,R;uniform vec3 L,C;varying vec2 u;varying vec3 w;varying float Z;void main(){if(fwidth(Z)/Z>.045)discard;float a=smoothstep(0.,1.6,front-Z)*(1.-scan);if(a<.01)discard;vec3 c=texture2D(p,u).rgb;vec3 q=(w-C)/R;q.z*=.45;c=c*(1.-.24*on)+(c*1.7+.03)*L*on/(1.+2.6*dot(q,q));gl_FragColor=vec4(c,a);}' }));
  const fill = new T.Mesh(new T.PlaneGeometry(1, 1), new T.ShaderMaterial({ uniforms: ru, vertexShader: FLAT, fragmentShader: 'uniform sampler2D p;uniform float front,scan;varying vec2 u;void main(){gl_FragColor=vec4(texture2D(p,u,1.5).rgb*.8*smoothstep(4.,9.,front)*(1.-scan*.94),1.);}' }));
  fill.scale.set(2 * TAN * 16 / 9 * 7.7, 2 * TAN * 7.7, 1); fill.position.z = -7.7;
  const nx = touch ? 380 : 620, ny = Math.round(nx * 9 / 16), pu = new Float32Array(nx * ny * 2), pp = new Float32Array(nx * ny * 3);
  for (let y = 0, i = 0; y < ny; y++) for (let x = 0; x < nx; x++, i += 2) { pu[i] = (x + .5 + (y & 1) * .5) / (nx + .5); pu[i + 1] = (y + .5) / ny; }   // scan lines, every second one offset
  const cg = new T.BufferGeometry(); cg.setAttribute('position', new T.BufferAttribute(pp, 3)); cg.setAttribute('uv', new T.BufferAttribute(pu, 2));
  const cloud = new T.Points(cg, new T.ShaderMaterial({ transparent: true, uniforms: ru, vertexShader: DISP + 'uniform float size,front;varying float f;void main(){u=uv;vec3 q=pos(uv);f=front-Z;gl_Position=projectionMatrix*modelViewMatrix*vec4(q,1.);gl_PointSize=size*(1.+1.1*exp(-f*f*9.));}',
    fragmentShader: 'uniform sampler2D p;uniform float front,scan,t;varying vec2 u;varying float Z,f;void main(){if(f<0.)discard;vec2 q=gl_PointCoord-.5;if(dot(q,q)>.25)discard;vec3 c=texture2D(p,u).rgb;float l=dot(c,vec3(.3,.55,.15));vec3 s=mix(vec3(.10,.20,.34),vec3(1.,.82,.62),smoothstep(.02,.55,l))*(.45+1.1*l);float h=exp(-f*f*7.),w=exp(-pow(Z-1.2-mod(t*1.1,8.),2.)*60.)*scan;s=mix(s,vec3(1.,.55,.32),clamp(h+w*.8,0.,1.));float a=max(h,max(scan,1.-smoothstep(.6,2.2,f)));if(a<.02)discard;gl_FragColor=vec4(s,a);}' }));
  surf.frustumCulled = cloud.frustumCulled = false; rs.add(fill, surf, cloud); fill.renderOrder = -1; cloud.renderOrder = 1;
  const vt = new T.VideoTexture(video); vt.colorSpace = T.NoColorSpace;
  const it = new T.VideoTexture(idle); it.colorSpace = T.NoColorSpace;
  const gu = { v: { value: vt }, w: { value: it }, mixed: { value: 1 }, nod: { value: 0 }, a: { value: 0 }, scan: ru.scan, t: tm, low: { value: 0 } };
  const guide = new T.Mesh(new T.PlaneGeometry(1, 1), new T.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, uniforms: gu, vertexShader: FLAT, premultipliedAlpha: true, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneMinusSrcAlphaFactor,
    // colour | alpha side by side; warm grade so the guide sits in the room's light; the figure is scanned in from the floor up
    fragmentShader: `varying vec2 u;uniform sampler2D v,w;uniform float a,scan,t,low,mixed,nod;vec3 at(vec2 q){return mix(texture2D(v,q).rgb,texture2D(w,q).rgb,mixed);}
      void main(){float up=smoothstep(.1,.75,u.y);vec2 p=u+mixed*vec2(sin(t*.55)*.0045+sin(t*.23)*.003,sin(t*1.25)*.0016)*up+vec2(0.,nod*.011)*smoothstep(.35,.7,u.y);p=clamp(p,.002,.998);   // she breathes and shifts her weight while she waits
      vec3 c=at(vec2(p.x*.5,p.y));float m=smoothstep(.08,.95,at(vec2(.5+p.x*.5,p.y)).r);
      m*=mix(1.,smoothstep(0.,.2,u.y),low);float k=smoothstep(0.,.12,a*1.2-u.y);vec2 e=vec2(.007,.012);float rim=m*(1.-min(min(at(vec2(.5+(p.x-e.x)*.5,p.y)).r,at(vec2(.5+min(p.x+e.x,.998)*.5,p.y)).r),at(vec2(.5+p.x*.5,min(p.y+e.y,.998))).r));   // a thin light from behind keeps the dark blazer off a dark room
      c=(c*vec3(.95,.87,.79)+vec3(.012,.014,.02)+vec3(.62,.6,.62)*rim*.42)*m;float ed=k*(1.-k)*4.;float ln=.5+.5*sin(u.y*520.);
      c=mix(c,(vec3(.9,.62,.42)*dot(c,vec3(.33))*1.7)*(.55+.45*ln),scan*.75)+vec3(1.,.5,.28)*ed*m;gl_FragColor=vec4(c*k,m*k*(1.-scan*.25));}` }));
  guide.renderOrder = 5; rs.add(guide);

  /* ----- the screen in the room: depth-tested, so whatever stands in front of it covers it ----- */
  const FZ = { i00: 2.95, i01: 3.3, i02: 5.15, i03: 2.6, i10: 3.3, i11: 2.6, i12: 2.4, i13: 2.5, i50: 2.9, i51: 2.7, i52: 3, i53: 1.95, i60: 4, i61: 4.6, i62: 4, i63: 1.5 };   // distance, from the depth maps
  const WALL = { i02: [.6065, .299, .404, .366] };   // a screen that is already in the photo: centre and size (u, v from the top)
  const ft = new T.VideoTexture(film); ft.colorSpace = T.NoColorSpace; const dark = new T.DataTexture(new Uint8Array([4, 5, 8, 255]), 1, 1); dark.needsUpdate = true;
  const fu = { v: { value: dark }, fa: { value: 1 }, sa: { value: 16 / 9 }, tv: { value: 0 }, k: { value: 0 }, scan: ru.scan };
  const face = new T.Mesh(new T.PlaneGeometry(1, 1), new T.ShaderMaterial({ transparent: true, uniforms: fu, vertexShader: FLAT,
    fragmentShader: `varying vec2 u;uniform sampler2D v;uniform float fa,sa,tv,k,scan;void main(){float e=mix(.012,.009,tv);vec2 b=vec2(e,e*sa),q=(u-b)/(1.-2.*b);if(u.y<(1.-tv)*(1.-k))discard;
      float rt=fa/sa;vec2 s=rt>.84&&rt<1.19?(rt>1.?vec2(1./rt,1.):vec2(1.,rt)):rt<1.?vec2(1./rt,1.):vec2(1.,rt),g=(q-.5)*s+.5;float in_=step(0.,q.x)*step(q.x,1.)*step(0.,q.y)*step(q.y,1.),pic=in_*step(0.,g.x)*step(g.x,1.)*step(0.,g.y)*step(g.y,1.);
      vec3 f=texture2D(v,clamp(g,.002,.998)).rgb*pic;float hot=1.08-.34*dot(q-.5,q-.5)*2.;
      vec3 pr=mix(vec3(.012),f*.93*hot+vec3(.045,.043,.04),in_),t=mix(vec3(.018,.019,.022),f*1.06+vec3(.012),in_)+vec3(.05)*smoothstep(.62,.2,abs(q.x*.8+q.y*.6-1.05))*.25*in_;
      vec3 c=mix(pr,t*mix(.12,1.,k),tv);float ln=.5+.5*sin(u.y*420.);c=mix(c,vec3(1.,.72,.5)*dot(c,vec3(.4))*(.5+.5*ln),scan*.7);gl_FragColor=vec4(c,1.);}` }));
  const solid = h => new T.Mesh(new T.PlaneGeometry(1, 1), new T.ShaderMaterial({ transparent: true, uniforms: { c: { value: new T.Color(h) }, scan: ru.scan }, vertexShader: FLAT, fragmentShader: 'varying vec2 u;uniform vec3 c;uniform float scan;void main(){gl_FragColor=vec4(c*(.55+.9*u.y),1.-scan*.6);}' }));
  const topBar = solid(0x1b1c20), lowBar = solid(0x15161a), poleL = solid(0x101114), poleR = solid(0x101114);
  // the projector's beam: the four sides of a pyramid from the ceiling to the picture
  const bg3 = new T.BufferGeometry(); bg3.setAttribute('position', new T.BufferAttribute(new Float32Array(36), 3)); bg3.setAttribute('uv', new T.BufferAttribute(new Float32Array([0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 1]), 2));
  const beam = new T.Mesh(bg3, new T.ShaderMaterial({ transparent: true, depthWrite: false, side: T.DoubleSide, blending: T.AdditiveBlending, uniforms: { L: ru.L, on: ru.on, t: tm }, vertexShader: FLAT,
    fragmentShader: 'varying vec2 u;uniform vec3 L;uniform float on,t;void main(){float a=(1.-u.y)*(.8+.2*sin(u.x*26.+t*.7))*on*smoothstep(0.,.12,u.y);gl_FragColor=vec4((L*.8+.12)*a*.16,1.);}' }));
  beam.frustumCulled = false; const rig = [face, topBar, lowBar, poleL, poleR, beam]; rig.forEach((m, i) => { m.renderOrder = i === 5 ? 4 : i ? 2 : 3; m.visible = false; rs.add(m); });
  const mini = document.createElement('canvas').getContext('2d', { willReadFrequently: true }); mini.canvas.width = mini.canvas.height = 4;
  let shown = null, sk = 0, tick = 0, still = null; const Lg = new T.Vector3(.12, .13, .16);
  const glow = src => { try { mini.drawImage(src, 0, 0, 4, 4); const p = mini.getImageData(0, 0, 4, 4).data; let a = 0, b = 0, d = 0; for (let i = 0; i < 64; i += 4) { a += p[i]; b += p[i + 1]; d += p[i + 2]; } Lg.set(a, b, d).multiplyScalar(1 / 16 / 255); } catch { /* first frame not decoded yet */ } };
  function drawScreen(dt, a, tv, m) {
    if (shown !== show) { shown = show; sk = 0; still = null; fu.v.value = dark; Lg.set(.1, .11, .14); if (show) { const me = show; L.load(show.poster, x => { if (shown === me) { x.colorSpace = T.NoColorSpace; still = x; glow(x.image); } }); } }
    const n = want, isTv = show?.kind === 'tv', wall = !m && !isTv && WALL[n]; rig.forEach(q => { q.visible = !!show; }); face.material.depthTest = !wall && !m; ru.on.value = show ? sk : 0; if (!show) return 0;
    const live = film.readyState > 1 && !calm, img = still?.image; fu.v.value = live ? ft : still || dark; fu.fa.value = live ? film.videoWidth / film.videoHeight : img ? img.width / img.height : 16 / 9;
    if (live && !(tick++ % 6)) glow(film); ru.L.value.lerp(Lg, Math.min(1, dt * 6)); if (t0 > 1.1 || calm) sk = calm ? 1 : Math.min(1, sk + dt / (isTv ? .5 : 1.3));
    const z = FZ[n] || 4, d = z - .2, vh = 2 * tv * d, vw = vh * a; let w, h, x, y;
    if (wall) { w = wall[2] * 2 * TAN * 16 / 9 * z; h = wall[3] * 2 * TAN * z; x = (wall[0] - .5) * 2 * TAN * 16 / 9 * z; y = (.5 - wall[1]) * 2 * TAN * z; }
    else { const px = vh / H, top = m ? 176 : Math.max(182, H * .235); w = m ? vw * .9 : Math.min(vw * .37, (H * .43) * px * 16 / 9); h = w * 9 / 16; x = m ? 0 : vw * .078; y = vh / 2 - top * px - h / 2 + (m ? rc.rotation.x * d : 0); }
    const e = sk * sk * (3 - 2 * sk); fu.k.value = wall ? 1 : e; fu.tv.value = isTv ? 1 : 0; fu.sa.value = w / h; face.scale.set(w, h, 1); face.position.set(x, y, -z + (wall ? .06 : 0));
    ru.C.value.set(x, y, -z); ru.R.value = w * .75;
    const free = !wall, hp = isTv ? h : h * e; topBar.visible = lowBar.visible = free && !isTv; poleL.visible = free; poleR.visible = free && !isTv; beam.visible = !isTv && !m;
    topBar.scale.set(w * 1.05, h * .06, 1); topBar.position.set(x, y + h / 2 + h * .03, -z + .01); lowBar.scale.set(w * 1.015, h * .022, 1); lowBar.position.set(x, y + h / 2 - hp - h * .011, -z + .01);
    const up = vh; poleL.scale.set(isTv ? w * .022 : w * .004, up, 1); poleL.position.set(isTv ? x : x - w * .46, y + h / 2 + up / 2, -z - .01); poleR.scale.copy(poleL.scale); poleR.position.set(x + w * .46, y + h / 2 + up / 2, -z - .01);
    if (beam.visible) { const P = [x * .6 + vw * .02, y + h / 2 + vh * .1, -.9], K = [[-1, 1], [1, 1], [1, -1], [-1, -1]].map(([i, j]) => [x + i * w * .488, y + (j > 0 ? h / 2 : h / 2 - (wall ? h : hp)) , -z + .07]), q = bg3.attributes.position; let o = 0; for (let i = 0; i < 4; i++) for (const p of [P, K[i], K[(i + 1) % 4]]) q.setXYZ(o++, ...p); q.needsUpdate = true; }
    return 1;
  }
  onScreen = (x, y) => { if (!show || !face.visible) return false; const q = new T.Vector2(x / W * 2 - 1, 1 - y / H * 2); ray.setFromCamera(q, rc); return ray.intersectObject(face).length > 0; };

  const cache = {}; let want = '', t0 = 0, aside = 0;
  R3 = { async load(n) { want = n; ru.p.value = null; const x = cache[n] ||= await Promise.all([tex(n + '.webp'), tex(n + 'z.png', { generateMipmaps: false, minFilter: T.LinearFilter })]); if (want !== n) return; ru.p.value = x[0]; ru.z.value = x[1]; ru.front.value = calm ? 12 : 1; t0 = 0; scan = 0; gu.a.value = calm ? 1 : 0; } };
  function drawRoom(k, dt) {
    if (!ru.p.value) { r.setClearColor(0x02060a); r.clear(); return; }
    t0 += dt; ru.front.value = calm ? 12 : 1 + Math.pow(Math.min(1, t0 / 3), 1.6) * 10.5; scan += ((scanOn ? 1 : 0) - scan) * k; ru.scan.value = scan;
    const a = W / H, m = small(), tv = Math.min(TAN, TAN * 16 / 9 / a) * .9; rc.fov = 2 * Math.atan(tv) * 180 / Math.PI; rc.aspect = a; rc.updateProjectionMatrix();
    ru.size.value = Math.max(1.6, H * r.getPixelRatio() * TAN / tv / ny * .92);
    const tx = calm ? 0 : mx * .13 + lx, ty = calm ? 0 : -my * .05 + ly; rc.position.x += (tx - rc.position.x) * k; rc.position.y += (ty - rc.position.y) * k; rc.position.z += (-(calm ? .1 : .1 + .12 * Math.min(1, t0 / 3)) - rc.position.z) * k;
    rc.rotation.set(0, rc.position.x * .22, 0); if (m) rc.rotation.x = -.16 * tv / TAN;
    // the guide keeps her place on screen: right of the conversation, or above it on phones
    aside += ((drawScreen(dt, a, tv, m) ? 1 : 0) - aside) * (calm || t0 < 1.2 ? 1 : k);   // she steps aside when there is a film to see
    const Zg = 2.1, vh = 2 * tv * Zg, h = vh * (m ? .4 - .11 * aside : .62 - .06 * aside), w = h * 810 / 960; gu.low.value = m ? 1 : 0; guide.scale.set(w, h, 1);
    guide.position.set(rc.position.x * .8 + vh * a * (m ? .24 * aside : .24 + .1 * aside), rc.position.y - vh / 2 + h / 2 + (m ? vh * (.35 + base / H) : -vh * .01) + (m ? rc.rotation.x * Zg : 0), rc.position.z - Zg);
    guide.rotation.y = rc.rotation.y; if (t0 > 1.3 || calm) gu.a.value += (1 - gu.a.value) * Math.min(1, dt * 2.2);
    const talks = video.readyState > 1 && !video.paused && !video.ended, ok = idle.readyState > 1;
    gu.mixed.value = !ok ? 0 : video.readyState < 2 ? 1 : Math.max(0, Math.min(1, gu.mixed.value + (talks ? -1 : 1) * dt / .28));
    nod = Math.max(0, nod - dt / 1.1); gu.nod.value = calm ? 0 : Math.sin(nod * Math.PI * 2) ** 2 * (nod > .5 ? 1 : .5);
    if (!calm && idle.paused && ok) alive();
    guide.visible = ok || video.readyState > 1; r.render(rs, rc);
  }
  let sw = 0, sh = 0; const band = [0, 0];
  draw = (t, k, dt) => {
    if (sw !== W || sh !== H) { r.setSize(W, H, false); sw = W; sh = H; }
    tm.value = calm ? 0 : t % 1000; if (room >= 0) return drawRoom(k, dt);
    c.position.set(cam.x, cam.y, cam.z); const n = 60, q = n / cam.z, w = cam.h * W / H;
    c.projectionMatrix.makePerspective((cam.fx - w / 2 - cam.x) * q, (cam.fx + w / 2 - cam.x) * q, (cam.fy + cam.h / 2 - cam.y) * q, (cam.fy - cam.h / 2 - cam.y) * q, n, 40000);
    c.projectionMatrixInverse.copy(c.projectionMatrix).invert(); c.updateMatrixWorld(); N.value = night;
    if (!built) { if (calm || cur >= 0) { cutU.value = CUT_LO; built = true; }   // reduced motion or deep-linked into a tower → skip to the finished skyline
      else { bprog += dt / 1.55; const e = bprog <= 0 ? 0 : bprog >= 1 ? 1 : 1 - Math.pow(1 - bprog, 3); cutU.value = CUT_HI + (CUT_LO - CUT_HI) * e; if (bprog >= 1) { built = true; cutU.value = CUT_LO; } } }
    if (cur >= 0) { const z = zone(fl); if (!band[0]) [band[0], band[1]] = z; band[0] += (z[0] - band[0]) * k * .6; band[1] += (z[1] - band[1]) * k * .6; } else band[0] = 0;
    towers.forEach((m, i) => { const u = m.material.uniforms, me = i === cur; u.N.value += ((cur >= 0 || i === hov ? 1 : night) - u.N.value) * k; u.dim.value += ((cur >= 0 && !me ? .2 : hov >= 0 && cur < 0 && i !== hov ? .6 : hov === i && cur < 0 ? 1.22 : 1) - u.dim.value) * k;
      u.on.value += ((me ? 1 : 0) - u.on.value) * k; if (me) u.b.value.set(band[0], band[1]); m.rotation.y = i === last ? yaw : 0; });
    r.render(sc, c);
  };
  if (room >= 0) R3.load(F[room].room);
  step(0, 0); r.domElement.classList.add('on');
}

/* ---------- pointer ---------- */
let dn = null;
const at = e => { const b = stage.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
const hit = row => { for (let j = 0; j < 6; j++) { const z = zone(j); if (row >= z[0] && row < z[1] && j !== fl) floor(j); } };
stage.addEventListener('pointermove', e => { const [x, y] = at(e); mx = x / W * 2 - 1; my = y / H * 2 - 1; });
view.addEventListener('pointermove', e => {
  const [x, y] = at(e);
  if (dn) { const dx = e.clientX - dn.x; dn.m = Math.max(dn.m, Math.abs(dx)); if (room >= 0) lx = Math.max(-.22, Math.min(.22, dn.l - dx * .0007)); else if (cur >= 0) yawGoal = dn.y + dx * .009; else if (narrow()) pan = dn.p - dx * cam.h / H; if (dn.m > 6) return; }
  if (room >= 0) view.style.cursor = onScreen(x, y) ? 'pointer' : '';
  if (e.pointerType === 'touch' || room >= 0) return;
  const h = pick(x, y); view.style.cursor = h && (cur < 0 || h.i === cur) ? 'pointer' : '';
  if (cur < 0) setHov(h ? h.i : -1); else if (h && h.i === cur) hit(h.row);
});
view.addEventListener('pointerleave', () => { if (cur < 0) setHov(-1); });
view.addEventListener('pointerdown', e => { view.setPointerCapture(e.pointerId); dn = { x: e.clientX, m: 0, y: yawGoal, p: pan, l: lx }; });
view.addEventListener('pointerup', e => { const d = dn; dn = null; if (!d || d.m > 6) return; if (room >= 0) { if (onScreen(...at(e))) watch(); return; } const h = pick(...at(e)); if (!h) return; if (cur < 0) go(A[h.i].id); else if (h.i === cur) hit(h.row); });
view.addEventListener('pointercancel', () => { dn = null; });

/* ---------- loop: rests off-screen and on hidden tabs ---------- */
let raf = 0, tp = 0, seen = true;
function step(t, dt) {
  const k = calm ? 1 : 1 - Math.exp(-dt * 5), kc = calm ? 1 : 1 - Math.exp(-dt * 3.4);
  if (room < 0) { frame(); for (const q in cam) cam[q] += (goal[q] - cam[q]) * kc; yaw += (yawGoal - yaw) * kc; night += ((cur >= 0 ? 1 : HOME) - night) * (calm ? 1 : 1 - Math.exp(-dt * 1.6)); }
  place(); draw(t, k, dt);
}
const loop = t => { raf = requestAnimationFrame(loop); step(t / 1000, Math.min(.05, (t - tp) / 1000)); tp = t; };
const run = () => { const on = seen && !document.hidden && !window.__hold; if (on && !raf) { tp = performance.now(); raf = requestAnimationFrame(loop); } else if (!on && raf) { cancelAnimationFrame(raf); raf = 0; } if (!on && room >= 0 && !window.__hold) { hush(); film.pause(); } else if (on && room >= 0 && !document.querySelector('.d-cinema')) roll(); };
new IntersectionObserver(([e]) => { seen = e.isIntersecting; run(); }).observe(stage);
document.addEventListener('visibilitychange', run);
new ResizeObserver(() => { measure(); frame(); if (calm) Object.assign(cam, goal); }).observe(stage);
document.fonts?.ready.then(measure);
if ($('cc-banner')) new MutationObserver(measure).observe($('cc-banner'), { attributes: true, attributeFilter: ['hidden', 'class', 'style'] });
measure(); route(); frame(); Object.assign(cam, goal); place(); window.__district = step; run();
gl().catch(e => { console.warn('District: 3D unavailable, the photo stays', e); view.querySelector('canvas')?.remove(); });
})();
