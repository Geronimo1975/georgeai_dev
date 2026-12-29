"""POST /api/agent: a visitor's question from the site. Same contract the hero already uses."""
import re

from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .answer import LANGS, Unavailable, ask
from .knowledge import nearest_ready, ready
from .models import Avatar, Floor, Page, Tower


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
    avatar, title = None, ""
    if data.get("page"):
        try:
            tower, floor, avatar, title = place(data["page"])
        except Off:
            return Response({"answer": ""}, status=410)
    else:
        tower = Tower.objects.select_related("avatar").filter(slug=clean(data.get("room"), 40)).first()
        if not tower:
            return Response({"answer": ""}, status=410)
        number = clean(data.get("level"), 3)
        floor = Floor.objects.filter(tower=tower, number=int(number)).first() if number.isdecimal() else None
    try:
        text, _ = ask(question, tower, floor, lang, turns(data.get("history")), avatar, title)
    except Unavailable as exc:
        found = nearest_ready(question, tower, floor, lang) if exc.status in (429, 502, 503) else None
        if found:       # the model is silent, but this question has a prepared answer
            return Response({"answer": found.answer})
        return Response({"answer": ""}, status=exc.status)
    return Response({"answer": text})
