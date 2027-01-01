"""The panel: towers, floors, documents, avatars, pages, and a place to try a question."""
import csv

from django import forms
from django.contrib import admin, messages
from django.db.models import Count, Q
from django.http import HttpResponse
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.html import format_html

from . import knowledge
from . import video as films
from .answer import KNOWN, LANGS, Unavailable, ask
from .models import Avatar, Document, Faq, Floor, Lead, LeadSettings, LeadText, Page, Tower, Usage, Video


def state(doc):
    color = {"ready": "#5db872", "error": "#ff8f73"}.get(doc.status, "#ffc47a")
    return format_html('<b style="color:{}">{}</b> {}', color, doc.get_status_display(), doc.note)


def _csv_safe(value):
    """Neutralise spreadsheet formula injection: lead fields come from a public,
    unauthenticated form, and the CSV is opened in Excel/LibreOffice. A cell that
    begins with = + - @ (or a tab/CR/LF) can run as a formula, so prefix it with '."""
    value = "" if value is None else str(value)
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value


class FloorInline(admin.TabularInline):
    model = Floor
    extra = 0
    fields = ("number", "title", "summary", "active", "screen", "video", "docs")
    readonly_fields = ("docs",)
    show_change_link = True

    @admin.display(description="documente")
    def docs(self, obj):
        return obj.documents.count() if obj.pk else 0


class DocumentInline(admin.TabularInline):
    """Upload several files at once on a floor."""
    model = Document
    extra = 1
    fields = ("title", "file", "active", "info")
    readonly_fields = ("info",)
    show_change_link = True
    verbose_name_plural = "documente (PDF, Word, text)"

    @admin.display(description="stare")
    def info(self, obj):
        return state(obj) if obj.pk else ""


class IndexesDocuments:
    """Reads a document again when its file, text or title changed."""

    def save_formset(self, request, form, formset, change):
        super().save_formset(request, form, formset, change)
        if formset.model is Document:
            for f in formset.forms:
                if f.instance.pk and f.has_changed() and f not in formset.deleted_forms:
                    read(request, f.instance)


def read(request, doc):
    knowledge.index(doc)
    if doc.status == Document.Status.ERROR:
        messages.error(request, f"{doc.title}: {doc.note}")
    else:
        messages.success(request, f"{doc.title}: {doc.chunks.count()} pasaje, gata de folosit. {doc.note}")


@admin.register(Tower)
class TowerAdmin(admin.ModelAdmin):
    list_display = ("title", "position", "active", "n_floors", "n_docs", "n_errors", "avatar", "daily_limit")
    list_editable = ("active",)
    list_select_related = ("avatar",)
    inlines = [FloorInline]
    prepopulated_fields = {"slug": ("title",)}

    def get_prepopulated_fields(self, request, obj=None):
        return {} if obj else self.prepopulated_fields

    def get_readonly_fields(self, request, obj=None):
        return ("slug",) if obj else ()

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _f=Count("floors", distinct=True), _d=Count("documents", distinct=True), _e=Count("documents", filter=Q(documents__status="error"), distinct=True))

    @admin.display(description="etaje")
    def n_floors(self, obj):
        return obj._f

    @admin.display(description="documente")
    def n_docs(self, obj):
        return format_html('<a href="{}?tower__id__exact={}">{}</a>', reverse("admin:towers_document_changelist"), obj.pk, obj._d)

    @admin.display(description="cu probleme")
    def n_errors(self, obj):
        return obj._e or ""

    def get_urls(self):
        return [path("intreaba/", self.admin_site.admin_view(self.try_view), name="towers_try"), *super().get_urls()]

    def try_view(self, request):
        form = TryForm(request.POST or None)
        ctx = {**self.admin_site.each_context(request), "title": "Întreabă avatarul", "form": form, "opts": self.model._meta}
        if request.method == "POST" and form.is_valid():
            d = form.cleaned_data
            tower, floor = d["place"]
            ctx["hits"] = [(round(s * 100), c, s >= KNOWN) for s, c in knowledge.search(d["question"], tower, floor)]
            ctx["known"] = bool(ctx["hits"]) and ctx["hits"][0][2]
            try:
                ctx["answer"], _ = ask(d["question"], tower, floor, d["lang"], record=False)
            except Unavailable as exc:
                ctx["problem"] = str(exc)
        return TemplateResponse(request, "admin/towers/tower/try.html", ctx)


class TryForm(forms.Form):
    place = forms.ChoiceField(label="Unde")
    lang = forms.ChoiceField(label="Limba paginii", choices=[(k, v) for k, v in (("de", "germană"), ("en", "engleză"), ("ro", "română"), ("fr", "franceză"), ("ar", "arabă")) if k in LANGS])
    question = forms.CharField(label="Întrebarea unui client", max_length=300, widget=forms.TextInput(attrs={"size": 70, "autofocus": True}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["place"].choices = [
            (str(t), [(f"{t.pk}-0", f"{t}: tot turnul"), *[(f"{t.pk}-{f.pk}", f"{f.number}. {f.title}") for f in t.floors.all()]])
            for t in Tower.objects.prefetch_related("floors")]

    def clean_place(self):
        t, f = self.cleaned_data["place"].split("-")
        return Tower.objects.get(pk=t), Floor.objects.filter(pk=f).first()


@admin.register(Floor)
class FloorAdmin(IndexesDocuments, admin.ModelAdmin):
    list_display = ("title", "tower", "number", "active", "screen", "video", "n_docs")
    list_editable = ("screen", "video")
    list_filter = ("tower", "screen")
    search_fields = ("title", "summary")
    list_select_related = ("tower", "video")
    inlines = [DocumentInline]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_d=Count("documents"))

    @admin.display(description="documente", ordering="_d")
    def n_docs(self, obj):
        return obj._d


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "place", "active", "info", "pages", "updated_at")
    list_filter = ("status", "active", "tower")
    list_editable = ("active",)
    search_fields = ("title", "body", "chunks__text")
    list_select_related = ("tower", "floor__tower")
    fields = ("tower", "floor", "title", "file", "body", "active", "info", "passages")
    readonly_fields = ("info", "passages")
    actions = ["read_again"]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change or {"file", "body", "title"} & set(form.changed_data):
            read(request, obj)

    @admin.action(description="Citește din nou documentele alese")
    def read_again(self, request, queryset):
        for doc in queryset:
            read(request, doc)

    @admin.display(description="unde", ordering="tower__position")
    def place(self, obj):
        return obj.floor or obj.tower or "toate turnurile"

    @admin.display(description="stare", ordering="status")
    def info(self, obj):
        return state(obj) if obj.pk else ""

    @admin.display(description="ce a citit")
    def passages(self, obj):
        from django.utils.html import format_html_join

        return format_html_join("", '<p style="max-width:70ch;margin:0 0 .8em"><b>p. {}</b> {}</p>', ((c.page, c.text) for c in obj.chunks.all()[:40])) if obj.pk else ""


@admin.register(Avatar)
class AvatarAdmin(admin.ModelAdmin):
    list_display = ("name", "role", "voice_id")


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ("path", "title", "tower", "floor", "avatar", "active")
    list_editable = ("active",)
    list_filter = ("tower", "active")
    search_fields = ("path", "title")
    list_select_related = ("tower", "floor__tower", "avatar")


@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    list_display = ("title", "still", "info", "rooms", "created_at")
    fields = ("title", "file", "info", "still", "rooms")
    readonly_fields = ("info", "still", "rooms")
    actions = ["again"]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if "file" in form.changed_data:
            films.convert_later(obj)
            messages.info(request, "Videoclipul se pregătește pentru site. Durează de obicei câteva minute; reîncărcați lista pentru a vedea starea.")

    def delete_model(self, request, obj):
        films.remove(obj)
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        for v in queryset:
            films.remove(v)
        super().delete_queryset(request, queryset)

    @admin.action(description="Pregătește din nou videoclipurile alese")
    def again(self, request, queryset):
        for v in queryset:
            films.convert_later(v)

    @admin.display(description="stare", ordering="status")
    def info(self, obj):
        return state(obj) if obj.pk else ""

    @admin.display(description="imagine")
    def still(self, obj):
        return format_html('<a href="/ecrane/{0}.mp4" target="_blank"><img src="/ecrane/{0}.jpg" alt="Deschide videoclipul" style="height:72px;border-radius:6px"></a>', obj.web) if obj.web else ""

    @admin.display(description="unde rulează")
    def rooms(self, obj):
        return ", ".join(str(f) for f in obj.floors.select_related("tower")) or "nicăieri: alegeți-l la un etaj" if obj.pk else ""


@admin.register(Faq)
class FaqAdmin(admin.ModelAdmin):
    list_display = ("question", "lang", "where", "position", "active")
    list_editable = ("active",)
    list_filter = ("lang", "tower", "active")
    search_fields = ("question", "answer")
    list_select_related = ("tower", "floor__tower")
    fields = ("tower", "floor", "lang", "question", "answer", "position", "active")

    @admin.display(description="unde")
    def where(self, obj):
        return obj.floor or obj.tower or "toate paginile"


@admin.register(Usage)
class UsageAdmin(admin.ModelAdmin):
    list_display = ("created_at", "tower", "floor", "lang", "ok", "known", "tokens_in", "tokens_out")
    list_filter = ("tower", "lang", "ok", "known", "created_at")
    date_hierarchy = "created_at"
    list_select_related = ("tower", "floor__tower")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(LeadSettings)
class LeadSettingsAdmin(admin.ModelAdmin):
    """The single global on/off switch for the lead-capture flow. One row only."""
    list_display = ("__str__", "enabled")
    list_editable = ("enabled",)

    def has_add_permission(self, request):
        return not LeadSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        LeadSettings.load()     # make sure the single row exists so it can be edited
        return super().changelist_view(request, extra_context)


@admin.register(LeadText)
class LeadTextAdmin(admin.ModelAdmin):
    """The lead-form texts, one row per language. Any field left blank falls back
    to the built-in default (towers/leads.py DEFAULTS)."""
    list_display = ("__str__", "title", "invite", "submit")
    fields = ("lang", "invite", "title", ("name", "email", "phone", "message"), "consent", "submit", "success", "error")


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ("created_at", "name", "email", "phone", "status", "tower", "floor", "lang", "email_status", "n8n_status")
    list_display_links = ("created_at", "name")
    list_editable = ("status",)
    list_filter = ("status", "lang", "tower", "email_status", "n8n_status", "created_at")
    date_hierarchy = "created_at"
    search_fields = ("name", "email", "phone", "message")
    list_select_related = ("tower", "floor__tower")
    readonly_fields = ("created_at", "name", "email", "phone", "message", "lang", "tower", "floor", "room", "level",
                       "source", "consent", "consent_at", "consent_text", "email_status", "email_note", "n8n_status", "n8n_note")
    fields = ("created_at", "status", ("name", "email", "phone"), "message", "lang", ("tower", "floor", "room", "level"),
              "source", ("consent", "consent_at"), "consent_text", ("email_status", "email_note"), ("n8n_status", "n8n_note"), "admin_note")
    actions = ["export_csv"]

    def has_add_permission(self, request):
        return False        # leads only arrive through the public endpoint

    @admin.action(description="Exportă contactele alese ca CSV")
    def export_csv(self, request, queryset):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="contacte.csv"'
        writer = csv.writer(response)
        writer.writerow(["primit", "nume", "email", "telefon", "mesaj", "limbă", "turn", "etaj", "nivel",
                         "sursă", "consimțământ", "consimțământ la", "stare", "email", "n8n", "notiță"])
        for lead in queryset.select_related("tower", "floor__tower"):
            writer.writerow([_csv_safe(v) for v in (
                lead.created_at.strftime("%Y-%m-%d %H:%M"), lead.name, lead.email, lead.phone, lead.message, lead.lang,
                lead.tower.title if lead.tower else "", lead.floor.title if lead.floor else "", lead.level, lead.source,
                "da" if lead.consent else "nu", lead.consent_at.strftime("%Y-%m-%d %H:%M") if lead.consent_at else "",
                lead.get_status_display(), lead.get_email_status_display(), lead.get_n8n_status_display(), lead.admin_note,
            )])
        return response
