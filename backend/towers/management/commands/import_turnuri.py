"""Loads a module/ folder (one folder per tower, one subfolder per floor) into the panel.

    python manage.py import_turnuri <path/to/module>

The source folder is no longer part of the project: agent/module/ was archived.

Safe to repeat: a file already in the panel is left alone. Files and folders that
start with _ or . are skipped.
"""
import json
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand, CommandError

from towers import knowledge
from towers.models import FILE_TYPES, Avatar, Document, Faq, Floor, Page, Tower

# page of the site -> (tower, floor number or None)
PAGES = {
    "/services/ai-chatbot/": ("AI Chatbot", "assistants", 1), "/services/rag/": ("RAG", "assistants", 2),
    "/services/ai-phone-calls/": ("AI Phone Calls", "calls", None), "/services/automation/": ("Automation", "automation", None),
    "/services/api-integration-data-analytics/": ("API Integration & Data Analytics", "automation", 2), "/services/email-marketing/": ("Email Marketing", "automation", None),
    "/services/django/": ("Django", "software", 1), "/services/python-programming/": ("Python Programming", "software", None),
    "/services/saas-projects/": ("SaaS Projects", "software", 2), "/services/micro-erp/": ("Micro ERP", "software", None),
    "/services/crm/": ("CRM", "leads", 3), "/services/lead-generation/": ("Lead Generation", "leads", None),
    "/services/seo-aio-geo/": ("SEO / AIO / GEO", "seo", None), "/services/web-design/": ("Web Design", "seo", None),
    "/services/web-design-optimization/": ("Web Design Optimization", "seo", 3), "/services/ai-consultant/": ("AI Consultant", "assistants", None),
    "/services/": ("Services", None, None), "/pricing/": ("Pricing", None, None), "/blog/": ("Blog", None, None),
    "/blog/first-ai-automations-small-business/": ("First AI automations", "automation", None),
    "/blog/get-cited-by-chatgpt-perplexity-ai-overviews/": ("Get cited by AI", "seo", None),
    "/cinematic/": ("Home", None, None), "/cinematic/about/": ("About", None, None), "/cinematic/services/": ("Services", None, None),
    "/cinematic/work/": ("Work", None, None), "/cinematic/pricing/": ("Pricing", None, None), "/cinematic/contact/": ("Contact", None, None),
    "/cinematic/assistant/": ("Assistant", "assistants", None), "/cinematic/n8n/": ("n8n", "automation", 1),
    "/cinematic/configurator/": ("Configurator", "software", None), "/cinematic/legal/": ("Legal", None, None), "/cinematic/account/": ("Account", None, None),
}


class Command(BaseCommand):
    help = "Import towers, floors and documents from folders"

    def add_arguments(self, parser):
        parser.add_argument("folder", type=Path)

    def handle(self, folder, **options):
        if not folder.is_dir():
            raise CommandError(f"{folder} nu există")
        avatar, _ = Avatar.objects.get_or_create(name="Daphne", defaults={"role": "Ghidul din turnuri", "voice_id": "812d4eea4a8442a382dcaf2dbaddbd93"})
        self.added = 0
        ok = lambda p: not p.name.startswith(("_", "."))
        for d in sorted(p for p in folder.iterdir() if p.is_dir() and ok(p)):
            cfg = json.loads((d / "modul.json").read_text(encoding="utf-8"))
            if cfg["id"] == "_comun":
                for f in sorted(p for p in d.rglob("*") if p.is_file() and ok(p)):
                    self.add(f)
                continue
            tower, _ = Tower.objects.get_or_create(slug=cfg["id"], defaults={
                "title": cfg["nume"], "summary": cfg.get("kurz", ""), "position": int(d.name[:2]), "active": cfg["activ"], "daily_limit": cfg["limita_pe_zi"], "avatar": avatar})
            for f in sorted(p for p in d.iterdir() if p.is_file() and ok(p)):
                self.add(f, tower)
            for e in sorted(p for p in d.iterdir() if p.is_dir() and ok(p)):
                info = json.loads((e / "etage.json").read_text(encoding="utf-8"))
                floor, _ = Floor.objects.get_or_create(tower=tower, number=info["nummer"], defaults={"title": info["titel"], "summary": info["kurz"], "slug": e.name.split("-", 1)[1]})
                for f in sorted(p for p in e.rglob("*") if p.is_file() and ok(p)):
                    self.add(f, tower, floor)
        for path, (title, slug, number) in PAGES.items():
            tower = Tower.objects.filter(slug=slug).first()
            if tower or not slug:
                Page.objects.get_or_create(path=path, defaults={"title": title, "tower": tower, "floor": tower.floors.filter(number=number).first() if number else None})
        faq = folder / "faq.json"
        if faq.is_file() and not Faq.objects.exists():
            floors = {(f.tower.slug, f.number): f for f in Floor.objects.select_related("tower")}
            for i, row in enumerate(json.loads(faq.read_text(encoding="utf-8")), 1):
                Faq.objects.create(floor=floors.get((row.get("turn"), row.get("etaj"))), lang=row["limba"], question=row["q"], answer=row["a"], position=i)
        self.stdout.write(f"{Faq.objects.count()} răspunsuri pregătite")
        self.stdout.write(f"{Tower.objects.count()} turnuri, {Floor.objects.count()} etaje, {Document.objects.count()} documente ({self.added} noi), {Page.objects.count()} pagini")

    def add(self, path, tower=None, floor=None):
        if path.suffix.lower().lstrip(".") not in FILE_TYPES:
            return
        doc = Document(tower=tower, floor=floor)
        name = doc._meta.get_field("file").upload_to(doc, path.name)
        if Document.objects.filter(file=name).exists():
            return
        kind = path.stem.split("-", 1)[1] if path.stem[:1].isdigit() else path.stem
        doc.title = f"{floor.title}: {'Fragen und Antworten' if 'fragen' in kind else 'Leistung'}" if floor and kind in ("leistung", "fragen-und-antworten") else kind.replace("-", " ").capitalize()
        with path.open("rb") as f:
            doc.file.save(path.name, File(f), save=True)
        knowledge.index(doc)
        self.added += 1
        if doc.status == Document.Status.ERROR:
            self.stderr.write(f"{path}: {doc.note}")
