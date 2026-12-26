"""Documents -> passages -> search by meaning. Everything runs on this server.

The embedding model understands the five site languages, so a Romanian question
finds a passage in a German PDF. Vectors are compared in Python: a floor has at
most a few thousand passages, which takes milliseconds.
"""
import logging
import re
import threading
import zipfile
from xml.etree import ElementTree

import numpy as np
from django.conf import settings
from django.db import transaction
from django.db.models import Q

from .models import Chunk, Document, Faq

log = logging.getLogger(__name__)
MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
SIZE = 420          # characters per passage; the model reads about 128 tokens
_model, _lock = None, threading.Lock()


class Unreadable(Exception):
    """Shown to the editor as is."""


def embed(texts):
    global _model
    with _lock:
        if _model is None:
            from fastembed import TextEmbedding

            _model = TextEmbedding(MODEL, cache_dir=settings.EMBEDDING_CACHE, threads=2)
    v = np.array(list(_model.embed(list(texts))), dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def read_pages(doc):
    """[(page number, text), ...]"""
    if doc.body.strip():
        return [(1, doc.body)]
    ext = doc.file.name.rsplit(".", 1)[-1].lower()
    with doc.file.open("rb") as f:
        if ext == "pdf":
            from pypdf import PdfReader
            from pypdf.errors import PyPdfError

            try:
                pdf = PdfReader(f)
                if pdf.is_encrypted and not pdf.decrypt(""):
                    raise Unreadable("PDF-ul este protejat cu parolă.")
                pages = [(i, p.extract_text() or "") for i, p in enumerate(pdf.pages, 1)]
            except PyPdfError as exc:
                raise Unreadable("PDF-ul este deteriorat și nu poate fi citit.") from exc
        elif ext == "docx":
            try:
                root = ElementTree.fromstring(zipfile.ZipFile(f).read("word/document.xml"))
            except (zipfile.BadZipFile, KeyError, ElementTree.ParseError) as exc:
                raise Unreadable("Fișierul Word este deteriorat și nu poate fi citit.") from exc
            w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            pages = [(1, "\n".join("".join(t.text or "" for t in p.iter(w + "t")) for p in root.iter(w + "p")))]
        else:
            pages = [(1, f.read().decode("utf-8", "replace"))]
    if sum(len(t.strip()) for _, t in pages) < 40:
        raise Unreadable("Nu am găsit text. Dacă este un document scanat, are nevoie întâi de recunoașterea textului (OCR).")
    return pages


def split(text):
    """Passages of about SIZE characters, cut at line or sentence ends, one sentence of overlap."""
    text = re.sub(r"[ \t\xa0]+", " ", text.replace("\x00", ""))
    parts = [s.strip() for line in text.splitlines() for s in re.split(r"(?<=[.!?؟])\s+", line) if s.strip()]
    parts = [p[i:i + SIZE] for p in parts for i in range(0, len(p), SIZE)]
    out, cur = [], []
    for p in parts:
        if cur and sum(map(len, cur)) + len(p) > SIZE:
            out.append(" ".join(cur))
            cur = [cur[-1]] if len(cur[-1]) < SIZE // 3 else []
        cur.append(p)
    return out + ([" ".join(cur)] if cur else [])


def index(doc):
    """(Re)build one document's passages and record the outcome on it."""
    try:
        pages = read_pages(doc)
        found = [(n, t) for n, text in pages for t in split(text)]
        vectors = embed([f"{doc.title}. {t}" for _, t in found])
        with transaction.atomic():
            doc.chunks.all().delete()
            Chunk.objects.bulk_create([Chunk(document=doc, page=n, text=t, vector=v.tobytes()) for (n, t), v in zip(found, vectors)])
        empty = [str(n) for n, t in pages if len(t.strip()) < 20]
        status, note = Document.Status.READY, f"Fără text pe pagina {', '.join(empty[:12])}." if empty and len(pages) > 1 else ""
        count = len(pages)
    except Unreadable as exc:
        doc.chunks.all().delete()
        status, note, count = Document.Status.ERROR, str(exc), 0
    except Exception:
        log.exception("indexing document %s failed", doc.pk)
        doc.chunks.all().delete()
        status, note, count = Document.Status.ERROR, "Documentul nu a putut fi citit. Detalii în jurnalul serverului.", 0
    doc.status, doc.note, doc.pages = status, note, count
    Document.objects.filter(pk=doc.pk).update(status=status, note=note, pages=count)
    # Serving index is best-effort: Postgres is the source of truth, reindex_qdrant repairs drift.
    if settings.QDRANT_URL:
        from . import vectordb
        try:
            if status == Document.Status.READY:
                vectordb.upsert_document(doc)
            else:
                vectordb.delete_document(doc.pk)
        except Exception:
            log.exception("Qdrant sync for document %s failed; run reindex_qdrant to repair", doc.pk)


def search(question, tower, floor=None, limit=8):
    """Best passages for a question: this floor first, then the tower, then everything else.

    All active towers are searched, because visitors ask about anything on any page. Returns [(score, Chunk)], best first.
    """
    if settings.AGENT_BACKEND == "qdrant_n8n" and settings.QDRANT_URL:
        try:
            hits = _search_qdrant(question, tower, floor, limit)
            if hits is not None:
                return hits      # None: the window was crowded by inactive points — defer to local
        except Exception:
            log.exception("Qdrant retrieval failed; falling back to local search")
    return _search_local(question, tower, floor, limit)


def _search_local(question, tower, floor, limit):
    """Rank every active chunk in Postgres with NumPy — the authoritative retrieval."""
    here = Q(document__tower=None) | Q(document__tower__active=True)
    if tower:
        here |= Q(document__tower=tower)
    chunks = list(Chunk.objects.filter(here, document__active=True, document__status=Document.Status.READY)
                  .exclude(document__floor__active=False).select_related("document__floor", "document__tower"))
    if not chunks:
        return []
    m = np.frombuffer(b"".join(bytes(c.vector) for c in chunks), dtype=np.float32).reshape(len(chunks), -1)
    score = m @ embed([question])[0]
    if tower:
        score = score + np.array([.06 if c.document.tower_id == tower.pk else 0 for c in chunks], dtype=np.float32)
    if floor:
        score = score + np.array([.06 if c.document.floor_id == floor.pk else 0 for c in chunks], dtype=np.float32)
    order = np.argsort(-score)
    # "What does this one do?" resembles no passage: the visitor's own floor always sends its three best
    own = [i for i in order if floor and chunks[i].document.floor_id == floor.pk][:3]
    picked = own + [i for i in order if i not in own][:limit - len(own)]
    return [(float(score[i]), chunks[i]) for i in sorted(picked, key=lambda i: -score[i])]


def _passes_filters(chunk, tower):
    """Live equivalent of the SQL `here` + active/status predicate (not the stale Qdrant payload)."""
    d = chunk.document
    if not d.active or d.status != Document.Status.READY:
        return False
    if d.floor_id and not d.floor.active:
        return False
    tw = d.tower
    return tw is None or tw.active or (tower is not None and d.tower_id == tower.pk)


def _search_qdrant(question, tower, floor, limit):
    """Same ranking as the local path, candidates from Qdrant. None → crowded window, defer to local."""
    from . import vectordb
    qvec = embed([question])[0]
    window = limit * 5
    raw = vectordb.query(qvec, window)
    hits = raw + (vectordb.query(qvec, 3, floor_id=floor.pk) if floor else [])   # the own floor's best, even if globally crowded out
    best = {}
    for s, p in hits:
        cid = p.get("chunk_id")
        if cid is not None and (cid not in best or s > best[cid]):
            best[cid] = s
    live = {c.pk: c for c in Chunk.objects.filter(pk__in=list(best)).select_related("document__floor", "document__tower")}
    scored = []
    for cid, s in best.items():
        c = live.get(cid)
        if c is None or not _passes_filters(c, tower):
            continue
        score = s + (.06 if tower and c.document.tower_id == tower.pk else 0) + (.06 if floor and c.document.floor_id == floor.pk else 0)
        scored.append((score, c))
    # A deactivate never purges Qdrant, so a full window with too few servable hits
    # means active passages were crowded past it: let local rank every active chunk.
    if len(scored) < limit and len(raw) >= window:
        return None
    if not scored:
        return []
    scored.sort(key=lambda t: -t[0])
    own = [i for i, (_, c) in enumerate(scored) if floor and c.document.floor_id == floor.pk][:3]
    picked = [scored[i] for i in own] + [scored[i] for i in range(len(scored)) if i not in own][:limit - len(own)]
    return sorted(picked, key=lambda t: -t[0])


def ready(tower, floor, lang):
    """Prepared answers for this place: own floor, then the tower, then common ones."""
    q = Faq.objects.filter(Q(tower=None) | Q(tower=tower) if tower else Q(tower=None) | Q(tower__active=True), active=True, lang=lang).exclude(floor__active=False)
    rank = lambda f: (0 if floor and f.floor_id == floor.pk else 1 if tower and f.tower_id and not f.floor_id else 2 if tower and f.tower_id else 3 if not f.tower_id else 4)
    return sorted(q.select_related("floor"), key=rank)


def nearest_ready(question, tower, floor, lang, at_least=.74):
    """The prepared answer whose question means the same, or None."""
    # a question from another tower or floor means something else there
    faqs = [f for f in ready(tower, floor, lang) if f.vector and (not f.tower_id or (tower and (not f.floor_id or not floor or f.floor_id == floor.pk)))]
    if not faqs:
        return None
    score = np.frombuffer(b"".join(bytes(f.vector) for f in faqs), dtype=np.float32).reshape(len(faqs), -1) @ embed([question])[0]
    best = int(score.argmax())
    return faqs[best] if score[best] >= at_least else None
