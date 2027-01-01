/*
 * georgeai.de — the AI avatar on every page.
 *
 * Asks /api/agent/info what it knows here (panel: Turnuri, Pagini, Răspunsuri pregătite)
 * and shows nothing when that fails or the page is switched off, so a page never carries
 * a broken assistant. Prepared questions answer at once; typed ones go to /api/agent.
 * No cookies, nothing stored. Injected by seo/inject_widget.py. Lives in a shadow root:
 * page styles and this file cannot affect each other.
 */
(function () {
  "use strict";
  if (window.gaAvatar) return;

  var COPY = {
    en: { open: "Ask the AI guide", role: "AI avatar, not a person", close: "Close", hello: "Hello! I am the AI guide here. Pick a question or write your own.",
      ph: "Your question", send: "Send", wait: "Writing an answer", fail: "I cannot answer that right now. George will answer you personally.", many: "That was a lot of questions at once. Please try again in a minute.",
      talk: "Talk to George", note: "Typed questions are answered by an AI from Anthropic. Please enter no personal data.", privacy: "Privacy" },
    de: { open: "KI-Guide fragen", role: "KI-Avatar, kein Mensch", close: "Schließen", hello: "Guten Tag! Ich bin der KI-Guide dieser Seite. Wählen Sie eine Frage oder schreiben Sie Ihre eigene.",
      ph: "Ihre Frage", send: "Senden", wait: "Antwort wird geschrieben", fail: "Das kann ich gerade nicht beantworten. George antwortet Ihnen persönlich.", many: "Das waren viele Fragen auf einmal. Bitte versuchen Sie es in einer Minute erneut.",
      talk: "Mit George sprechen", note: "Geschriebene Fragen beantwortet eine KI von Anthropic. Bitte keine persönlichen Daten eingeben.", privacy: "Datenschutz" },
    ro: { open: "Întreabă ghidul AI", role: "Avatar AI, nu o persoană", close: "Închide", hello: "Bună ziua! Sunt ghidul AI al acestei pagini. Alegeți o întrebare sau scrieți-o pe a dumneavoastră.",
      ph: "Întrebarea dumneavoastră", send: "Trimite", wait: "Se scrie răspunsul", fail: "Nu pot răspunde la asta acum. George vă răspunde personal.", many: "Au fost multe întrebări deodată. Vă rog să încercați din nou peste un minut.",
      talk: "Vorbiți cu George", note: "La întrebările scrise răspunde un AI de la Anthropic. Vă rugăm să nu introduceți date personale.", privacy: "Confidențialitate" },
    fr: { open: "Demander au guide IA", role: "Avatar IA, pas une personne", close: "Fermer", hello: "Bonjour ! Je suis le guide IA de cette page. Choisissez une question ou écrivez la vôtre.",
      ph: "Votre question", send: "Envoyer", wait: "Réponse en cours", fail: "Je ne peux pas répondre à cela pour le moment. George vous répondra personnellement.", many: "Cela fait beaucoup de questions à la fois. Merci de réessayer dans une minute.",
      talk: "Parler à George", note: "Une IA d'Anthropic répond aux questions écrites. Merci de ne pas saisir de données personnelles.", privacy: "Confidentialité" },
    ar: { open: "اسأل المرشد الذكي", role: "شخصية ذكاء اصطناعي وليست إنسانًا", close: "إغلاق", hello: "مرحبًا! أنا المرشد الذكي لهذه الصفحة. اختر سؤالًا أو اكتب سؤالك.",
      ph: "سؤالك", send: "إرسال", wait: "تُكتب الإجابة", fail: "لا أستطيع الإجابة عن ذلك الآن. سيجيبك جورج شخصيًا.", many: "أسئلة كثيرة دفعة واحدة. يُرجى المحاولة بعد دقيقة.",
      talk: "تحدث مع جورج", note: "يجيب ذكاء اصطناعي من Anthropic عن الأسئلة المكتوبة. يُرجى عدم إدخال بيانات شخصية.", privacy: "الخصوصية" }
  };
  var lang = (document.documentElement.lang || "en").slice(0, 2).toLowerCase();
  if (!COPY[lang]) lang = "en";
  var t = COPY[lang], base = "/cinematic/" + (lang === "en" ? "" : lang + "/"), rtl = lang === "ar";
  var calm = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;

  var CSS = ":host{all:initial}*{box-sizing:border-box;margin:0;font-family:'Plus Jakarta Sans',system-ui,-apple-system,sans-serif}" +
    "[hidden]{display:none!important}button,input{font:inherit;color:inherit}button{cursor:pointer}" +
    ":focus-visible{outline:3px solid #ffc47a;outline-offset:2px}" +
    ".fab{position:fixed;left:20px;bottom:calc(20px + env(safe-area-inset-bottom));z-index:99980;display:flex;align-items:center;gap:12px;padding:5px 20px 5px 5px;border:1px solid #34497d;border-radius:999px;background:#0b1937;color:#fff;font-weight:600;font-size:15px;box-shadow:0 8px 28px rgba(2,7,22,.55)}" +
    ".fab:hover{border-color:#ffc47a}.fab img{width:46px;height:46px;border-radius:50%;object-fit:cover;display:block}" +
    ".box{position:fixed;left:20px;bottom:calc(20px + env(safe-area-inset-bottom));z-index:99992;width:392px;max-width:calc(100vw - 24px);height:620px;max-height:calc(100dvh - 40px);display:flex;flex-direction:column;overflow:hidden;border:1px solid #22345f;border-radius:16px;background:#0b1937;color:#cdd6ea;box-shadow:0 24px 70px rgba(2,7,22,.75)}" +
    ".rtl .fab,.rtl .box{left:auto;right:20px}.rtl .fab{padding:5px 5px 5px 20px}" +
    ".head{display:flex;align-items:center;gap:14px;padding:14px 16px;border-bottom:1px solid #182648;background:#0e1f45}" +
    ".face{position:relative;flex:none;width:68px;height:68px;border-radius:50%;overflow:hidden;background:#040b1f}.face img,.face video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.face video{opacity:0;transition:opacity .25s}.face.on video{opacity:1}" +
    ".who{flex:1;min-width:0}.who b{display:block;color:#fff;font-size:18px;font-weight:700}.who span{font-size:14px;color:#ffc47a}" +
    ".x{flex:none;width:44px;height:44px;border:1px solid #22345f;border-radius:50%;background:#040b1f;color:#fff;font-size:22px;line-height:1;display:grid;place-items:center;padding:0 0 3px}" +
    ".log{flex:1;min-height:0;overflow-y:auto;overscroll-behavior:contain;padding:16px;display:flex;flex-direction:column;gap:10px}" +
    ".log p{max-width:88%;padding:11px 14px;border-radius:14px;background:#14264f;color:#e8eefb;font-size:16px;line-height:1.5;overflow-wrap:anywhere;align-self:flex-start}.log p.me{align-self:flex-end;background:#ffc47a;color:#040b1f}" +
    ".log a{align-self:flex-start;min-height:44px;display:inline-flex;align-items:center;padding:0 18px;border-radius:999px;background:#fb5e31;color:#040b1f;font-weight:700;font-size:15px;text-decoration:none}" +
    ".q{display:flex;flex-direction:column;gap:8px;align-items:flex-start}.q button{min-height:44px;padding:9px 16px;border:1px solid #34497d;border-radius:22px;background:transparent;color:#fff;font-size:15px;line-height:1.35;text-align:start}.q button:hover{border-color:#ffc47a}" +
    ".dots i{display:inline-block;width:7px;height:7px;margin:0 2px;border-radius:50%;background:#ffc47a;animation:d 1s infinite alternate}.dots i+i{animation-delay:.2s}.dots i+i+i{animation-delay:.4s}@keyframes d{to{opacity:.25}}" +
    "form{display:flex;gap:8px;padding:12px 16px 8px;border-top:1px solid #182648}input{flex:1;min-width:0;height:46px;padding:0 14px;border:1px solid #34497d;border-radius:12px;background:#040b1f;color:#fff;font-size:16px}input::placeholder{color:#96a4c4}" +
    ".go{flex:none;height:46px;padding:0 18px;border:0;border-radius:999px;background:#fb5e31;color:#040b1f;font-weight:700;font-size:15px}.go:disabled{background:#22345f;color:#cdd6ea}" +
    ".note{padding:0 16px 12px;font-size:13px;line-height:1.45;color:#96a4c4}.note a{color:#ffc47a}" +
    ".sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}" +
    "@media(max-width:560px){.fab{left:12px;bottom:calc(76px + env(safe-area-inset-bottom));padding:4px}.rtl .fab{left:auto;right:12px;padding:4px}.fab span{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}.fab img{width:54px;height:54px}.box,.rtl .box{left:0;right:0;bottom:0;width:100%;max-width:none;height:86dvh;border-radius:16px 16px 0 0}}" +
    "@media(prefers-reduced-motion:reduce){.dots i{animation:none}}";

  function el(tag, props, kids) {
    var n = document.createElement(tag);
    Object.keys(props || {}).forEach(function (k) { if (k in n && k !== "list") n[k] = props[k]; else n.setAttribute(k, props[k]); });
    (kids || []).forEach(function (c) { n.append(c); });
    return n;
  }

  function start(info) {
    var host = el("div", { id: "ga-avatar" }), root = host.attachShadow({ mode: "open" }), wrap = el("div", { className: rtl ? "rtl" : "", dir: rtl ? "rtl" : "ltr", lang: lang });
    var fab = el("button", { className: "fab", type: "button" }, [el("img", { src: "/avatar/face.webp?v=2", alt: "", width: 46, height: 46 }), el("span", { textContent: t.open })]);
    var face = el("div", { className: "face" }, [el("img", { src: "/avatar/face.webp?v=2", alt: "" })]), video = null, quiet = 0;
    var x = el("button", { className: "x", type: "button", textContent: "×" }); x.setAttribute("aria-label", t.close);
    var log = el("div", { className: "log" }); log.setAttribute("role", "log");
    var asks = el("div", { className: "q" }), input = el("input", { type: "text", maxLength: 300, placeholder: t.ph, autocomplete: "off" }); input.setAttribute("aria-label", t.ph);
    var go = el("button", { className: "go", type: "submit", textContent: t.send }), form = el("form", {}, [input, go]);
    var note = el("p", { className: "note", textContent: t.note + " " }, [el("a", { href: base + "legal/#privacy", textContent: t.privacy })]);
    var box = el("div", { className: "box", hidden: true }, [el("div", { className: "head" }, [face, el("div", { className: "who" }, [el("b", { textContent: info.name || "George AI" }), el("span", { textContent: t.role })]), x]), log, form, note]);
    box.setAttribute("role", "dialog"); box.setAttribute("aria-label", t.open);
    note.append(".");
    root.append(el("style", { textContent: CSS }), wrap); wrap.append(fab, box);
    var history = [], busy = false;

    function talk(text) {
      if (calm) return;
      if (!video) { video = el("video", { src: "/avatar/talk.mp4?v=2", muted: true, loop: true, playsInline: true }); face.append(video); }
      clearTimeout(quiet); video.play().then(function () { face.classList.add("on"); }).catch(function () {});
      quiet = setTimeout(rest, Math.min(9000, 1200 + text.length * 45));
    }
    function rest() { clearTimeout(quiet); face.classList.remove("on"); if (video) video.pause(); }
    function show(node) { log.insertBefore(node, asks.parentNode === log ? asks : null); log.scrollTop = Math.max(0, node.offsetTop - log.offsetTop - 60); return node; }
    function say(text, me) { history.push({ me: !!me, text: text }); if (!me) talk(text); return show(el("p", { className: me ? "me" : "", textContent: text })); }
    function contact() { log.insertBefore(el("a", { href: base + "contact/", textContent: t.talk }), asks); }
    function chips() {
      asks.replaceChildren.apply(asks, info.faq.map(function (f) {
        var b = el("button", { type: "button", textContent: f.q });
        b.onclick = function () { if (busy) return; b.remove(); say(f.q, true); say(f.a); };
        return b;
      }));
    }
    form.onsubmit = function (e) {
      e.preventDefault();
      var q = input.value.trim(); if (!q || busy) return;
      var before = history.slice(-6); input.value = ""; busy = go.disabled = true;
      say(q, true);
      var dots = show(el("p", { className: "dots" }, [el("i"), el("i"), el("i"), el("span", { className: "sr", textContent: t.wait })]));
      fetch("/api/agent", { method: "POST", headers: { "Content-Type": "application/json" }, credentials: "omit",
        body: JSON.stringify({ page: location.pathname, lang: lang, question: q, history: before }), signal: AbortSignal.timeout ? AbortSignal.timeout(25000) : undefined })
        .then(function (r) { return r.json().catch(function () { return {}; }).then(function (d) { return { s: r.status, a: r.ok && d.answer }; }); })
        .catch(function () { return { s: 0 }; })
        .then(function (r) { dots.remove(); if (r.a) say(r.a); else { say(r.s === 429 ? t.many : t.fail); contact(); } busy = go.disabled = false; });
    };
    function open() {
      box.hidden = false; fab.hidden = true;
      if (!history.length) { chips(); log.append(asks); say(t.hello); log.scrollTop = 0; }
      x.focus({ preventScroll: true });
    }
    function close() { box.hidden = true; fab.hidden = false; rest(); fab.focus({ preventScroll: true }); }
    fab.onclick = open; x.onclick = close;
    box.addEventListener("keydown", function (e) { if (e.key === "Escape") { e.stopPropagation(); close(); } });
    document.body.append(host);
    // the towers have their own guide: stay out of the way while they fill the screen
    var towers = document.querySelector(".hero.district");
    if (towers && window.IntersectionObserver) new IntersectionObserver(function (e) { host.style.display = e[e.length - 1].intersectionRatio > .35 && box.hidden ? "none" : ""; }, { threshold: [0, .35, .36, 1] }).observe(towers);
    window.gaAvatar = { open: open, close: close };
  }

  function init() {
    fetch("/api/agent/info?lang=" + lang + "&path=" + encodeURIComponent(location.pathname), { credentials: "omit" })
      .then(function (r) { if (!r.ok) throw 0; return r.json(); })
      .then(function (d) {
        if (!d.on) return;
        // the cookie banner comes first; it covers the same corner
        (function wait(n) { var c = document.getElementById("cc-banner"); if (c && !c.hidden && n) setTimeout(wait, 500, n - 1); else start(d); })(600);
      })
      .catch(function () {});
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
