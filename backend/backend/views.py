"""
Serve the static design export (frontend/template/) at the site root.

The exported HTML uses {{ ... }} placeholders that support.js renders in the
browser. That syntax collides with Django's template engine, so these files are
returned verbatim as files — never rendered server-side.
"""
from pathlib import Path

from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied, SuspiciousFileOperation
from django.http import FileResponse, Http404
from django.shortcuts import render
from django.utils._os import safe_join
from django.views.decorators.csrf import ensure_csrf_cookie

from console.copy import COPY, copy_for


@ensure_csrf_cookie
def serve_frontend(request, path=""):
    """Map any URL path to a file inside FRONTEND_DIR; '/' -> index.html.

    Decorated with ensure_csrf_cookie so the SPA always receives a csrftoken
    cookie that auth.js can read and echo back as the X-CSRFToken header.
    """
    # The site root is the console landing: English on georgeai.dev, German on
    # georgeai.de (HostLanguageMiddleware picks the language). The marketing
    # export stays reachable at /index.html, /cinematic/, /services/, ...
    if path == "":
        lang = request.GET.get("lang") if settings.DEBUG else None  # local preview: /?lang=de
        t = COPY.get(lang) or copy_for(request)
        return render(request, "console/landing.html", {"t": t})

    if path == "" or path.endswith("/"):
        path += "index.html"

    try:
        full = Path(safe_join(str(settings.FRONTEND_DIR), path))
    except SuspiciousFileOperation:
        raise Http404("Not found")

    if not full.is_file():
        raise Http404("Not found")

    return FileResponse(full.open("rb"))


def auth_js(request):
    """Serve the repo-owned auth bridge (injected into index.html by deploy.sh)."""
    path = settings.ASSETS_DIR / "auth.js"
    if not path.is_file():
        raise Http404("Not found")
    return FileResponse(path.open("rb"), content_type="text/javascript")


# Each MEDIA_ROOT subdir is guarded by its towers model's view permission, so a
# staff account cannot read files it has no model-level permission for.
_MEDIA_PERMS = {
    "avatare": "towers.view_avatar",       # Avatar.image
    "videoclipuri": "towers.view_video",   # Video.file
    "turnuri": "towers.view_document",      # Document.file (upload_path)
}


@staff_member_required
def staff_file(request, path):
    """An uploaded file, for signed-in staff with the matching model permission."""
    prefix = path.strip("/").split("/", 1)[0]
    perm = _MEDIA_PERMS.get(prefix)
    if perm is None:
        raise Http404("Not found")          # unknown subdir: don't confirm it exists
    if not request.user.has_perm(perm):
        raise PermissionDenied
    try:
        full = Path(safe_join(str(settings.MEDIA_ROOT), path))
    except SuspiciousFileOperation:
        raise Http404("Not found")
    if not full.is_file():
        raise Http404("Not found")
    return FileResponse(full.open("rb"), as_attachment=full.suffix.lower() != ".pdf")


def screen_file(request, name):
    """A film for the screens in the rooms. Local preview only; nginx serves /ecrane/ in production."""
    full = Path(settings.MEDIA_ROOT) / "ecrane" / Path(name).name
    if not full.is_file():
        raise Http404("Not found")
    return FileResponse(full.open("rb"))
