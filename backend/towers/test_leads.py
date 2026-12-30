"""Tower-agent lead capture: the room sales prompt, interest-based offers, and the
/api/agent/lead endpoint. The LLM, email and httpx are all mocked — no network."""
import os
from types import SimpleNamespace
from unittest import mock

from django.contrib.auth import get_user_model
from django.urls import reverse

from . import answer, leads
from .answer import CONTACT_MARK
from .leads import DEFAULTS, lead_texts, wants_contact
from .models import Lead, LeadSettings, LeadText, Tower
from .tests import Base, reply


# ---------------------------------------------------------------------------
# Interest detection and texts — pure units, no DB/LLM.
# ---------------------------------------------------------------------------
class InterestTests(Base):
    def test_interest_phrases_in_every_language(self):
        wanted = [
            ("de", "Was kostet das Telefon Paket?"),
            ("de", "Wie lange dauert ein Projekt?"),
            ("de", "Wie kann ich starten? Bitte kontaktieren Sie mich."),
            ("en", "How much does this cost?"),
            ("en", "Can you give me a quote and when can you start?"),
            ("fr", "Quel est le prix et le délai ?"),
            ("fr", "Comment commencer ? Je voudrais vous contacter."),
            ("ro", "Cât costă și cât durează?"),
            ("ro", "Vreau să vă contactez pentru o ofertă."),
            ("ar", "كم تكلفة هذه الخدمة ومتى تبدأ؟"),
        ]
        for lang, text in wanted:
            self.assertTrue(wants_contact(text, lang), f"should detect interest: {text!r}")

    def test_plain_questions_are_not_interest(self):
        for lang, text in [("de", "Was macht dieser Agent eigentlich?"),
                           ("en", "What does this agent do?"),
                           ("ro", "Ce face acest agent?")]:
            self.assertFalse(wants_contact(text, lang), f"should NOT detect interest: {text!r}")

    def test_currency_symbol_counts_as_interest(self):
        self.assertTrue(wants_contact("Ist das Paket 690 € pro Monat?", "de"))

    def test_suggested_question_chips_in_every_language(self):
        """The room chips (frontend/src/pages/cinematic/<lang>/index.html #faq, indices 0, 2, 4, plus "What happens here?")."""
        chips = {
            "en": (["How long does a typical project take?", "What does it cost?"],
                   ["What happens here?", "Is my data safe?"]),
            "de": (["Wie lange dauert ein typisches Projekt?", "Was kostet es?"],
                   ["Was passiert hier?", "Sind meine Daten sicher?"]),
            "fr": (["Combien de temps dure un projet type ?", "Combien ça coûte ?"],
                   ["Que se passe-t-il ici ?", "Mes données sont-elles en sécurité ?"]),
            "ro": (["Cât durează un proiect tipic?", "Cât costă?"],
                   ["Ce se întâmplă aici?", "Datele mele sunt în siguranță?"]),
            "ar": (["كم يستغرق المشروع عادةً؟", "كم التكلفة؟"],
                   ["ماذا يحدث هنا؟", "هل بياناتي آمنة؟"]),
        }
        for lang, (yes, no) in chips.items():
            for text in yes:
                self.assertTrue(wants_contact(text, lang), f"{lang}: chip should trigger: {text!r}")
            for text in no:
                self.assertFalse(wants_contact(text, lang), f"{lang}: chip should not trigger: {text!r}")

    def test_broad_single_words_no_longer_trigger(self):
        for lang, text in [("en", "When do you reply?"), ("en", "Can I call later about the rate?"),
                           ("en", "Let us start with the basics of what you do"),
                           ("de", "Wann sind Sie erreichbar?"), ("fr", "Quand puis-je vous appeler ?"),
                           ("ro", "Câte limbi vorbiți?"), ("ro", "Când lucrați?"),
                           ("ar", "كم لغة تتحدث؟"), ("ar", "متى تعملون؟"), ("ar", "ما هو العرض التقديمي؟")]:
            self.assertFalse(wants_contact(text, lang), f"{lang}: broad word should not trigger: {text!r}")

    def test_word_boundaries(self):
        self.assertFalse(wants_contact("The costume is nice", "en"))
        self.assertFalse(wants_contact("Ein Preisschild", "de"))
        self.assertTrue(wants_contact("What is the price?", "en"))

    def test_texts_fall_back_to_defaults_then_override(self):
        self.assertEqual(lead_texts("de")["submit"], DEFAULTS["de"]["submit"])
        self.assertEqual(lead_texts("xx")["title"], DEFAULTS["en"]["title"])   # unknown lang -> English
        LeadText.objects.create(lang="de", submit="Jetzt senden", invite="")
        self.assertEqual(lead_texts("de")["submit"], "Jetzt senden")            # override wins
        self.assertEqual(lead_texts("de")["invite"], DEFAULTS["de"]["invite"])  # blank still falls back


# ---------------------------------------------------------------------------
# The room agent: concise prompt, lead block, offer_contact.
# ---------------------------------------------------------------------------
class RoomAgentTests(Base):
    def setUp(self):
        super().setUp()
        self.doc("Das Telefon Paket kostet 690 Euro pro Monat.", tower=self.calls)
        self.doc("Welche Sprachen spricht der Agent? Der Agent spricht fünf Sprachen.", tower=self.calls)
        p = mock.patch("anthropic.Anthropic")
        self.create = p.start().return_value.messages.create
        self.create.return_value = reply()
        self.addCleanup(p.stop)

    def post(self, **kw):
        body = {"room": "calls", "level": 1, "lang": "de", "question": "Was kostet das Telefon Paket?", **kw}
        return self.client.post("/api/agent", body, content_type="application/json")

    def test_room_prompt_for_room_requests_page_prompt_for_pages(self):
        from .models import Page
        self.post()
        room_system = self.create.call_args.kwargs["system"]
        self.assertIn("one to three short sentences", room_system)
        self.assertNotIn("two to four short sentences", room_system)

        Page.objects.create(path="/services/x/", title="X", tower=self.calls, floor=self.f1)
        self.create.reset_mock()
        self.assertEqual(self.post(page="/services/x/").status_code, 200)
        page_system = self.create.call_args.kwargs["system"]
        self.assertIn("two to four short sentences", page_system)
        self.assertNotIn("one to three short sentences", page_system)

    def test_room_answer_carries_lead_block_and_offers_on_interest(self):
        r = self.post()      # "Was kostet ..." is a price question -> interest
        data = r.json()
        self.assertEqual(data["answer"], "Das kostet 690 Euro.")
        self.assertTrue(data["offer_contact"])
        self.assertTrue(data["lead"]["enabled"])
        self.assertEqual(data["lead"]["invite"], DEFAULTS["de"]["invite"])
        self.assertEqual(data["lead"]["submit"], DEFAULTS["de"]["submit"])

    def test_offers_when_it_cannot_answer(self):
        # off-topic: no document covers it -> deflection, model never called, but still offer
        r = self.post(question="Verkaufen Sie gebrauchte Autos aus Italien?")
        self.create.assert_not_called()
        data = r.json()
        self.assertEqual(data["answer"], answer.DEFLECT["de"])
        self.assertTrue(data["offer_contact"])

    def test_model_marker_offers_and_is_stripped(self):
        # a neutral (non-interest) but answerable question; the model asks for the form via the marker
        self.create.return_value = reply(f"Der Agent spricht fünf Sprachen. {CONTACT_MARK}")
        r = self.post(question="Welche Sprachen spricht der Agent?")
        data = r.json()
        self.assertNotIn(CONTACT_MARK, data["answer"])
        self.assertEqual(data["answer"], "Der Agent spricht fünf Sprachen.")
        self.assertTrue(data["offer_contact"])

    def test_no_offer_when_disabled_globally(self):
        s = LeadSettings.load()
        s.enabled = False
        s.save()
        data = self.post().json()
        self.assertNotIn("offer_contact", data)
        self.assertEqual(data["lead"], {"enabled": False})

    def test_no_offer_when_tower_switch_off(self):
        Tower.objects.filter(pk=self.calls.pk).update(lead_form=False)
        data = self.post().json()
        self.assertNotIn("offer_contact", data)
        self.assertEqual(data["lead"], {"enabled": False})

    def test_no_offer_when_client_already_offered(self):
        data = self.post(lead_offered=True).json()
        self.assertNotIn("offer_contact", data)
        self.assertTrue(data["lead"]["enabled"])      # the config still travels, only the offer is suppressed

    def test_page_response_shape_is_unchanged(self):
        from .models import Page
        Page.objects.create(path="/services/x/", title="X", tower=self.calls, floor=self.f1)
        data = self.post(page="/services/x/").json()
        self.assertEqual(set(data), {"answer"})       # no lead / offer_contact for page requests


# ---------------------------------------------------------------------------
# The /api/agent/lead endpoint.
# ---------------------------------------------------------------------------
class LeadEndpointTests(Base):
    URL = "/api/agent/lead"

    def setUp(self):
        super().setUp()
        # start from a clean notification config so "unset" cases are deterministic
        patcher = mock.patch.dict(os.environ, {}, clear=False)
        patcher.start()
        self.addCleanup(patcher.stop)
        for key in ("LEAD_NOTIFY_EMAIL", "LEAD_N8N_URL", "LEAD_N8N_SECRET", "LEAD_RATE_PER_HOUR"):
            os.environ.pop(key, None)

    def post(self, **kw):
        body = {"room": "calls", "level": 1, "lang": "de", "consent": True, "email": "kunde@example.de", **kw}
        return self.client.post(self.URL, body, content_type="application/json")

    def test_saves_lead_and_returns_localized_success(self):
        r = self.post(name="Max", phone="+49 151 1234567", message="Bitte melden.")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"ok": True, "message": DEFAULTS["de"]["success"]})
        lead = Lead.objects.get()
        self.assertEqual((lead.name, lead.email, lead.room, lead.lang), ("Max", "kunde@example.de", "calls", "de"))
        self.assertEqual((lead.tower, lead.floor), (self.calls, self.f1))
        self.assertTrue(lead.consent and lead.consent_at)
        self.assertEqual(lead.consent_text, DEFAULTS["de"]["consent"])
        # no channel configured -> both skipped, nothing sent
        self.assertEqual((lead.email_status, lead.n8n_status), ("skipped", "skipped"))

    def test_missing_contact_is_rejected(self):
        self.assertEqual(self.post(email="", phone="").status_code, 400)
        self.assertEqual(Lead.objects.count(), 0)

    def test_bad_email_is_rejected(self):
        self.assertEqual(self.post(email="not-an-email").status_code, 400)
        self.assertEqual(Lead.objects.count(), 0)

    def test_implausible_phone_is_rejected(self):
        self.assertEqual(self.post(email="", phone="abc").status_code, 400)
        self.assertEqual(Lead.objects.count(), 0)

    def test_consent_is_required(self):
        self.assertEqual(self.post(consent=False).status_code, 400)
        self.assertEqual(self.post(consent=None).status_code, 400)
        self.assertEqual(Lead.objects.count(), 0)

    def test_unknown_language_is_rejected(self):
        self.assertEqual(self.post(lang="xx").status_code, 400)
        self.assertEqual(Lead.objects.count(), 0)

    def test_honeypot_pretends_success_and_stores_nothing(self):
        r = self.post(website="http://spam.example")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])
        self.assertEqual(Lead.objects.count(), 0)

    def test_unknown_room_is_404_and_disabled_is_403(self):
        self.assertEqual(self.post(room="does-not-exist").status_code, 404)
        Tower.objects.filter(pk=self.calls.pk).update(lead_form=False)
        self.assertEqual(self.post().status_code, 403)
        Tower.objects.filter(pk=self.calls.pk).update(lead_form=True)
        s = LeadSettings.load(); s.enabled = False; s.save()
        self.assertEqual(self.post().status_code, 403)
        self.assertEqual(Lead.objects.count(), 0)

    def test_per_ip_rate_limit(self):
        with mock.patch.dict(os.environ, {"LEAD_RATE_PER_HOUR": "2"}):
            codes = [self.post().status_code for _ in range(3)]
        self.assertEqual(codes, [200, 200, 429])
        self.assertEqual(Lead.objects.count(), 2)

    def test_lead_saved_even_when_both_channels_fail(self):
        import httpx
        with mock.patch.dict(os.environ, {"LEAD_NOTIFY_EMAIL": "george@example.de", "LEAD_N8N_URL": "http://n8n.test/webhook/leads"}), \
             mock.patch("towers.leads.send_mail", side_effect=RuntimeError("smtp down")) as sent, \
             mock.patch("httpx.post", side_effect=httpx.RequestError("down")) as posted:
            r = self.post()
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])
        sent.assert_called_once()
        posted.assert_called_once()
        lead = Lead.objects.get()                       # the lead survives both failures
        self.assertEqual((lead.email_status, lead.n8n_status), ("failed", "failed"))
        self.assertTrue(lead.email_note and lead.n8n_note)

    def test_delivery_success_records_sent_and_sends_secret_header(self):
        resp = SimpleNamespace(status_code=200, raise_for_status=lambda: None)
        with mock.patch.dict(os.environ, {"LEAD_NOTIFY_EMAIL": "george@example.de",
                                          "LEAD_N8N_URL": "http://n8n.test/webhook/leads",
                                          "LEAD_N8N_SECRET": "s3cret"}), \
             mock.patch("towers.leads.send_mail", return_value=1) as sent, \
             mock.patch("httpx.post", return_value=resp) as posted:
            r = self.post()
        self.assertEqual(r.status_code, 200)
        sent.assert_called_once()
        self.assertEqual(posted.call_args.args[0], "http://n8n.test/webhook/leads")
        self.assertEqual(posted.call_args.kwargs["headers"]["X-Lead-Key"], "s3cret")
        self.assertEqual(posted.call_args.kwargs["json"]["email"], "kunde@example.de")
        lead = Lead.objects.get()
        self.assertEqual((lead.email_status, lead.n8n_status), ("sent", "sent"))

    def test_n8n_header_omitted_without_secret(self):
        resp = SimpleNamespace(status_code=200, raise_for_status=lambda: None)
        with mock.patch.dict(os.environ, {"LEAD_N8N_URL": "http://n8n.test/webhook/leads"}), \
             mock.patch("httpx.post", return_value=resp) as posted:
            self.post()
        self.assertNotIn("X-Lead-Key", posted.call_args.kwargs["headers"])


# ---------------------------------------------------------------------------
# Admin: the panel opens and the CSV export works.
# ---------------------------------------------------------------------------
class AdminLeadTests(Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(get_user_model().objects.create_superuser(email="a@b.de", password="x"))

    def test_lead_and_settings_pages_open(self):
        for model in ("lead", "leadsettings"):
            self.assertEqual(self.client.get(reverse(f"admin:towers_{model}_changelist")).status_code, 200, model)

    def test_csv_export_contains_the_lead(self):
        lead = Lead.objects.create(name="Max", email="max@example.de", lang="de", tower=self.calls, room="calls", consent=True)
        url = reverse("admin:towers_lead_changelist")
        r = self.client.post(url, {"action": "export_csv", "_selected_action": [str(lead.pk)]})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "text/csv")
        self.assertIn("max@example.de", r.content.decode())

    def test_csv_export_neutralises_formula_injection(self):
        # name comes from a public form; a leading = would run as a formula in Excel
        lead = Lead.objects.create(name="=SUM(1+1)", email="x@example.de", lang="de", tower=self.calls, room="calls", consent=True)
        url = reverse("admin:towers_lead_changelist")
        r = self.client.post(url, {"action": "export_csv", "_selected_action": [str(lead.pk)]})
        body = r.content.decode()
        self.assertIn("'=SUM(1+1)", body)      # defanged with a leading apostrophe
        self.assertNotIn(",=SUM(1+1)", body)   # never written raw


class LeadConfigGetTests(Base):
    def setUp(self):
        self.tower = Tower.objects.create(slug="voice", title="Voice")

    def test_get_returns_switch_and_texts_for_a_room(self):
        r = self.client.get("/api/agent/lead", {"room": "voice", "lang": "ro"})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["enabled"])
        self.assertIn("consent", r.json())

    def test_get_unknown_room_is_disabled(self):
        self.assertEqual(self.client.get("/api/agent/lead", {"room": "nope", "lang": "en"}).json(), {"enabled": False})

    def test_get_respects_tower_switch(self):
        self.tower.lead_form = False
        self.tower.save()
        self.assertFalse(self.client.get("/api/agent/lead", {"room": "voice", "lang": "de"}).json()["enabled"])
