import re
import shutil
import tempfile
import zlib
from types import SimpleNamespace
from unittest import mock

import numpy as np
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.test import TestCase, override_settings
from django.urls import reverse

from . import answer, knowledge
from .answer import Unavailable, ask, language
from .models import Avatar, Document, Faq, Floor, Page, Tower, Usage, Video
from .views import turns

MEDIA = tempfile.mkdtemp()


def fake_embed(texts):
    """Bag of words: no model download in tests."""
    v = np.full((len(texts), 384), 1e-6, dtype=np.float32)
    for i, t in enumerate(texts):
        for w in re.findall(r"\w+", t.lower()):
            v[i, zlib.crc32(w.encode()) % 384] += 1
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def reply(text="Das kostet 690 Euro."):
    return SimpleNamespace(content=[SimpleNamespace(type="text", text=text)], usage=SimpleNamespace(input_tokens=9, output_tokens=5))


@override_settings(MEDIA_ROOT=MEDIA, ANTHROPIC_API_KEY="test", SECURE_SSL_REDIRECT=False)
class Base(TestCase):
    def setUp(self):
        cache.clear()
        p = mock.patch.object(knowledge, "embed", fake_embed)
        p.start()
        self.addCleanup(p.stop)
        self.calls = Tower.objects.create(slug="calls", title="Telefon", position=6)
        self.seo = Tower.objects.create(slug="seo", title="SEO", position=3)
        self.f1 = Floor.objects.create(tower=self.calls, number=1, title="Annahme")
        self.f2 = Floor.objects.create(tower=self.calls, number=2, title="Termine")

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def doc(self, body, **kw):
        d = Document.objects.create(body=body, **kw)
        knowledge.index(d)
        return d


class KnowledgeTests(Base):
    def found(self, q, tower, floor=None):
        return [c.text for _, c in knowledge.search(q, tower, floor)]

    def test_own_tower_comes_first_and_what_is_off_is_skipped(self):
        self.doc("Telefon Paket kostet 690 Euro im Monat, sagt der Turm.", tower=self.calls)
        self.doc("SEO Audit kostet 490 Euro einmalig, sagt der andere Turm.", tower=self.seo)
        self.doc("Umsatzsteuer kostet nichts extra, das gilt für alle.")
        off = self.doc("Geheim kostet nichts und ist ausgeschaltet im Panel.", floor=self.f2)
        self.assertEqual(len(self.found("kostet", self.calls)), 4)
        self.assertIn("490", self.found("SEO Audit kostet", self.calls)[0])      # another tower answers when it fits better
        Tower.objects.filter(pk=self.seo.pk).update(active=False)
        self.assertFalse(any("490" in t for t in self.found("SEO Audit kostet", self.calls)))
        Document.objects.filter(pk=off.pk).update(active=False)
        self.assertFalse(any("Geheim" in t for t in self.found("kostet", self.calls)))
        Document.objects.filter(pk=off.pk).update(active=True)
        Floor.objects.filter(pk=self.f2.pk).update(active=False)
        self.assertFalse(any("Geheim" in t for t in self.found("kostet", self.calls)))

    def test_own_floor_comes_first(self):
        self.doc("Kalender Termin buchen geht automatisch bei Anruf Eins.", floor=self.f1)
        self.doc("Kalender Termin buchen geht automatisch bei Anruf Zwei.", floor=self.f2)
        self.assertIn("Zwei", self.found("Termin buchen", self.calls, self.f2)[0])
        self.assertIn("Eins", self.found("Termin buchen", self.calls, self.f1)[0])

    def test_own_floor_is_always_among_the_passages(self):
        self.doc("Rückruf wird notiert und an das Team gegeben.", floor=self.f1)
        for n in range(4):
            self.doc(f"Kalender Termin buchen geht automatisch, Fassung {n}.", floor=self.f2)
        hits = knowledge.search("Termin buchen", self.calls, self.f1, limit=2)
        self.assertIn(self.f1.pk, [c.document.floor_id for _, c in hits])

    def test_reindexing_replaces_passages(self):
        d = self.doc("Alter Preis 500 Euro, gültig bis zum Jahresende 2026.", tower=self.calls)
        d.body = "Neuer Preis 690 Euro, gültig ab dem Jahresanfang 2027."
        d.save()
        knowledge.index(d)
        self.assertEqual([c.text for c in d.chunks.all()], [d.body])

    def test_unreadable_files_say_why(self):
        for name, data in (("scan.pdf", b"%PDF-1.4 kaputt"), ("brief.docx", b"kein zip"), ("leer.txt", b" ")):
            d = Document(tower=self.calls)
            d.file.save(name, ContentFile(data), save=True)
            knowledge.index(d)
            self.assertEqual((d.status, d.chunks.count()), ("error", 0), name)
            self.assertTrue(d.note)

    def test_files_mirror_the_tower_folders(self):
        d = Document(floor=self.f2)
        d.file.save("Preisliste 2026.txt", ContentFile("Der Preis ist heiß und steht in dieser Liste.".encode()), save=True)
        self.assertEqual(d.file.name, "turnuri/06-calls/2-termine/preisliste-2026.txt")
        self.assertEqual(d.tower, self.calls)

    def test_split_is_bounded(self):
        parts = knowledge.split("Ein kurzer Satz. " * 200 + "x" * 2000)
        self.assertLessEqual(max(map(len, parts)), knowledge.SIZE * 1.4)

    def test_document_needs_exactly_one_source_and_a_matching_floor(self):
        with self.assertRaises(ValidationError):
            Document(tower=self.seo).clean()
        with self.assertRaises(ValidationError):
            Document(tower=self.seo, floor=self.f1, body="Text").clean()


class AgentTests(Base):
    def setUp(self):
        super().setUp()
        self.doc("Das Telefon Paket kostet 690 Euro pro Monat.", tower=self.calls)
        p = mock.patch("anthropic.Anthropic")
        self.create = p.start().return_value.messages.create
        self.create.return_value = reply()
        self.addCleanup(p.stop)

    def post(self, **kw):
        return self.client.post("/api/agent", {"room": "calls", "level": 1, "lang": "de", "question": "Was kostet das Telefon Paket?", **kw}, content_type="application/json")

    def test_answers_from_the_documents_and_stores_no_text(self):
        r = self.post()
        # room responses now also carry a "lead" block (and may add offer_contact);
        # the answer itself is unchanged, so assert on it rather than the whole dict
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["answer"], "Das kostet 690 Euro.")
        self.assertIn("690 Euro pro Monat", self.create.call_args.kwargs["system"])
        u = Usage.objects.get()
        self.assertEqual((u.tower, u.floor, u.ok, u.known, u.tokens_in), (self.calls, self.f1, True, True, 9))

    def test_rejects_bad_input(self):
        self.assertEqual(self.post(question="  ").status_code, 400)
        self.assertEqual(self.post(lang="xx").status_code, 400)
        self.assertEqual(self.post(room="nix").status_code, 410)
        self.create.assert_not_called()

    def test_off_tower_floor_and_daily_limits(self):
        Tower.objects.filter(pk=self.calls.pk).update(daily_limit=1)
        self.assertEqual([self.post().status_code, self.post().status_code], [200, 429])
        Tower.objects.filter(pk=self.calls.pk).update(daily_limit=60)
        with self.settings(AGENT_DAILY_LIMIT=1):
            self.assertEqual(self.post().status_code, 429)
        Floor.objects.filter(pk=self.f1.pk).update(active=False)
        self.assertEqual(self.post().status_code, 410)

    def test_rate_limit_per_visitor(self):
        codes = [self.post().status_code for _ in range(8)]
        self.assertEqual(codes[0], 200)
        self.assertEqual(codes[-1], 429)

    def test_page_picks_its_avatar(self):
        Page.objects.create(path="/services/x/", title="X", tower=self.calls, floor=self.f2, avatar=Avatar.objects.create(name="Mara", personality="Kurz und warm."))
        self.assertEqual(self.post(page="/services/x/").status_code, 200)
        system = self.create.call_args.kwargs["system"]
        self.assertTrue("Mara" in system and "Kurz und warm." in system)
        self.assertEqual(self.post(page="/unbekannt/").status_code, 200)     # general avatar
        self.assertIsNone(Usage.objects.first().tower)
        Page.objects.update(active=False)
        self.assertEqual(self.post(page="/services/x/").status_code, 410)

    def test_info_lists_prepared_questions_and_respects_the_switch(self):
        def get(path, lang="de"):
            return self.client.get("/api/agent/info", {"path": path, "lang": lang}).json()

        Page.objects.create(path="/cinematic/x/", title="X", tower=self.calls)
        Faq.objects.create(question="Allgemein?", answer="A")
        Faq.objects.create(floor=self.f1, question="Eins?", answer="1")
        Faq.objects.create(floor=self.f1, question="Eins b?", answer="1b")
        Faq.objects.create(floor=self.f2, question="Zwei?", answer="2")
        Faq.objects.create(tower=self.seo, question="Fremd?", answer="x")
        self.assertEqual([f["q"] for f in get("/cinematic/de/x/index.html")["faq"]], ["Eins?", "Zwei?", "Allgemein?"])
        self.assertEqual([f["q"] for f in get("/irgendwo/")["faq"]], ["Fremd?", "Allgemein?"][1:])
        self.assertEqual(get("/cinematic/x/", "fr")["faq"], [])
        Tower.objects.filter(pk=self.calls.pk).update(active=False)
        self.assertEqual(get("/cinematic/x/"), {"on": False})

    def test_off_topic_questions_skip_the_model(self):
        # nothing in the documents is about cars: deflect politely, never pay for a model call
        r = self.post(question="Verkaufen Sie gebrauchte Autos aus Italien?")
        self.create.assert_not_called()
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["answer"], answer.DEFLECT["de"])
        u = Usage.objects.get()
        self.assertEqual((u.ok, u.known, u.tokens_in, u.tokens_out), (True, False, 0, 0))
        # the deflection speaks the visitor's language, not the page's
        self.assertEqual(self.post(question="Do you repair bicycles?").json()["answer"], answer.DEFLECT["en"])

    def test_prepared_answer_steps_in_when_the_model_cannot(self):
        import anthropic

        Faq.objects.create(question="Wie lange dauert ein Projekt?", answer="Zwei bis sechs Wochen.")
        # off the documents, but a prepared answer fits: answered for free, the model never runs
        self.assertEqual(self.post(question="wie lange dauert ein projekt").json()["answer"], "Zwei bis sechs Wochen.")
        self.create.assert_not_called()
        # on-topic, the model is down, and a prepared answer matches: the view falls back to it instead of erroring
        Faq.objects.create(question="Was kostet das Telefon Paket?", answer="Das Paket kostet 690 Euro im Monat.")
        self.create.side_effect = anthropic.APIConnectionError(request=None)
        self.assertEqual(self.post().json()["answer"], "Das Paket kostet 690 Euro im Monat.")

    def test_provider_failure_is_clean(self):
        import anthropic

        self.create.side_effect = anthropic.APIConnectionError(request=None)
        r = self.post()
        self.assertEqual((r.status_code, r.json()), (502, {"answer": ""}))
        self.assertFalse(Usage.objects.get().ok)
        with self.settings(ANTHROPIC_API_KEY=""), self.assertRaises(Unavailable):
            ask("Was kostet das Telefon Paket?", self.calls, record=False)   # on-topic, so it reaches the missing-key check

    def test_language_of_the_question(self):
        for q, page, want in (("Can you clone a voice for my ad?", "de", "en"), ("Was kostet ein Audit?", "en", "de"), ("Cât costă un proiect?", "de", "ro"), ("Quelles langues parle l'agent ?", "en", "fr"),
                              ("كم التكلفة؟", "de", "ar"), ("SEO Audit?", "fr", "fr"), ("Preis?", "de", "de"), ("Vindeți și site-uri pentru firme mici?", "en", "ro")):
            self.assertEqual(language(q, page), want, q)

    def test_history_alternates(self):
        h = [{"me": False, "text": "Hallo"}, {"me": True, "text": "a"}, {"me": True, "text": "b"}, {"me": False, "text": "c"}, "x", {"me": True, "text": "d"}]
        self.assertEqual([t["role"] for t in turns(h)], ["user", "assistant"])
        self.assertEqual(turns("x"), [])


class AdminTests(Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(get_user_model().objects.create_superuser(email="a@b.de", password="x"))

    def test_every_page_opens(self):
        self.doc("Das Telefon Paket kostet 690 Euro pro Monat.", floor=self.f1)
        Page.objects.create(path="/p/", title="P", tower=self.calls)
        for m in ("tower", "floor", "document", "page", "avatar", "faq", "usage", "video"):
            self.assertEqual(self.client.get(reverse(f"admin:towers_{m}_changelist")).status_code, 200, m)
        self.assertEqual(self.client.get(reverse("admin:towers_floor_change", args=[self.f1.pk])).status_code, 200)
        self.assertContains(self.client.get(reverse("admin:towers_document_change", args=[Document.objects.get().pk])), "690 Euro")

    def test_upload_is_read_at_once_and_replaced_on_change(self):
        url = reverse("admin:towers_document_add")
        self.client.post(url, {"tower": self.calls.pk, "active": "on", "title": "", "body": "", "file": ContentFile(b"Wir haben sonntags geschlossen, immer schon.", "zeiten.txt")})
        d = Document.objects.get()
        self.assertEqual((d.status, d.title, d.chunks.count()), ("ready", "Zeiten", 1))
        self.client.post(reverse("admin:towers_document_change", args=[d.pk]), {"tower": self.calls.pk, "active": "on", "title": "Zeiten", "body": "", "file": ContentFile(b"Wir haben sonntags von zehn bis zwei offen.", "neu.txt")})
        self.assertIn("offen", d.chunks.get().text)
        self.client.post(url, {"tower": self.calls.pk, "active": "on", "body": "", "file": ContentFile(b"MZ", "virus.exe")})
        self.assertEqual(Document.objects.count(), 1)

    def test_try_a_question_without_credit_still_shows_passages(self):
        self.doc("Das Telefon Paket kostet 690 Euro pro Monat.", floor=self.f1)
        with self.settings(ANTHROPIC_API_KEY=""):
            r = self.client.post(reverse("admin:towers_try"), {"place": f"{self.calls.pk}-{self.f1.pk}", "lang": "de", "question": "Telefon Paket"})
        self.assertContains(r, "690 Euro pro Monat")
        self.assertContains(r, "ANTHROPIC_API_KEY")
        self.assertEqual(Usage.objects.count(), 0)

    def test_film_is_prepared_and_shown_in_its_room(self):
        import subprocess

        import imageio_ffmpeg

        from . import video

        src = f"{MEDIA}/klein.mov"
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=1920x1080:d=1:r=60", "-metadata", "location=+53.2+10.0/", src], check=True)
        with mock.patch.object(video, "convert_later") as later:
            self.client.post(reverse("admin:towers_video_add"), {"title": "Film", "file": ContentFile(open(src, "rb").read(), "IMG 1.mov")})
        v = Video.objects.get()
        later.assert_called_once()
        self.f1.screen, self.f1.video = "projector", v
        self.f1.save()
        self.assertEqual(self.client.get("/api/agent/screens").json(), {})      # not ready yet
        video.convert(v)
        v.refresh_from_db()
        self.assertEqual(v.status, "ready", v.note)
        film = self.client.get("/api/agent/screens").json()["calls"]["1"]
        self.assertEqual((film["kind"], film["title"]), ("projector", "Film"))
        data = b"".join(self.client.get(film["src"]))
        self.assertNotIn(b"+53.2", data)
        self.assertEqual(self.client.get(film["poster"]).status_code, 200)
        self.assertEqual(self.client.get("/ecrane/..%2Fvideoclipuri").status_code, 404)
        old, v.file = v.web, None
        v.file.save("kaputt.mp4", ContentFile(b"kein film"), save=True)
        video.convert(v)
        v.refresh_from_db()
        self.assertEqual((v.status, v.web), ("error", old))                     # the last good film stays

    def test_files_are_for_staff_only(self):
        d = Document(tower=self.calls)
        d.file.save("intern.txt", ContentFile(b"Nur zum Lesen im Panel gedacht, nicht im Netz."), save=True)
        self.assertEqual(self.client.get(d.file.url).status_code, 200)
        self.assertEqual(self.client.get("/admin/fisiere/../settings.py").status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(d.file.url).status_code, 302)
        self.assertEqual(self.client.get(reverse("admin:towers_try")).status_code, 302)


@override_settings(QDRANT_URL=":memory:")
class VectorDBTests(Base):
    """The Qdrant store: an in-memory Qdrant (real semantics, no server)."""

    def setUp(self):
        super().setUp()
        from . import vectordb
        vectordb._client = None
        self.addCleanup(lambda: setattr(vectordb, "_client", None))
        vectordb.ensure_collection()
        self.vectordb = vectordb

    def test_ensure_collection_is_idempotent(self):
        self.vectordb.ensure_collection()      # a second call must not raise
        c = self.vectordb.get_client()
        self.assertTrue(c.collection_exists(self.vectordb.COLLECTION))
        self.assertEqual(c.get_collection(self.vectordb.COLLECTION).config.params.vectors.size, 384)

    def test_upsert_then_query_finds_the_passage(self):
        d = self.doc("Das Telefon Paket kostet 690 Euro pro Monat.", tower=self.calls)
        self.vectordb.upsert_document(d)
        hits = self.vectordb.query(fake_embed(["Telefon Paket"])[0], limit=3)
        self.assertTrue(hits)
        score, payload = hits[0]
        self.assertIn("690 Euro", payload["text"])
        self.assertEqual(payload["doc_id"], d.pk)

    def test_reindex_replaces_points_no_stale(self):
        d = self.doc("Alter Preis 500 Euro im Jahr.", tower=self.calls)
        self.vectordb.upsert_document(d)
        d.body = "Neuer Preis 690 Euro im Monat."
        d.save()
        knowledge.index(d)
        self.vectordb.upsert_document(d)
        texts = [p["text"] for _, p in self.vectordb.query(fake_embed(["Preis"])[0], limit=10) if p["doc_id"] == d.pk]
        self.assertEqual(texts, [c.text for c in d.chunks.all()])
        self.assertNotIn("500 Euro", " ".join(texts))

    def test_delete_document_removes_points(self):
        d = self.doc("Nur zum Testen hier.", tower=self.calls)
        self.vectordb.upsert_document(d)
        self.vectordb.delete_document(d.pk)
        self.assertEqual([p for _, p in self.vectordb.query(fake_embed(["Testen"])[0], limit=10) if p["doc_id"] == d.pk], [])


@override_settings(QDRANT_URL=":memory:")
class IngestionQdrantTests(Base):
    """Dual-write: indexing a document feeds Qdrant; reindex rebuilds it; delete clears it."""

    def setUp(self):
        super().setUp()
        from . import vectordb
        vectordb._client = None
        self.addCleanup(lambda: setattr(vectordb, "_client", None))
        vectordb.ensure_collection()
        self.vectordb = vectordb

    def test_indexing_a_document_also_writes_qdrant(self):
        d = self.doc("Das Telefon Paket kostet 690 Euro pro Monat.", tower=self.calls)
        hits = self.vectordb.query(fake_embed(["Telefon Paket"])[0], limit=3)
        self.assertTrue(any(p["doc_id"] == d.pk for _, p in hits))

    def test_reindex_qdrant_rebuilds_from_postgres(self):
        from django.core.management import call_command

        from .models import Chunk
        self.doc("Erstes Dokument über Telefon Paket.", tower=self.calls)
        self.doc("Zweites Dokument über SEO Audit Preis.", tower=self.seo)
        self.vectordb.get_client().delete_collection(self.vectordb.COLLECTION)
        call_command("reindex_qdrant")
        client = self.vectordb.get_client()
        self.assertEqual(client.count(self.vectordb.COLLECTION, exact=True).count, Chunk.objects.count())
        self.assertTrue(self.vectordb.query(fake_embed(["Telefon Paket"])[0], limit=3))

    def test_deleting_a_document_removes_its_qdrant_points(self):
        d = self.doc("Nur zum Testen hier.", tower=self.calls)
        pk = d.pk
        self.assertTrue(self.vectordb.query(fake_embed(["Testen"])[0], limit=5))
        d.delete()
        self.assertEqual([p for _, p in self.vectordb.query(fake_embed(["Testen"])[0], limit=5) if p["doc_id"] == pk], [])


@override_settings(AGENT_BACKEND="qdrant_n8n", QDRANT_URL=":memory:")
class QdrantSearchTests(Base):
    """Retrieval through Qdrant must match the local path and honour live active flags."""

    def setUp(self):
        super().setUp()
        from . import vectordb
        vectordb._client = None
        self.addCleanup(lambda: setattr(vectordb, "_client", None))
        vectordb.ensure_collection()
        self.vectordb = vectordb
        # dual-write builds the same corpus in Postgres and in-memory Qdrant
        self.d_calls = self.doc("Telefon Paket kostet 690 Euro im Monat, sagt der Turm.", tower=self.calls)
        self.d_seo = self.doc("SEO Audit kostet 490 Euro einmalig, sagt der andere Turm.", tower=self.seo)
        self.d_common = self.doc("Umsatzsteuer kostet nichts extra, das gilt für alle.")
        self.d_f1 = self.doc("Kalender Termin buchen geht automatisch bei Anruf Eins.", floor=self.f1)
        self.d_f2 = self.doc("Kalender Termin buchen geht automatisch bei Anruf Zwei.", floor=self.f2)

    def _texts(self, q, tower, floor=None, limit=8):
        return [c.text for _, c in knowledge.search(q, tower, floor, limit)]

    def test_qdrant_search_matches_local_search(self):
        for q, tower, floor in [("kostet", self.calls, None),
                                ("SEO Audit kostet", self.calls, None),
                                ("Umsatzsteuer", self.seo, None),
                                ("Termin buchen", self.calls, self.f2),
                                ("Termin buchen", self.calls, self.f1)]:
            with mock.patch.object(self.vectordb, "query", wraps=self.vectordb.query) as spy:
                via_qdrant = self._texts(q, tower, floor)
            self.assertTrue(spy.called, f"Qdrant path not used for {q!r}")
            with self.settings(AGENT_BACKEND="local"):
                via_local = self._texts(q, tower, floor)
            # Same passages, best-first. Exact order on tied scores is a sort artifact, not a contract.
            self.assertEqual(sorted(via_qdrant), sorted(via_local), f"different passages for {q!r}, floor={floor}")
            if via_local:
                self.assertEqual(via_qdrant[0], via_local[0], f"different top passage for {q!r}, floor={floor}")

    def test_qdrant_search_respects_active_toggles(self):
        self.assertTrue(any("490" in t for t in self._texts("SEO Audit kostet", self.calls)))
        Tower.objects.filter(pk=self.seo.pk).update(active=False)
        self.assertFalse(any("490" in t for t in self._texts("SEO Audit kostet", self.calls)))
        self.assertTrue(any("Zwei" in t for t in self._texts("Termin buchen", self.calls)))
        Floor.objects.filter(pk=self.f2.pk).update(active=False)
        self.assertFalse(any("Zwei" in t for t in self._texts("Termin buchen", self.calls)))
        Floor.objects.filter(pk=self.f2.pk).update(active=True)
        Document.objects.filter(pk=self.d_f2.pk).update(active=False)
        self.assertFalse(any("Zwei" in t for t in self._texts("Termin buchen", self.calls)))

    def test_qdrant_search_keeps_own_floor_best(self):
        for n in range(4):
            self.doc(f"Kalender Termin buchen geht automatisch, Fassung {n}.", floor=self.f2)
        hits = knowledge.search("Termin buchen", self.calls, self.f1, limit=2)
        self.assertIn(self.f1.pk, [c.document.floor_id for _, c in hits])

    def test_qdrant_unreachable_falls_back_to_local(self):
        with self.settings(AGENT_BACKEND="local"):
            expected = self._texts("kostet", self.calls)

        def boom(*a, **k):
            raise RuntimeError("qdrant down")

        with mock.patch.object(self.vectordb, "query", boom):
            got = self._texts("kostet", self.calls)
        self.assertEqual(got, expected)

    def test_crowded_qdrant_window_falls_back_to_local(self):
        # A deactivate does not purge points from Qdrant, so enough inactive ones
        # can fill the candidate window and hide the active answer past it. Search
        # must still find it (by deferring to the local path that ranks every chunk).
        crowders = [self.doc(f"Telefon Paket Preis Angebot Variante {n} im Angebot.", tower=self.calls) for n in range(10)]
        Document.objects.filter(pk__in=[c.pk for c in crowders]).update(active=False)
        hits = knowledge.search("Telefon Paket Preis Angebot", self.calls, limit=1)
        self.assertTrue(hits)
        self.assertTrue(all(c.document.active for _, c in hits))
        self.assertNotIn("Variante", hits[0][1].text)


@override_settings(AGENT_BACKEND="qdrant_n8n", N8N_AGENT_URL="http://n8n.test/webhook/agent",
                   N8N_AGENT_KEY="k-test", QDRANT_URL=":memory:")
class N8nGenerationTests(Base):
    """With the flag on, generation leaves Django and goes to the n8n webhook."""

    def setUp(self):
        super().setUp()
        from . import vectordb
        vectordb._client = None
        self.addCleanup(lambda: setattr(vectordb, "_client", None))
        vectordb.ensure_collection()
        self.doc("Das Telefon Paket kostet 690 Euro pro Monat.", tower=self.calls)
        p = mock.patch("httpx.post")
        self.post_mock = p.start()
        self.post_mock.return_value = self._resp({"answer": "Das kostet 690 Euro.", "tokens_in": 9, "tokens_out": 5})
        self.addCleanup(p.stop)

    def _resp(self, data, status=200):
        return SimpleNamespace(status_code=status, json=lambda: data, raise_for_status=lambda: None)

    def post(self, **kw):
        return self.client.post("/api/agent", {"room": "calls", "level": 1, "lang": "de", "question": "Was kostet das Telefon Paket?", **kw}, content_type="application/json")

    def test_generation_goes_to_n8n_when_flag_on(self):
        r = self.post()
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["answer"], "Das kostet 690 Euro.")
        self.post_mock.assert_called_once()
        self.assertEqual(self.post_mock.call_args.args[0], "http://n8n.test/webhook/agent")
        body = self.post_mock.call_args.kwargs["json"]
        self.assertEqual(set(body), {"system", "messages"})       # no model/max_tokens: n8n owns those
        self.assertIn("690 Euro pro Monat", body["system"])
        self.assertEqual(self.post_mock.call_args.kwargs["headers"]["X-Agent-Key"], "k-test")
        u = Usage.objects.get()
        self.assertEqual((u.ok, u.known, u.tokens_in, u.tokens_out), (True, True, 9, 5))

    def test_n8n_failure_is_clean_like_the_provider(self):
        import httpx

        self.post_mock.side_effect = httpx.RequestError("down")
        r = self.post()
        self.assertEqual((r.status_code, r.json()), (502, {"answer": ""}))
        self.assertFalse(Usage.objects.get().ok)
        # a matching prepared answer lets the view recover, exactly like the Anthropic path
        Faq.objects.create(question="Was kostet das Telefon Paket?", answer="Das Paket kostet 690 Euro im Monat.")
        self.assertEqual(self.post().json()["answer"], "Das Paket kostet 690 Euro im Monat.")

    def test_missing_tokens_record_zero(self):
        self.post_mock.return_value = self._resp({"answer": "ok"})
        r = self.post()
        self.assertEqual(r.json()["answer"], "ok")
        self.assertEqual(Usage.objects.get().tokens_in, 0)

    @override_settings(AGENT_BACKEND="local")
    def test_anthropic_path_untouched_when_flag_off(self):
        with mock.patch("anthropic.Anthropic") as A:
            A.return_value.messages.create.return_value = reply()
            r = self.post()
        self.assertEqual(r.json()["answer"], "Das kostet 690 Euro.")
        self.post_mock.assert_not_called()
