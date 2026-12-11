import type { Request } from "express";

export interface CopyDict {
  lang: "en" | "de";
  canonical: string;
  title: string;
  description: string;
  nav_signin: string;
  nav_start: string;
  eyebrow: string;
  h1_a: string;
  h1_u: string;
  h1_b: string;
  lede: string;
  composer_ph: string;
  composer_pill: string;
  composer_go: string;
  composer_aria: string;
  chips: string[];
  badge: string;
  h1: string;
  turn: string;
  roles: string[];
  agent_label: string;
  agent_task: string;
  steps: string[];
  command: string;
  toolbelt: string;
  toolbelt_more: string;
  toolbelt_note: string;
  start_h: string;
  catalog_label: string;
  catalog: Array<[string, Array<[string, string]>]>;
  catalog_all: string;
  f1_h: string;
  f1_p: string;
  f1_b: string[];
  f2_h: string;
  f2_p: string;
  f2_b: string[];
  f3_h: string;
  f3_p: string;
  f3_b: string[];
  cta_h: string;
  cta_p: string;
  cta_pricing: string;
  cta_pricing_href: string;
  foot_site: string;
  foot_site_href: string;
  foot_other: string;
  foot_other_href: string;
  signin_title: string;
  signin_h1: string;
  signin_lede: string;
  email_label: string;
  send_code: string;
  code_title: string;
  code_h1: string;
  code_lede: string;
  code_label: string;
  verify: string;
  other_email: string;
  resend: string;
  terms: string;
  err_email: string;
  err_rate: string;
  err_send: string;
  err_code: string;
  err_attempts: string;
  sent_again: string;
  mail_subject: string;
  mail_body: string;
}

export const COPY: Record<"en" | "de", CopyDict> = {
  en: {
    lang: "en",
    canonical: "https://georgeai.dev/",
    title: "GeorgeAI Console — your AI automation workspace",
    description:
      "GeorgeAI Console: run an AI visibility audit, n8n automations and Python/Django apps from one workspace.",
    nav_signin: "Sign in",
    nav_start: "Open the console",
    eyebrow: "One workspace for everything you automate",
    h1_a: "Start your",
    h1_u: "AI audit",
    h1_b: "automations and apps.",
    lede: "GeorgeAI Console is your working tool — AI visibility audits, n8n workflows and Python/Django apps, in a single interface.",
    composer_ph: "Paste your website URL — we start with a free AI visibility audit…",
    composer_pill: "Visibility audit",
    composer_go: "Start",
    composer_aria: "Open the console to start an audit",
    chips: [
      "AI visibility audit",
      "n8n automations",
      "Python / Django app",
      "CRM / ERP",
      "SEO / GEO / AIO",
    ],
    badge: "16 services · 5 disciplines · one console",
    h1: "One console for your AI automation",
    turn: "Turn GeorgeAI into",
    roles: [
      "an SEO & GEO auditor",
      "an n8n workflow builder",
      "a CRM operator",
      "a Django developer",
      "an AI phone assistant",
    ],
    agent_label: "AGENT",
    agent_task: "task:visibility-audit",
    steps: [
      "crawl the site",
      "check AI Overview citations",
      "score SEO · GEO · AIO",
      "draft the fix list",
    ],
    command: "georgeai audit yoursite.com",
    toolbelt: "THE TOOLBELT",
    toolbelt_more: "+ CRM, ERP, RAG, voice",
    toolbelt_note: "no setup · start today",
    start_h: "Start with one prompt",
    catalog_label: "THE CATALOG · 16 SERVICES · ONE LOGIN",
    catalog: [
      [
        "Python · Django · PostgreSQL",
        [
          ["Python programming", "Custom backends, scripts, integrations"],
          ["Django platforms", "Full-stack web apps built to scale"],
          ["SaaS projects", "From idea to launched product"],
          ["APIs & data analytics", "Connect every platform, see every number"],
        ],
      ],
      [
        "n8n automation",
        [
          ["Automation", "Connect every tool, kill the busywork"],
          ["Lead generation", "A predictable pipeline of qualified leads"],
          ["Email marketing", "Campaigns that land and convert"],
        ],
      ],
      [
        "CRM & ERP",
        [
          ["CRM", "Know every customer, never drop a lead"],
          ["Micro ERP", "Run your whole operation in one place"],
        ],
      ],
      [
        "SEO · GEO · AIO",
        [
          ["SEO / AIO / GEO", "Be found by people and by AI"],
          ["Conversion optimisation", "Turn more visitors into enquiries"],
          ["Web design", "Sites that look sharp and convert"],
        ],
      ],
      [
        "AI consulting",
        [
          ["AI consultant", "Know what to automate before you spend"],
          ["AI chatbot", "A website assistant that never sleeps"],
          ["AI phone calls", "An AI voice on your phone line"],
          ["RAG", "Give your AI your knowledge"],
        ],
      ],
    ],
    catalog_all: "Browse all services",
    f1_h: "One login. No password.",
    f1_p: "Sign in with a one-time code sent to your email. Your chats, styles and preferences live in one workspace.",
    f1_b: [
      "code by email, valid 10 minutes",
      "no password to leak",
      "works on every device",
    ],
    f2_h: "The right model for every task.",
    f2_p: "Pick Claude or DeepSeek per conversation, branch any answer and search everything you have asked.",
    f2_b: [
      "model per conversation",
      "edit & branch any reply",
      "full-text search",
    ],
    f3_h: "Pay for results, not seats.",
    f3_p: "Fixed-price packages, priced up front before you buy. Your first AI visibility audit is free.",
    f3_b: [
      "price shown before checkout",
      "free visibility audit",
      "secure Stripe checkout",
    ],
    cta_h: "Connect your business to every tool it needs.",
    cta_p: "One sign-in, and GeorgeAI gets to work — audits, automations and apps from the same console.",
    cta_pricing: "See pricing",
    cta_pricing_href: "/pricing/",
    foot_site: "Services & pricing",
    foot_site_href: "/cinematic/",
    foot_other: "Deutsch",
    foot_other_href: "https://georgeai.de/",
    signin_title: "Sign in · GeorgeAI Console",
    signin_h1: "Sign in or create an account",
    signin_lede:
      "Enter your email and we'll send you a one-time code. No password to remember.",
    email_label: "Email",
    send_code: "Email me a code",
    code_title: "Enter your code · GeorgeAI Console",
    code_h1: "Check your email",
    code_lede: "We sent a 6-digit code to {email}. It expires in 10 minutes.",
    code_label: "6-digit code",
    verify: "Continue",
    other_email: "Use a different email",
    resend: "Send a new code",
    terms: "By continuing you agree to the georgeai.dev terms.",
    err_email: "Enter a valid email address.",
    err_rate: "Too many codes requested. Wait a few minutes and try again.",
    err_send: "We couldn't send the email right now. Please try again in a moment.",
    err_code: "That code is incorrect or has expired.",
    err_attempts: "Too many attempts. Request a new code.",
    sent_again: "A new code is on its way.",
    mail_subject: "Your GeorgeAI Console code: {code}",
    mail_body:
      "Your sign-in code for GeorgeAI Console is:\n\n    {code}\n\n" +
      "It expires in 10 minutes. If you didn't request it, you can ignore this email.\n\n" +
      "— GeorgeAI\nhttps://georgeai.dev/console/\n",
  },
  de: {
    lang: "de",
    canonical: "https://georgeai.de/",
    title: "GeorgeAI Console — dein Arbeitsplatz für KI-Automatisierung",
    description:
      "GeorgeAI Console: KI-Sichtbarkeitsaudit, n8n-Automatisierungen und Python/Django-Apps an einem Ort.",
    nav_signin: "Anmelden",
    nav_start: "Zur Konsole",
    eyebrow: "Ein Arbeitsplatz für alles, was du automatisierst",
    h1_a: "Starte dein",
    h1_u: "KI-Audit",
    h1_b: "Automatisierungen und Apps.",
    lede: "GeorgeAI Console ist dein Arbeitswerkzeug — KI-Sichtbarkeitsaudits, n8n-Workflows und Python/Django-Apps in einer Oberfläche.",
    composer_ph:
      "Füge die URL deiner Website ein — wir starten mit einem kostenlosen KI-Sichtbarkeitsaudit…",
    composer_pill: "Sichtbarkeitsaudit",
    composer_go: "Starten",
    composer_aria: "Konsole öffnen und ein Audit starten",
    chips: [
      "KI-Sichtbarkeitsaudit",
      "n8n-Automatisierungen",
      "Python-/Django-App",
      "CRM / ERP",
      "SEO / GEO / AIO",
    ],
    badge: "16 Leistungen · 5 Disziplinen · eine Konsole",
    h1: "Eine Konsole für deine KI-Automatisierung",
    turn: "Mach GeorgeAI zu",
    roles: [
      "deinem SEO- & GEO-Auditor",
      "deinem n8n-Workflow-Builder",
      "deinem CRM-Operator",
      "deinem Django-Entwickler",
      "deinem KI-Telefonassistenten",
    ],
    agent_label: "AGENT",
    agent_task: "task:sichtbarkeitsaudit",
    steps: [
      "Website crawlen",
      "Zitate in AI Overviews prüfen",
      "SEO · GEO · AIO bewerten",
      "Maßnahmenliste entwerfen",
    ],
    command: "georgeai audit deine-website.de",
    toolbelt: "DER WERKZEUGGÜRTEL",
    toolbelt_more: "+ CRM, ERP, RAG, Voice",
    toolbelt_note: "kein Setup · heute starten",
    start_h: "Starte mit einem Prompt",
    catalog_label: "DER KATALOG · 16 LEISTUNGEN · EIN LOGIN",
    catalog: [
      [
        "Python · Django · PostgreSQL",
        [
          ["Python-Programmierung", "Individuelle Backends, Skripte, Integrationen"],
          ["Django-Plattformen", "Full-Stack-Web-Apps, gebaut zum Skalieren"],
          ["SaaS-Projekte", "Von der Idee zum fertigen Produkt"],
          ["APIs & Datenanalyse", "Alle Plattformen verbinden, jede Zahl sehen"],
        ],
      ],
      [
        "n8n-Automatisierung",
        [
          ["Automatisierung", "Alle Tools verbinden, Routinearbeit streichen"],
          ["Leadgenerierung", "Eine planbare Pipeline qualifizierter Leads"],
          ["E-Mail-Marketing", "Kampagnen, die ankommen und konvertieren"],
        ],
      ],
      [
        "CRM & ERP",
        [
          ["CRM", "Jeden Kunden kennen, keinen Lead verlieren"],
          ["Micro-ERP", "Den ganzen Betrieb an einem Ort steuern"],
        ],
      ],
      [
        "SEO · GEO · AIO",
        [
          ["SEO / AIO / GEO", "Gefunden werden – von Menschen und von KI"],
          ["Conversion-Optimierung", "Mehr Besucher zu Anfragen machen"],
          ["Webdesign", "Websites, die überzeugen und konvertieren"],
        ],
      ],
      [
        "KI-Beratung",
        [
          ["KI-Berater", "Wissen, was sich lohnt, bevor du investierst"],
          ["KI-Chatbot", "Ein Website-Assistent, der nie schläft"],
          ["KI-Telefonie", "Eine KI-Stimme an deiner Telefonleitung"],
          ["RAG", "Gib deiner KI dein Wissen"],
        ],
      ],
    ],
    catalog_all: "Alle Leistungen ansehen",
    f1_h: "Ein Login. Kein Passwort.",
    f1_p: "Melde dich mit einem Einmalcode per E-Mail an. Chats, Stile und Einstellungen liegen in einem Arbeitsbereich.",
    f1_b: [
      "Code per E-Mail, 10 Minuten gültig",
      "kein Passwort, das geleakt werden kann",
      "funktioniert auf jedem Gerät",
    ],
    f2_h: "Das richtige Modell für jede Aufgabe.",
    f2_p: "Wähle Claude oder DeepSeek pro Unterhaltung, verzweige jede Antwort und durchsuche alles, was du gefragt hast.",
    f2_b: [
      "Modell pro Unterhaltung",
      "Antworten bearbeiten & verzweigen",
      "Volltextsuche",
    ],
    f3_h: "Zahle für Ergebnisse, nicht für Lizenzen.",
    f3_p: "Pakete zum Festpreis, vor dem Kauf transparent. Dein erstes KI-Sichtbarkeitsaudit ist kostenlos.",
    f3_b: [
      "Preis vor dem Checkout sichtbar",
      "kostenloses Sichtbarkeitsaudit",
      "sicherer Stripe-Checkout",
    ],
    cta_h: "Verbinde dein Unternehmen mit allen Tools, die es braucht.",
    cta_p: "Einmal anmelden, und GeorgeAI legt los – Audits, Automatisierungen und Apps aus derselben Konsole.",
    cta_pricing: "Preise ansehen",
    cta_pricing_href: "/pricing/",
    foot_site: "Leistungen & Preise",
    foot_site_href: "/cinematic/de/",
    foot_other: "English",
    foot_other_href: "https://georgeai.dev/",
    signin_title: "Anmelden · GeorgeAI Console",
    signin_h1: "Anmelden oder Konto erstellen",
    signin_lede:
      "Gib deine E-Mail-Adresse ein, und wir senden dir einen Einmalcode. Kein Passwort nötig.",
    email_label: "E-Mail",
    send_code: "Code per E-Mail senden",
    code_title: "Code eingeben · GeorgeAI Console",
    code_h1: "Schau in dein Postfach",
    code_lede:
      "Wir haben einen 6-stelligen Code an {email} gesendet. Er ist 10 Minuten gültig.",
    code_label: "6-stelliger Code",
    verify: "Weiter",
    other_email: "Andere E-Mail-Adresse verwenden",
    resend: "Neuen Code senden",
    terms: "Mit dem Fortfahren akzeptierst du die Nutzungsbedingungen von GeorgeAI.",
    err_email: "Bitte gib eine gültige E-Mail-Adresse ein.",
    err_rate: "Zu viele Codes angefordert. Bitte warte ein paar Minuten.",
    err_send:
      "Die E-Mail konnte gerade nicht gesendet werden. Bitte versuche es gleich noch einmal.",
    err_code: "Der Code ist falsch oder abgelaufen.",
    err_attempts: "Zu viele Versuche. Fordere einen neuen Code an.",
    sent_again: "Ein neuer Code ist unterwegs.",
    mail_subject: "Dein GeorgeAI-Console-Code: {code}",
    mail_body:
      "Dein Anmeldecode für die GeorgeAI Console lautet:\n\n    {code}\n\n" +
      "Er ist 10 Minuten gültig. Falls du ihn nicht angefordert hast, ignoriere diese E-Mail einfach.\n\n" +
      "— GeorgeAI\nhttps://georgeai.de/console/\n",
  },
};

export function languageForHost(host?: string): "en" | "de" {
  const clean = (host || "").split(":")[0].toLowerCase();
  if (
    clean === "georgeai.de" ||
    clean === "www.georgeai.de" ||
    clean.endsWith(".georgeai.de")
  ) {
    return "de";
  }
  return "en";
}

export function languageForRequest(req: Request): "en" | "de" {
  const qLang = typeof req.query.lang === "string" ? req.query.lang : "";
  if (qLang === "en" || qLang === "de") return qLang;
  return languageForHost(req.get("host"));
}

export function copyFor(req: Request): CopyDict {
  return COPY[languageForRequest(req)];
}
