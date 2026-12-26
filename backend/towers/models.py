"""Towers, floors and what their avatar knows.

Tower -> Floor -> Document (PDF or text) -> Chunk (searchable passage).
A document belongs to a floor, to a whole tower, or to all towers (both empty).
Page says which avatar and which knowledge a page of the site uses.
"""
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils.text import slugify

FILE_TYPES = ["pdf", "docx", "txt", "md"]
MAX_FILE = 25 * 1024 * 1024


class Avatar(models.Model):
    name = models.CharField("nume", max_length=80)
    role = models.CharField("rol", max_length=160, blank=True, help_text="De exemplu: ghid pentru automatizare")
    personality = models.TextField("cum vorbește", blank=True, help_text="Ton și stil. Regulile de siguranță se aplică oricum.")
    voice_id = models.CharField("voce HeyGen (id)", max_length=80, blank=True)
    image = models.ImageField("imagine", upload_to="avatare/", blank=True)

    class Meta:
        verbose_name, verbose_name_plural = "avatar", "avatare"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Tower(models.Model):
    slug = models.SlugField("id pe site", max_length=40, unique=True, help_text="Site-ul îl folosește în adrese, de exemplu automation. Nu îl schimbați după publicare.")
    title = models.CharField("titlu", max_length=120)
    summary = models.CharField("pe scurt", max_length=240, blank=True)
    position = models.PositiveSmallIntegerField("ordine", default=1)
    active = models.BooleanField("pornit", default=True, help_text="Oprit: avatarul nu mai răspunde în acest turn.")
    avatar = models.ForeignKey(Avatar, models.SET_NULL, null=True, blank=True, verbose_name="avatar")
    daily_limit = models.PositiveIntegerField("întrebări pe zi", default=60)

    class Meta:
        verbose_name, verbose_name_plural = "turn", "turnuri"
        ordering = ["position", "id"]

    def __str__(self):
        return self.title

    @property
    def folder(self):
        return f"{self.position:02d}-{self.slug}"


def check_video(f):
    if f.size > 500 * 1024 * 1024:
        raise ValidationError("Videoclipul depășește 500 MB.")


class Video(models.Model):
    """A film for the screens in the rooms. The upload stays private; the site gets a light copy
    (video.py), without the place and device a phone writes into its files."""
    class Status(models.TextChoices):
        NEW = "new", "se pregătește"
        READY = "ready", "gata"
        ERROR = "error", "eroare"

    title = models.CharField("titlu", max_length=120, help_text="Apare pe site, la butonul care deschide videoclipul.")
    file = models.FileField("videoclip", upload_to="videoclipuri/", max_length=300,
                            validators=[FileExtensionValidator(["mp4", "mov", "m4v", "webm", "mkv"]), check_video], help_text="Direct din telefon sau din montaj: mp4, mov, webm, cel mult 500 MB")
    status = models.CharField("stare", max_length=10, choices=Status, default=Status.NEW, editable=False)
    note = models.CharField("observație", max_length=240, blank=True, editable=False)
    web = models.CharField(max_length=120, blank=True, editable=False)      # name inside MEDIA_ROOT/ecrane, without extension
    created_at = models.DateTimeField("încărcat", auto_now_add=True)

    class Meta:
        verbose_name, verbose_name_plural = "videoclip", "videoclipuri"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class Floor(models.Model):
    class Screen(models.TextChoices):
        NONE = "", "fără ecran"
        PROJECTOR = "projector", "proiecție pe ecran"
        TV = "tv", "televizor"

    tower = models.ForeignKey(Tower, models.CASCADE, related_name="floors", verbose_name="turn")
    number = models.PositiveSmallIntegerField("etaj")
    slug = models.SlugField("folder", max_length=80, blank=True)
    title = models.CharField("titlu", max_length=120)
    summary = models.CharField("pe scurt", max_length=240, blank=True)
    active = models.BooleanField("pornit", default=True)
    screen = models.CharField("ecran în cameră", max_length=10, choices=Screen, default=Screen.NONE, blank=True)
    video = models.ForeignKey(Video, models.SET_NULL, null=True, blank=True, related_name="floors", verbose_name="videoclip pe ecran")

    class Meta:
        verbose_name, verbose_name_plural = "etaj", "etaje"
        ordering = ["tower__position", "number"]
        constraints = [models.UniqueConstraint(fields=["tower", "number"], name="one_floor_per_number")]

    def __str__(self):
        return f"{self.tower} · {self.number}. {self.title}"

    def save(self, *args, **kwargs):
        self.slug = self.slug or slugify(self.title)[:80] or "etaj"
        super().save(*args, **kwargs)

    @property
    def folder(self):
        return f"{self.tower.folder}/{self.number}-{self.slug}"


def upload_path(doc, filename):
    """turnuri/01-avatars/2-lip-sync/file.pdf: the folders on disk mirror the panel."""
    place = doc.floor.folder if doc.floor else doc.tower.folder if doc.tower else "00-comun"
    p = Path(filename)
    return f"turnuri/{place}/{slugify(p.stem)[:80] or 'document'}{p.suffix.lower()}"


def check_size(f):
    if f.size > MAX_FILE:
        raise ValidationError("Fișierul depășește 25 MB.")


class Document(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "de citit"
        READY = "ready", "gata"
        ERROR = "error", "eroare"

    tower = models.ForeignKey(Tower, models.CASCADE, null=True, blank=True, related_name="documents", verbose_name="turn",
                              help_text="Gol: valabil în toate turnurile.")
    floor = models.ForeignKey(Floor, models.CASCADE, null=True, blank=True, related_name="documents", verbose_name="etaj",
                              help_text="Gol: valabil în tot turnul.")
    title = models.CharField("titlu", max_length=160, blank=True, help_text="Gol: se folosește numele fișierului.")
    file = models.FileField("fișier", upload_to=upload_path, blank=True, max_length=300,
                            validators=[FileExtensionValidator(FILE_TYPES), check_size], help_text="PDF, Word, .txt sau .md, cel mult 25 MB")
    body = models.TextField("sau text", blank=True, help_text="Scrieți direct aici dacă nu aveți un fișier.")
    active = models.BooleanField("folosit", default=True, help_text="Tot ce e folosit poate fi spus unui vizitator.")
    status = models.CharField("stare", max_length=10, choices=Status, default=Status.NEW, editable=False)
    note = models.CharField("observație", max_length=240, blank=True, editable=False)
    pages = models.PositiveIntegerField("pagini", default=0, editable=False)
    updated_at = models.DateTimeField("modificat", auto_now=True)

    class Meta:
        verbose_name, verbose_name_plural = "document", "documente"
        ordering = ["tower__position", "floor__number", "title"]

    def __str__(self):
        return self.title or "document"

    def clean(self):
        if not self.file and not self.body.strip():
            raise ValidationError("Încărcați un fișier sau scrieți un text.")
        if self.file and self.body.strip():
            raise ValidationError("Alegeți una: fișier sau text.")
        if self.floor and self.tower and self.floor.tower_id != self.tower_id:
            raise ValidationError({"floor": "Etajul este din alt turn."})

    def save(self, *args, **kwargs):
        if self.floor_id:
            self.tower_id = self.floor.tower_id
        self.title = self.title or (Path(self.file.name).stem.replace("-", " ").capitalize() if self.file else "Text")
        super().save(*args, **kwargs)


class Chunk(models.Model):
    """One searchable passage. Rebuilt by knowledge.index(); never edited by hand."""
    document = models.ForeignKey(Document, models.CASCADE, related_name="chunks")
    page = models.PositiveIntegerField(default=1)
    text = models.TextField()
    vector = models.BinaryField()   # float32[384], normalised

    class Meta:
        ordering = ["document_id", "id"]


class Page(models.Model):
    path = models.CharField("adresa paginii", max_length=200, unique=True, help_text="De exemplu /services/crm/. Versiunile în alte limbi (/cinematic/de/about/) folosesc aceeași pagină: /cinematic/about/")
    title = models.CharField("titlu", max_length=160)
    tower = models.ForeignKey(Tower, models.CASCADE, null=True, blank=True, related_name="pages", verbose_name="turn", help_text="Gol: avatarul știe toate turnurile.")
    floor = models.ForeignKey(Floor, models.SET_NULL, null=True, blank=True, verbose_name="etaj", help_text="Gol: avatarul știe tot turnul.")
    avatar = models.ForeignKey(Avatar, models.SET_NULL, null=True, blank=True, verbose_name="avatar", help_text="Gol: avatarul turnului.")
    active = models.BooleanField("avatar pornit", default=True)

    class Meta:
        verbose_name, verbose_name_plural = "pagină", "pagini"
        ordering = ["path"]

    def __str__(self):
        return self.path

    def clean(self):
        if self.floor and self.floor.tower_id != self.tower_id:
            raise ValidationError({"floor": "Etajul este din alt turn."})


class Faq(models.Model):
    """A ready answer: shown as a button, works without the model, costs nothing."""
    LANGS = [("de", "germană"), ("en", "engleză"), ("ro", "română"), ("fr", "franceză"), ("ar", "arabă")]
    tower = models.ForeignKey(Tower, models.CASCADE, null=True, blank=True, related_name="faqs", verbose_name="turn", help_text="Gol: valabil pe toate paginile.")
    floor = models.ForeignKey(Floor, models.CASCADE, null=True, blank=True, related_name="faqs", verbose_name="etaj", help_text="Gol: valabil în tot turnul.")
    lang = models.CharField("limbă", max_length=2, choices=LANGS, default="de")
    question = models.CharField("întrebare", max_length=160)
    answer = models.TextField("răspuns", max_length=900)
    position = models.PositiveSmallIntegerField("ordine", default=1)
    active = models.BooleanField("folosit", default=True)
    vector = models.BinaryField(default=b"")

    class Meta:
        verbose_name, verbose_name_plural = "răspuns pregătit", "răspunsuri pregătite"
        ordering = ["lang", "tower__position", "floor__number", "position", "id"]

    def __str__(self):
        return self.question

    def clean(self):
        if self.floor and self.tower and self.floor.tower_id != self.tower_id:
            raise ValidationError({"floor": "Etajul este din alt turn."})

    def save(self, *args, **kwargs):
        from .knowledge import embed

        if self.floor_id:
            self.tower_id = self.floor.tower_id
        self.vector = embed([self.question])[0].tobytes()
        super().save(*args, **kwargs)


class Usage(models.Model):
    """One row per answered question. The question itself is never stored."""
    created_at = models.DateTimeField("când", auto_now_add=True, db_index=True)
    tower = models.ForeignKey(Tower, models.CASCADE, null=True, verbose_name="turn")
    floor = models.ForeignKey(Floor, models.SET_NULL, null=True, verbose_name="etaj")
    lang = models.CharField("limbă", max_length=5)
    ok = models.BooleanField("răspuns dat", default=True)
    known = models.BooleanField("găsit în documente", default=True)
    tokens_in = models.PositiveIntegerField("tokeni citiți", default=0)
    tokens_out = models.PositiveIntegerField("tokeni scriși", default=0)

    class Meta:
        verbose_name, verbose_name_plural = "întrebare (fără text)", "folosire"
        ordering = ["-created_at"]
