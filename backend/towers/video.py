"""Turns an uploaded film into what every browser plays: MP4 (H.264), at most 1280 px, plus a still."""
import logging
import secrets
import subprocess
import sys
import threading
from pathlib import Path

from django.conf import settings

from .models import Video

log = logging.getLogger(__name__)


def folder():
    """The only part of the uploads nginx may serve (/ecrane/)."""
    d = Path(settings.MEDIA_ROOT) / "ecrane"
    d.mkdir(parents=True, exist_ok=True)
    return d


def remove(video):
    for ext in (".mp4", ".jpg"):
        if video.web:
            (folder() / (video.web + ext)).unlink(missing_ok=True)


def convert(video):
    import imageio_ffmpeg

    out, name = folder(), f"{video.pk}-{secrets.token_hex(4)}"
    run = lambda *a: subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-nostdin", *map(str, a)], capture_output=True, text=True, timeout=3600, check=True)
    size = "scale=w='min(1280,iw)':h='min(1280,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2"
    old = Video(pk=video.pk, web=video.web)
    try:
        run("-i", video.file.path, "-map", "0:v:0", "-map", "0:a:0?", "-map_metadata", "-1", "-vf", size + ",format=yuv420p", "-fpsmax", "30", "-threads", "3",
            "-c:v", "libx264", "-preset", "medium", "-crf", "25", "-maxrate", "2500k", "-bufsize", "5000k", "-c:a", "aac", "-b:a", "128k", "-ac", "2", "-movflags", "+faststart", out / f"{name}.mp4")
        run("-i", out / f"{name}.mp4", "-vf", "thumbnail=60", "-frames:v", "1", "-q:v", "4", out / f"{name}.jpg")
        values = {"status": Video.Status.READY, "note": f"{(out / f'{name}.mp4').stat().st_size / 1e6:.1f} MB pe site", "web": name}
    except Exception as exc:
        log.error("video %s: %s", video.pk, getattr(exc, "stderr", "") or exc)
        remove(Video(web=name))
        values = {"status": Video.Status.ERROR, "note": "Fișierul nu a putut fi citit ca videoclip."}
    # the film may have been replaced or deleted meanwhile
    if Video.objects.filter(pk=video.pk, file=video.file.name).update(**values) and values["status"] == Video.Status.READY:
        remove(old)
    elif values["status"] == Video.Status.READY:
        remove(Video(web=name))


def convert_later(video):
    """In its own process, so the panel answers at once and a long film cannot hold a web worker."""
    Video.objects.filter(pk=video.pk).update(status=Video.Status.NEW, note="")
    p = subprocess.Popen([sys.executable, str(settings.BASE_DIR / "manage.py"), "convert_video", str(video.pk)], stdin=subprocess.DEVNULL)
    threading.Thread(target=p.wait, daemon=True).start()
