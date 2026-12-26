#!/usr/bin/env python3
"""Generate static, indexable service pages + sitemap for georgeai.dev.

Called by deploy.sh on every deploy:
    python3 seo/generate_service_pages.py georgeai_services.json site/

Reads the canonical service catalog (georgeai_services.json) and writes:
    site/services/index.html          — services hub page
    site/services/<slug>/index.html   — one page per service
    site/sitemap.xml                  — landing (hreflang en/de), pricing, hub, service
                                        pages, blog, and every indexable repo-owned
                                        page under pages/ (e.g. /cinematic/ in 5
                                        languages, with each page's hreflang set)
    site/sitemap-de.xml, robots-de.txt — georgeai.de: only its German landing;
                                        nginx serves them for the .de host

The SPA homepage stays untouched: these pages exist so every service has a
real, crawlable URL with its own title/description/JSON-LD (the "biggest
GEO/SEO win" noted in the original sitemap). Content is English; the SPA
handles i18n interactively.
"""
import html
from html.parser import HTMLParser
import json
import re
import sys
from datetime import date
from pathlib import Path

BASE = "https://georgeai.dev"
OG_IMAGE = f"{BASE}/assets/og-cover.jpg"
EMAIL = "contact@georgeai.dev"

# The look is the site standard (STANDARD.md): header, menu, footer and closing section are
# taken from the built cinematic pages, so these pages can never drift from the rest of the
# site. Styles: /cinematic/style.css plus /cinematic/content.css for the parts only used here.
CINEMATIC = Path(__file__).resolve().parents[1] / "pages" / "cinematic"


def _cut(text, marker, path):
    """Index of `marker` in `text`, or abort with a clear message naming the marker and file.
    shell() slices the cinematic pages by these literal markers, and the cinematic tools
    regenerate those pages, so a layout change would otherwise raise a bare ValueError that
    aborts apply_seo (the whole deploy) with no hint of the cause."""
    i = text.find(marker)
    if i == -1:
        sys.exit(f"generate_service_pages: marker {marker!r} not found in {path} — cinematic "
                 f"page layout changed; update shell() in seo/generate_service_pages.py")
    return i


def shell(active="", langs="", tools=True):
    """(top, bottom, closing CTA) of the shared page frame, in English.

    active: href of the current menu entry. langs: path below /cinematic/<lang>/ for the
    language switch. tools=False drops the n8n entry: the sales page names no tools
    (FORBIDDEN_WORDS in tests/test_payments_pipeline.py).
    """
    work = CINEMATIC / "work" / "index.html"
    src = work.read_text(encoding="utf-8")
    top = src[_cut(src, '<a class="skip"', work):_cut(src, "<main", work)].replace(' aria-current="page"', "")
    top = re.sub(r'(href="/cinematic/(?:de|fr|ro|ar)/)work/"', rf'\1{langs}"', top)
    if active:
        top = top.replace(f'<a href="{active}">', f'<a href="{active}" aria-current="page">', 1)
    if not tools:
        top = top.replace('<a href="/cinematic/n8n/">n8n</a>', "")
    bottom = re.sub(r'\s*<script src="/(?:audit|analytics)\.js" defer></script>', "",
                    src[_cut(src, "</main>", work):_cut(src, "</body>", work)])
    home_file = CINEMATIC / "index.html"
    home = home_file.read_text(encoding="utf-8")
    cta = home[_cut(home, '<section class="final', home_file):]
    cta = re.sub(r'class="final[^"]*"', 'class="final"', cta[:_cut(cta, "</section>", home_file) + 10], count=1)
    return top, bottom, cta


STYLES = """<meta name="theme-color" content="#040b1f">
<link rel="preload" href="/assets/fonts/plusjakartasans-var-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/fonts.css">
<link rel="stylesheet" href="/cinematic/style.css?v=7">
<link rel="stylesheet" href="/cinematic/content.css?v=2">
<script src="/cinematic/script.js?v=6" defer></script>"""


def slugify(name: str) -> str:
    s = name.lower().replace("&", " ").replace("/", " ")
    return re.sub(r"-{2,}", "-", re.sub(r"[^a-z0-9]+", "-", s)).strip("-")


def meta_desc(svc: dict) -> str:
    text = f"{svc['tagline']} {svc['intro']}"
    if len(text) <= 158:
        return text
    return text[:155].rsplit(" ", 1)[0].rstrip(",.;:") + "…"


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def page_shell(title, description, canonical, body, jsonld, active="", langs="") -> str:
    top, bottom, _ = shell(active, langs)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
<link rel="canonical" href="{canonical}">
<link rel="icon" type="image/svg+xml" href="/favicon.svg">
<meta property="og:type" content="website">
<meta property="og:site_name" content="GeorgeAI">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{OG_IMAGE}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
{STYLES}
<script type="application/ld+json">
{json.dumps(jsonld, ensure_ascii=False, indent=1)}
</script>
</head>
<body data-page="content">
{top}<main id="main" tabindex="-1">
{body}
{bottom}</body>
</html>
"""


def service_jsonld(svc, slug, canonical):
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Service",
                "@id": f"{canonical}#service",
                "name": svc["name"],
                "serviceType": svc["name"],
                "category": svc["category"],
                "description": f"{svc['tagline']} {svc['intro']}",
                "url": canonical,
                "provider": {"@id": f"{BASE}/#organization"},
                "areaServed": "Worldwide",
                "availableChannel": {
                    "@type": "ServiceChannel",
                    "serviceUrl": f"{BASE}/",
                    "availableLanguage": ["en", "de", "fr", "ro", "ar"],
                },
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{canonical}#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{BASE}/"},
                    {"@type": "ListItem", "position": 2, "name": "Services", "item": f"{BASE}/services/"},
                    {"@type": "ListItem", "position": 3, "name": svc["name"]},
                ],
            },
            {
                "@type": "WebPage",
                "@id": canonical,
                "url": canonical,
                "name": f"{svc['name']} — GeorgeAI",
                "isPartOf": {"@id": f"{BASE}/#website"},
                "breadcrumb": {"@id": f"{canonical}#breadcrumb"},
                "mainEntity": {"@id": f"{canonical}#service"},
                "inLanguage": "en",
            },
        ],
    }


def service_body(svc):
    includes = "".join(f"<li>{esc(i)}</li>" for i in svc.get("includes", []))
    steps = "".join(f'<li class="panel"><p>{esc(s)}</p></li>' for s in svc.get("steps", []))
    stack = "".join(f"<span>{esc(t)}</span>" for t in svc.get("stack", []))
    return f"""<section class="page-head low">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/services/">Services</a> / {esc(svc["category"])}</nav>
<h1>{esc(svc["name"])}</h1>
<p class="lede">{esc(svc["tagline"])}</p>
</section>
<div class="content svc-page">
<div>
<p class="intro">{esc(svc["intro"])}</p>
<h2>What's included</h2>
<ul class="checks">{includes}</ul>
</div>
<aside class="aside panel">
<div><h3>Outcome</h3><p class="outcome">{esc(svc["outcome"])}</p></div>
<div><h3>Stack</h3><div class="stack">{stack}</div></div>
<a class="btn" href="/cinematic/configurator/">Open the configurator</a>
</aside>
</div>
<section class="content">
<h2>How it works</h2>
<ol class="steps-row">{steps}</ol>
</section>
<section class="final">
<h2>Get a quote</h2>
<p class="lede">Configure this service on the site, or reach out directly. Replies within one business day.</p>
<div class="cta-row"><a class="btn" href="/cinematic/configurator/">Open the configurator</a><a class="more" href="mailto:{EMAIL}">{EMAIL}</a></div>
</section>"""


def hub_body(data, slugs):
    groups = []
    for ci, cat in enumerate(data["categories"]):
        items = "".join(
            f'<li><a href="/services/{slugs[s["name"]]}/"><span>{esc(s["name"])}</span>'
            f'<small>{esc(s["tagline"])}</small><i aria-hidden="true">→</i></a></li>'
            for s in data["services"]
            if s["cat"] == ci
        )
        groups.append(f'<div class="svc-group"><span class="mono">{ci + 1:02d}</span><h2 class="h3">{esc(cat)}</h2><ul>{items}</ul></div>')
    return (
        '<section class="page-head low"><h1>Services</h1>'
        '<p class="lede">Custom Python, Django &amp; PostgreSQL software, n8n automation, CRM/ERP, '
        "SEO for Google and AI search, and AI consulting. Every service below has a fixed, transparent scope. "
        "Pick one to see what's included, or use the configurator for a bundled quote.</p>"
        '<div class="cta-row"><a class="btn" href="/cinematic/configurator/">Open the configurator</a></div></section>'
        f'<section class="svcs"><div class="svc-grid">{"".join(groups)}</div></section>' + shell()[2]
    )


def hub_jsonld(data, slugs):
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "CollectionPage",
                "@id": f"{BASE}/services/",
                "url": f"{BASE}/services/",
                "name": "Services — GeorgeAI",
                "isPartOf": {"@id": f"{BASE}/#website"},
                "inLanguage": "en",
            },
            {
                "@type": "ItemList",
                "@id": f"{BASE}/services/#list",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": i + 1,
                        "name": s["name"],
                        "url": f"{BASE}/services/{slugs[s['name']]}/",
                    }
                    for i, s in enumerate(data["services"])
                ],
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{BASE}/services/#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{BASE}/"},
                    {"@type": "ListItem", "position": 2, "name": "Services"},
                ],
            },
        ],
    }


def parse_post(path: Path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"<!--meta\n(.*?)\n-->\n?", raw, re.S)
    if not m:
        raise ValueError(f"{path}: missing <!--meta --> header")
    meta = json.loads(m.group(1))
    meta["slug"] = path.stem
    meta["body"] = raw[m.end():]
    return meta


def post_jsonld(post, canonical):
    graph = [
        {
            "@type": "BlogPosting",
            "@id": f"{canonical}#article",
            "headline": post["title"],
            "description": post["description"],
            "datePublished": post["date"],
            "dateModified": post.get("updated", post["date"]),
            "author": {"@id": f"{BASE}/#george"},
            "publisher": {"@id": f"{BASE}/#organization"},
            "image": OG_IMAGE,
            "url": canonical,
            "mainEntityOfPage": canonical,
            "keywords": ", ".join(post.get("tags", [])),
            "inLanguage": "en",
            "isPartOf": {"@id": f"{BASE}/#website"},
        },
        {
            "@type": "BreadcrumbList",
            "@id": f"{canonical}#breadcrumb",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{BASE}/"},
                {"@type": "ListItem", "position": 2, "name": "Blog", "item": f"{BASE}/blog/"},
                {"@type": "ListItem", "position": 3, "name": post["title"]},
            ],
        },
    ]
    if post.get("faq"):
        graph.append(
            {
                "@type": "FAQPage",
                "@id": f"{canonical}#faq",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": f["q"],
                        "acceptedAnswer": {"@type": "Answer", "text": f["a"]},
                    }
                    for f in post["faq"]
                ],
            }
        )
    return {"@context": "https://schema.org", "@graph": graph}


def post_body(post):
    faq_html = ""
    if post.get("faq"):
        items = "".join(
            f"<h3>{esc(f['q'])}</h3><p>{esc(f['a'])}</p>" for f in post["faq"]
        )
        faq_html = f"<h2>Frequently asked questions</h2>{items}"
    tags = " · ".join(esc(t) for t in post.get("tags", []))
    return f"""<article>
<header class="page-head low">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/blog/">Blog</a> / <time datetime="{esc(post["date"])}">{esc(post["date"])}</time></nav>
<h1>{esc(post["title"])}</h1>
<p class="lede">George Sebastian Cucuiet · {tags}</p>
</header>
<div class="content article">
{post["body"]}
{faq_html}
</div>
</article>"""
# Each blog fragment already ends with its own contextual <div class="cta"> conversion
# block, so the generic home-page closing CTA (shell()[2]) is intentionally NOT appended
# here — one topical CTA per post, not two stacked ones. The blog hub (no in-content CTA)
# still appends shell()[2]. The floating audit widget (apply_widget) covers every page.


def blog_hub_body(posts):
    cards = "".join(
        f'<a class="post panel" href="/blog/{p["slug"]}/"><time datetime="{esc(p["date"])}">{esc(p["date"])}</time>'
        f'<h2>{esc(p["title"])}</h2><p>{esc(p["description"])}</p><i>Read the article →</i></a>'
        for p in posts
    )
    return (
        '<section class="page-head low"><h1>Blog</h1>'
        '<p class="lede">Practical notes on AI automation, GEO/AIO and software for small and '
        "mid-sized businesses, written from client work, with sources you can check. "
        "No news reposts, no filler.</p></section>"
        f'<section class="content"><div class="posts">{cards}</div></section>' + shell()[2]
    )


def blog_hub_jsonld(posts):
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Blog",
                "@id": f"{BASE}/blog/",
                "url": f"{BASE}/blog/",
                "name": "GeorgeAI Blog",
                "publisher": {"@id": f"{BASE}/#organization"},
                "isPartOf": {"@id": f"{BASE}/#website"},
                "inLanguage": "en",
                "blogPost": [
                    {"@id": f"{BASE}/blog/{p['slug']}/#article"} for p in posts
                ],
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{BASE}/blog/#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{BASE}/"},
                    {"@type": "ListItem", "position": 2, "name": "Blog"},
                ],
            },
        ],
    }


DE_BASE = "https://georgeai.de"
# The landing at / exists in two languages on two domains (console/landing.html).
LANDING_ALTERNATES = [("en", f"{BASE}/"), ("de", f"{DE_BASE}/"), ("x-default", f"{BASE}/")]
# Repo-owned pages copied verbatim into site/ by deploy.sh (apply_pages). Pages
# that only make sense signed in are not listed.
PAGES_SKIP = {"account"}


class _HeadMeta(HTMLParser):
    """canonical, hreflang alternates and robots noindex, whatever the attribute order."""

    def __init__(self):
        super().__init__()
        self.canonical, self.alternates, self.noindex = None, [], False

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        rel = a.get("rel", "").lower().split()
        if tag == "link" and "canonical" in rel and self.canonical is None:
            self.canonical = a.get("href")
        elif tag == "link" and "alternate" in rel and a.get("hreflang") and a.get("href"):
            self.alternates.append((a["hreflang"], a["href"]))
        elif tag == "meta" and a.get("name", "").lower() == "robots" and "noindex" in a.get("content", "").lower():
            self.noindex = True


def page_urls(pages_dir):
    """(url, priority, alternates) for each indexable repo-owned page whose
    canonical points at itself; hreflang alternates are read from the page."""
    out = []
    if not pages_dir.is_dir():
        return out
    for f in sorted(pages_dir.rglob("index.html")):
        rel = f.parent.relative_to(pages_dir).as_posix()
        if PAGES_SKIP & set(rel.split("/")):
            continue
        url = f"{BASE}/{rel}/" if rel != "." else f"{BASE}/"
        meta = _HeadMeta()
        meta.feed(f.read_text(encoding="utf-8", errors="ignore"))
        if meta.canonical != url or meta.noindex:
            continue
        depth = rel.count("/")
        out.append((url, "0.9" if depth == 1 else "0.7", meta.alternates))
    return out


def sitemap(urls, today):
    """urls: (loc, priority) or (loc, priority, [(hreflang, href), ...])."""
    def entry(u, p, alts=()):
        links = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{h}" href="{esc(a)}"/>' for h, a in alts)
        freq = "weekly" if u.rstrip("/") in (BASE, DE_BASE) else "monthly"
        return (f"\n  <url>\n    <loc>{esc(u)}</loc>\n    <lastmod>{today}</lastmod>\n"
                f"    <changefreq>{freq}</changefreq>\n    <priority>{p}</priority>{links}\n  </url>")
    entries = "".join(entry(*u) for u in urls)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">'
        f"{entries}\n</urlset>\n"
    )


def write_de_files(site, today):
    """georgeai.de serves only the German landing; everything else there is a
    duplicate that canonicalizes to georgeai.dev. nginx serves these two files
    for the .de host (deploy/nginx.conf, map $host $seo_variant)."""
    (site / "sitemap-de.xml").write_text(
        sitemap([(f"{DE_BASE}/", "1.0", LANDING_ALTERNATES)], today), encoding="utf-8")
    robots = site / "robots.txt"
    if robots.is_file():
        text = robots.read_text(encoding="utf-8").replace(
            f"Sitemap: {BASE}/sitemap.xml", f"Sitemap: {DE_BASE}/sitemap.xml")
        (site / "robots-de.txt").write_text(
            text.replace("# georgeai.dev — robots policy", "# georgeai.de — robots policy"), encoding="utf-8")


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit("usage: generate_service_pages.py <georgeai_services.json> <site_dir> [blog_dir]")
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    site = Path(sys.argv[2])
    slugs = {s["name"]: slugify(s["name"]) for s in data["services"]}
    today = date.today().isoformat()

    urls = [(f"{BASE}/", "1.0", LANDING_ALTERNATES), (f"{BASE}/pricing/", "0.9"), (f"{BASE}/services/", "0.9")]
    for svc in data["services"]:
        slug = slugs[svc["name"]]
        canonical = f"{BASE}/services/{slug}/"
        out = site / "services" / slug / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        title = f"{svc['name']} — GeorgeAI"
        out.write_text(
            page_shell(title, meta_desc(svc), canonical, service_body(svc),
                       service_jsonld(svc, slug, canonical), langs="services/"),
            encoding="utf-8",
        )
        urls.append((canonical, "0.8"))

    hub = site / "services" / "index.html"
    hub.write_text(
        page_shell(
            "Services — Python & Django Apps, n8n Automation, CRM/ERP, SEO & AI Consulting | GeorgeAI",
            "All GeorgeAI services: Python, Django and PostgreSQL development, n8n automation, "
            "lead generation, email marketing, CRM/ERP, SEO/GEO/AIO, web design and AI consulting.",
            f"{BASE}/services/",
            hub_body(data, slugs),
            hub_jsonld(data, slugs),
            langs="services/",
        ),
        encoding="utf-8",
    )

    # blog: optional third arg = directory of post fragments (blog/*.html)
    n_posts = 0
    if len(sys.argv) > 3 and Path(sys.argv[3]).is_dir():
        posts = sorted(
            (parse_post(p) for p in Path(sys.argv[3]).glob("*.html")),
            key=lambda p: p["date"],
            reverse=True,
        )
        for post in posts:
            canonical = f"{BASE}/blog/{post['slug']}/"
            out = site / "blog" / post["slug"] / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(
                page_shell(f"{post['title']} | GeorgeAI Blog", post["description"],
                           canonical, post_body(post), post_jsonld(post, canonical), active="/blog/"),
                encoding="utf-8",
            )
            urls.append((canonical, "0.7"))
        if posts:
            (site / "blog" / "index.html").write_text(
                page_shell(
                    "Blog — AI Automation & GEO Notes | GeorgeAI",
                    "Practical, sourced articles on AI automation, GEO/AIO and software "
                    "for small and mid-sized businesses. Written from client work.",
                    f"{BASE}/blog/",
                    blog_hub_body(posts),
                    blog_hub_jsonld(posts),
                    active="/blog/",
                ),
                encoding="utf-8",
            )
            urls.insert(2, (f"{BASE}/blog/", "0.8"))
        n_posts = len(posts)

    # repo-owned pages (pages/ next to the services JSON), e.g. /cinematic/ in 5 languages
    extra = page_urls(Path(sys.argv[1]).resolve().parent / "pages")
    known = {u[0] for u in urls}
    urls.extend(u for u in extra if u[0] not in known)

    (site / "sitemap.xml").write_text(sitemap(urls, today), encoding="utf-8")
    write_de_files(site, today)
    print(f"generated {len(data['services'])} service pages + {n_posts} blog posts + "
          f"sitemap ({len(urls)} urls, {len(extra)} from pages/) + sitemap-de.xml")


if __name__ == "__main__":
    main()
