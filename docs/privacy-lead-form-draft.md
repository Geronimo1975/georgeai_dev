# Privacy wording for the tower-room contact form — DRAFT for review

> **Status: DRAFT. Not legal advice.** Proposed wording for George to review and,
> if approved, fold into the live privacy policy. The live agent-privacy text lives
> in `frontend/src/seo/privacy_agent.json` (section "AI avatar on this website",
> rendered on `/cinematic/legal/#privacy`). **This file does not change it** — Phase 2
> only drafts the new paragraph and leaves the decision to George.

## Why this is needed

Phase 2 adds a **contact form inside the tower rooms** of the cinematic home page
(`/cinematic/`). When a visitor shows buying interest, the AI guide offers a small
form (name, email, phone, message, consent). Unlike the question-and-answer chat —
which is *not* stored — anything submitted through this form **is stored**, so it is a
new processing activity that the privacy policy should describe.

### Reconcile with the existing text

The current agent-privacy paragraph (`privacy_agent.json`) ends with
*"Please do not enter personal data."* That sentence was written for the **chat box**,
where nothing is kept. It now reads as a contradiction next to a form that deliberately
asks for contact details. Two things change in Phase 2 and should line up:

1. **In-room note (`#d-note`) — already changed in this branch.** Old: *"Answers are
   written by an AI and can be wrong. Please do not enter personal data."* New:
   *"Answers are written by an AI and can be wrong. Your questions are not stored. If
   you leave contact details in the contact form, they are stored so George can reply."*
   (source: `frontend/src/tools/cinematic/frag/hero.html` + `district_i18n.py`, in all
   five languages).
2. **Privacy policy (`privacy_agent.json`) — proposed below, NOT yet applied.** Keep the
   "we do not store your questions" statement for the chat, and **add** a separate
   paragraph for the contact form. Consider softening the blanket "do not enter personal
   data" so it clearly applies to the *chat*, not the *form*.

---

## Proposed paragraph — English

**Contact form in the AI guide**

Inside the interactive home page ("agent district") the AI guide can offer you a
contact form. Using it is optional. If you choose to fill it in, we process the data
you enter so that George can reply to your request.

- **Data we store:** your name (optional), your email address and/or phone number (at
  least one is required so we can reply), your message (optional), the tower and floor
  (the topic) you were viewing, the page language, the fact and text of your consent,
  and the date and time it was given. A hidden anti-spam field is also checked; it is
  not personal data.
- **Purpose:** to contact you and answer your request. We do not use these details for
  advertising and do not pass them to third parties for their own purposes.
- **Where it is stored:** in this website's own database, on our server in Germany.
- **Notification:** when you submit the form we are notified by email and through our
  automation service **n8n**, so that your request reaches George quickly. n8n runs on
  our own infrastructure.
- **Legal basis:** Art. 6(1)(b) GDPR (steps prior to entering into a contract) where
  your request concerns our services, and Art. 6(1)(a) GDPR (your consent) for storing
  and processing the contact details you provide. You can withdraw your consent at any
  time with effect for the future, for example by emailing us.
- **Retention (suggested):** we keep the data only as long as needed to handle your
  request and any resulting business relationship. *Suggested default: delete enquiries
  that do not lead to a contract after 6–12 months; keep contract-related data for the
  statutory periods. George to confirm the exact period.*
- **Your rights:** you have the right to access, rectification, erasure, restriction of
  processing, data portability, and to object. You can also complain to a supervisory
  authority. To exercise any of these, contact us at the address in the imprint.

---

## Vorschlag Absatz — Deutsch

**Kontaktformular im KI-Guide**

Auf der interaktiven Startseite („Agenten-Viertel") kann Ihnen der KI-Guide ein
Kontaktformular anbieten. Die Nutzung ist freiwillig. Wenn Sie es ausfüllen,
verarbeiten wir die von Ihnen eingegebenen Daten, damit George auf Ihre Anfrage
antworten kann.

- **Gespeicherte Daten:** Ihr Name (optional), Ihre E-Mail-Adresse und/oder
  Telefonnummer (mindestens eines ist für die Antwort erforderlich), Ihre Nachricht
  (optional), der Turm und die Etage (das Thema), die Sie angesehen haben, die Sprache
  der Seite, die Tatsache und der Wortlaut Ihrer Einwilligung sowie Datum und Uhrzeit
  der Einwilligung. Zusätzlich wird ein verstecktes Feld zum Spam-Schutz geprüft; es
  enthält keine personenbezogenen Daten.
- **Zweck:** Sie zu kontaktieren und Ihre Anfrage zu beantworten. Wir nutzen diese
  Daten nicht für Werbung und geben sie nicht zu fremden Zwecken an Dritte weiter.
- **Speicherort:** in der Datenbank dieser Website, auf unserem Server in Deutschland.
- **Benachrichtigung:** Beim Absenden werden wir per E-Mail und über unseren
  Automatisierungsdienst **n8n** benachrichtigt, damit Ihre Anfrage George schnell
  erreicht. n8n läuft auf unserer eigenen Infrastruktur.
- **Rechtsgrundlage:** Art. 6 Abs. 1 lit. b DSGVO (vorvertragliche Maßnahmen), soweit
  Ihre Anfrage unsere Leistungen betrifft, sowie Art. 6 Abs. 1 lit. a DSGVO (Ihre
  Einwilligung) für die Speicherung und Verarbeitung der von Ihnen angegebenen
  Kontaktdaten. Sie können Ihre Einwilligung jederzeit mit Wirkung für die Zukunft
  widerrufen, etwa per E-Mail an uns.
- **Speicherdauer (Vorschlag):** Wir speichern die Daten nur so lange, wie es für die
  Bearbeitung Ihrer Anfrage und eine daraus entstehende Geschäftsbeziehung erforderlich
  ist. *Vorschlag: Anfragen ohne Vertragsschluss nach 6–12 Monaten löschen;
  vertragsbezogene Daten für die gesetzlichen Fristen aufbewahren. Konkrete Dauer von
  George zu bestätigen.*
- **Ihre Rechte:** Sie haben das Recht auf Auskunft, Berichtigung, Löschung,
  Einschränkung der Verarbeitung, Datenübertragbarkeit und Widerspruch. Außerdem können
  Sie sich bei einer Aufsichtsbehörde beschweren. Zur Ausübung wenden Sie sich an die
  im Impressum genannte Adresse.

---

## Open points for George

- Confirm the concrete **retention period** (the 6–12 month figure above is a placeholder).
- Decide whether to keep both legal bases or only Art. 6(1)(b) (pre-contract) — adding
  Art. 6(1)(a) is the safer reading because the consent checkbox is explicit and required.
- Decide how to phrase the data flow to **n8n**: it is self-hosted (own VPS,
  `app.n8n-studio.com`), so it is not a third-party processor in the usual sense; the
  neutral "our automation service n8n, on our own infrastructure" wording above avoids
  naming internal hosts.
- If email notification uses an external mail provider, that provider may need a mention
  of its own (separate from n8n).
