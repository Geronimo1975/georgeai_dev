"""The tower agent's lead-capture layer: texts, interest detection and delivery.

Only the tower-room guide uses this; the page/widget agent is untouched. The
notification config (recipient, n8n webhook, secret) is read from ``os.environ``
at call time — NOT from settings.py, which this phase must not edit. Django's
settings already load backend/.env into os.environ (environ.Env.read_env), and in
production the container gets the same variables from deploy/backend.env, so both
environments resolve the same way. Secrets are never logged; delivery failures are
logged with the lead id and the exception type only, never personal data.
"""
import logging
import os
import re

from django.conf import settings
from django.core.cache import cache
from django.core.mail import get_connection, send_mail

from .answer import LANGS, language
from .models import Lead, LeadSettings, LeadText, LEAD_TEXT_KEYS

log = logging.getLogger(__name__)

# Sensible defaults, used whenever a LeadText field is blank. Keys match
# LEAD_TEXT_KEYS and are the exact keys the frontend/API response carries.
DEFAULTS = {
    "de": {
        "invite": "Möchten Sie, dass George sich persönlich bei Ihnen meldet?",
        "title": "Kontakt aufnehmen",
        "name": "Name",
        "email": "E-Mail",
        "phone": "Telefon",
        "message": "Ihre Nachricht (optional)",
        "consent": "Ich bin damit einverstanden, dass meine Angaben gespeichert und verarbeitet werden, damit George mich kontaktieren kann.",
        "submit": "Senden",
        "success": "Vielen Dank! George meldet sich in Kürze bei Ihnen.",
        "error": "Das hat leider nicht geklappt. Bitte prüfen Sie Ihre Angaben und versuchen Sie es erneut.",
    },
    "en": {
        "invite": "Would you like George to get in touch with you personally?",
        "title": "Get in touch",
        "name": "Name",
        "email": "Email",
        "phone": "Phone",
        "message": "Your message (optional)",
        "consent": "I agree that my details may be stored and processed so that George can contact me.",
        "submit": "Send",
        "success": "Thank you! George will get back to you shortly.",
        "error": "Something went wrong. Please check your details and try again.",
    },
    "fr": {
        "invite": "Souhaitez-vous que George vous contacte personnellement ?",
        "title": "Prendre contact",
        "name": "Nom",
        "email": "E-mail",
        "phone": "Téléphone",
        "message": "Votre message (facultatif)",
        "consent": "J'accepte que mes données soient enregistrées et traitées afin que George puisse me contacter.",
        "submit": "Envoyer",
        "success": "Merci ! George vous recontactera très bientôt.",
        "error": "Une erreur est survenue. Veuillez vérifier vos informations et réessayer.",
    },
    "ro": {
        "invite": "Doriți ca George să vă contacteze personal?",
        "title": "Luați legătura",
        "name": "Nume",
        "email": "E-mail",
        "phone": "Telefon",
        "message": "Mesajul dumneavoastră (opțional)",
        "consent": "Sunt de acord ca datele mele să fie stocate și prelucrate pentru ca George să mă poată contacta.",
        "submit": "Trimite",
        "success": "Vă mulțumim! George vă va contacta în curând.",
        "error": "A apărut o eroare. Vă rugăm să verificați datele și să încercați din nou.",
    },
    "ar": {
        "invite": "هل ترغب في أن يتواصل معك جورج شخصيًا؟",
        "title": "تواصل معنا",
        "name": "الاسم",
        "email": "البريد الإلكتروني",
        "phone": "الهاتف",
        "message": "رسالتك (اختياري)",
        "consent": "أوافق على تخزين بياناتي ومعالجتها حتى يتمكن جورج من التواصل معي.",
        "submit": "إرسال",
        "success": "شكرًا لك! سيتواصل معك جورج قريبًا.",
        "error": "حدث خطأ ما. يرجى التحقق من بياناتك والمحاولة مرة أخرى.",
    },
}


def lead_texts(lang):
    """The lead-form texts for a language: panel overrides layered over DEFAULTS."""
    lang = lang if lang in DEFAULTS else "en"
    out = dict(DEFAULTS[lang])
    row = LeadText.objects.filter(lang=lang).first()
    if row:
        for key in LEAD_TEXT_KEYS:
            value = (getattr(row, key, "") or "").strip()
            if value:
                out[key] = value
    return out


def lead_block(tower, lang, already_offered=False):
    """The ``lead`` object for a room response: the enabled flag plus, when on, the
    texts. ``enabled`` is the static capability (global switch AND this tower's
    switch); the once-per-conversation rule lives on ``offer_contact`` instead."""
    enabled = LeadSettings.load().enabled and bool(tower and tower.lead_form)
    block = {"enabled": enabled}
    if enabled:
        block.update(lead_texts(lang))
    return block


def should_offer(tower, question, lang, cannot_answer, already_offered):
    """Whether to set ``offer_contact``: the flow is on for this tower, the client
    has not already shown/declined the form, and either the visitor shows buying
    interest or the agent could not really answer."""
    if already_offered:
        return False
    if not (LeadSettings.load().enabled and bool(tower and tower.lead_form)):
        return False
    return bool(cannot_answer) or wants_contact(question, lang)


# --------------------------------------------------------------------------
# Interest detection — deterministic, multilingual, no LLM. Curated keyword and
# phrase lists per language: cost/price/offer, timing/duration/when-to-start,
# how-to-start/order/book-a-call, and wanting to be contacted.
# --------------------------------------------------------------------------
INTEREST_WORDS = {
    "de": ["kosten", "kostet", "preis", "preise", "preislich", "angebot", "angebote", "teuer", "pauschale",
           "budget", "tarif", "rabatt", "wie lange", "dauer", "dauert", "wann", "frist", "lieferzeit",
           "liefern", "starten", "loslegen", "beginnen", "beginn", "bestellen", "buchen", "termin",
           "anfrage", "beauftragen", "gespräch", "kontakt", "kontaktieren", "melden", "erreichen",
           "anrufen", "zurückrufen", "rückruf"],
    "en": ["cost", "costs", "price", "pricing", "quote", "how much", "fee", "fees", "charge", "rate",
           "rates", "budget", "how long", "duration", "timeline", "deadline", "delivery", "turnaround",
           "when", "start", "started", "begin", "order", "book", "booking", "sign up", "schedule",
           "call", "appointment", "hire", "proceed", "next step", "contact", "reach", "get in touch",
           "talk to", "speak", "email me", "call me"],
    "fr": ["prix", "coût", "coûte", "coute", "combien", "tarif", "tarifs", "devis", "budget", "délai",
           "delai", "durée", "duree", "combien de temps", "quand", "commencer", "démarrer", "demarrer",
           "commander", "réserver", "reserver", "rendez-vous", "rendez vous", "appel", "contacter",
           "joindre", "rappeler", "parler", "prendre contact"],
    "ro": ["preț", "pret", "prețul", "pretul", "cost", "costă", "costa", "cât", "cat", "tarif", "ofertă",
           "oferta", "buget", "reducere", "cât durează", "cat dureaza", "durată", "durata", "termen",
           "când", "cand", "începe", "incepe", "livrare", "comand", "comanda", "rezerv", "programare",
           "întâlnire", "intalnire", "apel", "contract", "contact", "contacta", "sună", "suna", "scrie",
           "vorbi", "legătura", "legatura"],
}
INTEREST_SUB = {   # Arabic: substring match (no Latin word boundaries)
    "ar": ["سعر", "تكلفة", "كم", "عرض", "ميزانية", "مدة", "متى", "كم من الوقت", "مهلة", "تسليم", "ابدأ",
           "بدء", "حجز", "طلب", "موعد", "اتصال", "تواصل", "اتصل", "راسلني"],
}
_INTEREST_RE = {lang: re.compile(r"\b(" + "|".join(re.escape(w) for w in words) + r")\b", re.IGNORECASE)
                for lang, words in INTEREST_WORDS.items()}


def wants_contact(text, lang):
    """True when the visitor's text signals buying interest in any of the five languages."""
    text = text or ""
    if "€" in text:
        return True
    # check the page language, the detected language, and English as a lingua franca
    checked = {lang if lang in LANGS else "en", language(text, lang if lang in LANGS else "en"), "en"}
    low = text.lower()
    for one in checked:
        pattern = _INTEREST_RE.get(one)
        if pattern and pattern.search(low):
            return True
        for sub in INTEREST_SUB.get(one, ()):
            if sub in text:
                return True
    return False


# --------------------------------------------------------------------------
# Per-IP throttle — a small fixed-window counter in the Django cache. DRF rates
# live in settings.py, which this phase must not touch, so we do it by hand.
# --------------------------------------------------------------------------
def _int_env(key, default):
    try:
        return int((os.environ.get(key) or "").strip())
    except (TypeError, ValueError):
        return default


def rate_ok(request):
    """At most LEAD_RATE_PER_HOUR submissions per client IP per rolling hour."""
    limit = _int_env("LEAD_RATE_PER_HOUR", 5)
    if limit <= 0:
        return True
    ip = request.META.get("REMOTE_ADDR") or "unknown"
    key = f"lead-rate:{ip}"
    cache.add(key, 0, 3600)     # start the window only on the first hit
    try:
        count = cache.incr(key)
    except ValueError:          # the window expired between add and incr
        cache.set(key, 1, 3600)
        count = 1
    return count <= limit


# --------------------------------------------------------------------------
# Delivery — the lead is already saved; email and n8n are best-effort. A channel
# with no config is "skipped"; a channel that errors is "failed"; the lead and the
# visitor's success response are never affected.
# --------------------------------------------------------------------------
def _env(key):
    return (os.environ.get(key) or "").strip()


def _summary(lead):
    """Plain-text summary for the notification email / webhook payload."""
    where = lead.tower.title if lead.tower else lead.room or "—"
    if lead.floor:
        where += f" · {lead.floor.title}"
    elif lead.level:
        where += f" · nivel {lead.level}"
    return "\n".join([
        f"Nume: {lead.name or '—'}",
        f"E-mail: {lead.email or '—'}",
        f"Telefon: {lead.phone or '—'}",
        f"Limbă: {lead.lang or '—'}",
        f"Unde: {where}",
        f"Mesaj: {lead.message or '—'}",
        f"Consimțământ: {'da' if lead.consent else 'nu'} ({lead.consent_text})",
    ])


def _payload(lead):
    return {
        "name": lead.name,
        "email": lead.email,
        "phone": lead.phone,
        "message": lead.message,
        "lang": lead.lang,
        "room": lead.room,
        "level": lead.level,
        "tower": lead.tower.title if lead.tower else "",
        "floor": lead.floor.title if lead.floor else "",
        "source": lead.source,
        "consent": lead.consent,
        "consent_text": lead.consent_text,
        "created_at": lead.created_at.isoformat() if lead.created_at else "",
        "lead_id": lead.pk,
    }


def _email(lead):
    to = _env("LEAD_NOTIFY_EMAIL")
    if not to:
        return Lead.Delivery.SKIPPED, ""
    try:
        send_mail(
            subject=f"Nou contact prin avatar: {lead.tower.title if lead.tower else lead.room}",
            message=_summary(lead),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[to],
            connection=get_connection(timeout=8),
        )
        return Lead.Delivery.SENT, ""
    except Exception as exc:      # pragma: no cover - exercised via mocks
        log.warning("lead %s: email notification failed (%s)", lead.pk, type(exc).__name__)
        return Lead.Delivery.FAILED, type(exc).__name__[:240]


def _n8n(lead):
    url = _env("LEAD_N8N_URL")
    if not url:
        return Lead.Delivery.SKIPPED, ""
    import httpx

    headers = {}
    secret = _env("LEAD_N8N_SECRET")
    if secret:
        headers["X-Lead-Key"] = secret
    try:
        resp = httpx.post(url, json=_payload(lead), headers=headers, timeout=8)
        resp.raise_for_status()
        return Lead.Delivery.SENT, ""
    except Exception as exc:      # pragma: no cover - exercised via mocks
        log.warning("lead %s: n8n notification failed (%s)", lead.pk, type(exc).__name__)
        return Lead.Delivery.FAILED, type(exc).__name__[:240]


def deliver(lead):
    """Notify George by email and n8n, then record each channel's outcome on the lead."""
    email_status, email_note = _email(lead)
    n8n_status, n8n_note = _n8n(lead)
    Lead.objects.filter(pk=lead.pk).update(
        email_status=email_status, email_note=email_note,
        n8n_status=n8n_status, n8n_note=n8n_note)
    lead.email_status, lead.email_note = email_status, email_note
    lead.n8n_status, lead.n8n_note = n8n_status, n8n_note
    return lead
