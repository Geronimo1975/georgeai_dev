"""POST /api/agent: a visitor's question from the site. Same contract the hero already uses."""
import re

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.utils import timezone
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .answer import LANGS, Unavailable, ask
from .knowledge import nearest_ready, ready
from .leads import deliver, lead_block, lead_texts, rate_ok, should_offer
from .models import Avatar, Floor, Lead, LeadSettings, Page, Tower


class AgentThrottle(AnonRateThrottle):
    scope = "agent"


class AgentReadThrottle(AnonRateThrottle):
    """Modest per-IP cap on the unauthenticated GET reads (one call per page
    load, so generous) — defence in depth in case no edge limit covers them."""
    scope = "agent_read"


def clean(value, size):
    return re.sub(r"\s+", " ", str(value or "")).strip()[:size]


def turns(raw):
    """The last messages of the chat as alternating user/assistant turns, starting with the user."""
    out = []
    for h in raw[-6:] if isinstance(raw, list) else []:
        text = clean(h.get("text"), 700) if isinstance(h, dict) else ""
        role = "user" if text and h.get("me") else "assistant"
        if not text or (not out and role == "assistant"):
            continue
        if out and out[-1]["role"] == role:
            out[-1]["content"] += "\n" + text
        else:
            out.append({"role": role, "content": text})
    return out[:-1] if out and out[-1]["role"] == "user" else out


class Off(Exception):
    """The avatar is switched off on this page."""


def place(path):
    """(tower, floor, avatar, title) of a site page. A page not in the panel gets the general avatar."""
    path = re.sub(r"index\.html$", "", clean(path, 200))
    path = re.sub(r"^/cinematic/(de|fr|ro|ar)/", "/cinematic/", path)
    page = Page.objects.select_related("tower__avatar", "floor", "avatar").filter(path=path).first()
    if page and (not page.active or (page.tower and not page.tower.active)):
        raise Off
    tower = page.tower if page else None
    return tower, page.floor if page else None, (page and page.avatar) or (tower and tower.avatar) or Avatar.objects.first(), page.title if page else ""


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AgentReadThrottle])
def info(request):
    """What the avatar on a page shows before anyone asks: name, picture, prepared questions."""
    lang = clean(request.query_params.get("lang"), 5)
    if lang not in LANGS:
        lang = "en"
    try:
        tower, floor, avatar, _ = place(request.query_params.get("path"))
    except Off:
        return Response({"on": False})
    faqs, seen = [], set()
    for f in ready(tower, floor, lang):     # with a whole tower: one question per floor
        if not floor and f.tower_id and f.floor_id:
            if f.floor_id in seen or not tower:
                continue
            seen.add(f.floor_id)
        if f.tower_id and not tower:        # general page: only what is meant for all pages
            continue
        faqs.append({"q": f.question, "a": f.answer})
    return Response({"on": True, "name": avatar.name if avatar else "", "faq": faqs[:7]})


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AgentReadThrottle])
def screens(request):
    """Which rooms have a screen and what runs on it: {tower: {floor number: {...}}}."""
    out = {}
    for f in Floor.objects.filter(video__isnull=False, active=True, tower__active=True).exclude(screen="").exclude(video__web="").select_related("tower", "video"):
        out.setdefault(f.tower.slug, {})[f.number] = {"kind": f.screen, "title": f.video.title, "src": f"/ecrane/{f.video.web}.mp4", "poster": f"/ecrane/{f.video.web}.jpg"}
    return Response(out)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AgentThrottle])
def agent(request):
    data = request.data if isinstance(request.data, dict) else {}
    question, lang = clean(data.get("question"), 300), clean(data.get("lang"), 5)
    if not question or lang not in LANGS:
        return Response({"answer": ""}, status=400)
    avatar, title, is_room = None, "", False
    if data.get("page"):
        try:
            tower, floor, avatar, title = place(data["page"])
        except Off:
            return Response({"answer": ""}, status=410)
    else:
        is_room = True      # the tower-room guide: concise sales/lead variant
        tower = Tower.objects.select_related("avatar").filter(slug=clean(data.get("room"), 40)).first()
        if not tower:
            return Response({"answer": ""}, status=410)
        number = clean(data.get("level"), 3)
        floor = Floor.objects.filter(tower=tower, number=int(number)).first() if number.isdecimal() else None
    trace = {}
    try:
        text, _ = ask(question, tower, floor, lang, turns(data.get("history")), avatar, title, room=is_room, trace=trace)
    except Unavailable as exc:
        found = nearest_ready(question, tower, floor, lang) if exc.status in (429, 502, 503) else None
        if found:       # the model is silent, but this question has a prepared answer
            resp = {"answer": found.answer}
            if is_room:     # a canned answer stepped in because we could not answer live
                _room_lead(resp, tower, question, lang, data, cannot=True)
            return Response(resp)
        return Response({"answer": ""}, status=exc.status)
    # Page requests keep EXACTLY the old shape: {"answer": ...} and nothing else.
    if not is_room:
        return Response({"answer": text})
    resp = {"answer": text}
    cannot = trace.get("outcome") in ("deflect", "prepared") or bool(trace.get("offer"))
    _room_lead(resp, tower, question, lang, data, cannot=cannot)
    return Response(resp)


def _room_lead(resp, tower, question, lang, data, cannot):
    """Attach the room response's lead config and, when warranted, offer the form."""
    resp["lead"] = lead_block(tower, lang)
    if should_offer(tower, question, lang, cannot, bool(data.get("lead_offered"))):
        resp["offer_contact"] = True


def _valid_email(value):
    try:
        validate_email(value)
        return True
    except DjangoValidationError:
        return False


_PHONE = re.compile(r"^\+?[0-9][0-9 ()/.\-]{4,30}$")


def _valid_phone(value):
    return bool(_PHONE.match(value)) and sum(ch.isdigit() for ch in value) >= 6


@api_view(["GET", "POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([])      # own per-IP cache throttle (settings.py is off-limits this phase)
def lead(request):
    if request.method == "GET":
        return lead_config(request)
    """A contact-form submission from the tower-room guide.

    JSON: {name?, email?, phone?, message?, consent, lang, room, level?, source?,
    website? (honeypot)}. Saves the lead FIRST, then best-effort email + n8n, and
    always returns a localized confirmation so a delivery failure never loses it.
    """
    data = request.data if isinstance(request.data, dict) else {}
    lang = clean(data.get("lang"), 5)
    if lang not in LANGS:
        return Response({"ok": False, "error": lead_texts("en")["error"]}, status=400)
    texts = lead_texts(lang)

    # Honeypot: a bot filled the hidden field. Pretend it worked, store nothing,
    # and do not even consume the rate budget (a real visitor leaves it empty).
    if clean(data.get("website"), 200):
        return Response({"ok": True, "message": texts["success"]})

    if not rate_ok(request):
        return Response({"ok": False, "error": texts["error"]}, status=429)

    tower = Tower.objects.filter(slug=clean(data.get("room"), 40)).first()
    if not tower:
        return Response({"ok": False, "error": texts["error"]}, status=404)
    if not (LeadSettings.load().enabled and tower.lead_form):
        return Response({"ok": False, "error": texts["error"]}, status=403)

    name = clean(data.get("name"), 120)
    email = clean(data.get("email"), 254)
    phone = clean(data.get("phone"), 40)
    message = clean(data.get("message"), 2000)
    if data.get("consent") is not True:
        return Response({"ok": False, "error": texts["error"]}, status=400)
    if not email and not phone:
        return Response({"ok": False, "error": texts["error"]}, status=400)
    if email and not _valid_email(email):
        return Response({"ok": False, "error": texts["error"]}, status=400)
    if phone and not _valid_phone(phone):
        return Response({"ok": False, "error": texts["error"]}, status=400)

    level = clean(data.get("level"), 4)
    floor = Floor.objects.filter(tower=tower, number=int(level)).first() if level.isdecimal() else None
    obj = Lead.objects.create(
        name=name, email=email, phone=phone, message=message, lang=lang,
        tower=tower, floor=floor, room=tower.slug, level=level,
        source=clean(data.get("source"), 200),
        consent=True, consent_at=timezone.now(),
        consent_text=texts["consent"],   # the text the server serves for this language, never a client-supplied one
    )
    deliver(obj)        # best-effort; failures are recorded on the lead, never raised
    return Response({"ok": True, "message": texts["success"]})


def lead_config(request):
    """GET /api/agent/lead?room=<slug>&lang=<lang>: the lead switch and texts for a tower room.

    Lets the room show the contact form after a suggested-question button, which is
    answered in the browser and never calls POST /api/agent. Read-only, no personal data.
    """
    lang = clean(request.query_params.get("lang"), 5)
    if lang not in LANGS:
        lang = "en"
    tower = Tower.objects.filter(slug=clean(request.query_params.get("room"), 40)).first()
    if not tower or not tower.active:
        return Response({"enabled": False})
    return Response(lead_block(tower, lang))
