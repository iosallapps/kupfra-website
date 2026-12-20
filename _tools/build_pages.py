"""Rewrite the shared head, header and footer of every page, and refuse em or en dashes.

    python3 _tools/build_pages.py

Blocks between <!-- build:NAME --> and <!-- /build:NAME --> are regenerated here.
"""
import json
import os
import re
import sys
import html as htmllib

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAIN = "https://kupfra.com/"
APP_STORE = "https://apps.apple.com/app/id6827716801"
PROVIDER_TOKEN = "127986706"
APP_ID = "6827716801"


CAMPAIGN_MAX = 40


def store_link(campaign):
    """App Store link with an App Store Connect campaign token. JSON-LD keeps the plain APP_STORE."""
    assert len(campaign) <= CAMPAIGN_MAX, campaign
    return f"https://apps.apple.com/app/apple-store/id{APP_ID}?pt={PROVIDER_TOKEN}&ct={campaign}&mt=8"


def tracked_link(page):
    """App Store link with campaign tracking, one campaign per page: home-en, support-en, 404,
    guide-tiles-en, guides-ru. A guide page carries its own code (see register_guides)."""
    if page in GUIDE_PAGES:
        return store_link(GUIDE_PAGES[page]["campaign"])
    name = page.removesuffix(".html")
    campaign = {"index": "home-en", "404": "404"}.get(name, f"{name}-en")
    return store_link(campaign)

EMAIL = "iosallapps@gmail.com"
STYLE_VERSION = "20261220a"
FORBIDDEN = ["—", "–", "&mdash;", "&ndash;", "&#8212;", "&#8211;"]

DESC = ("Construction and electrical calculator with a 3D stair designer: cable size, concrete, tiles, roof and more, "
        "with the working shown. Free on iPhone and iPad.")
LASTMOD = "2026-11-15"
# The home page changed with the guides block.
HOME_LASTMOD = "2026-12-20"
ORG = {"@type": "Organization", "name": "Visto Apps", "url": "https://vistoapps.com",
       "founder": {"@type": "Person", "name": "Darius Cirjan"}}

PAGES = {
    "index.html": ("Kupfra: Construction & Electrical Calculator", DESC, ""),
    "support.html": ("Kupfra Support: Unlock, Restore, Units, Contact", "Help with Kupfra: unlock and restore purchases, manage a subscription, "
                     "set units and standards by region, add your logo to client PDFs, and get in touch.", "support.html"),
    "privacy.html": ("Privacy Policy | Kupfra", "How Kupfra handles your data: projects stay on your device, no accounts, and Google and "
                     "RevenueCat handle ads, analytics, crash reports and purchases.", "privacy.html"),
    "terms.html": ("Terms of Use | Kupfra", "The terms for using Kupfra: the free version, ads, subscriptions, the lifetime unlock, "
                   "and why results are estimates, not an electrical or structural sign-off.", "terms.html"),
    "404.html": ("Page not found | Kupfra", "This page does not exist. Go back to Kupfra, the construction and electrical calculator.", None),
}
CRUMBS = {"support.html": "Support", "privacy.html": "Privacy Policy", "terms.html": "Terms of Use"}
SHOTS = ["shot-home", "shot-stair3d", "shot-electrical", "shot-concrete", "shot-cutlist", "shot-pdf", "shot-checks", "shot-cable"]

HEAD = """<meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
    <meta name="apple-itunes-app" content="app-id={app_id}">
    <title>{title}</title>
    <meta name="description" content="{description}">
    <meta name="theme-color" content="#452424" data-scrolled="#0E0C0B">
    <meta name="color-scheme" content="dark">{canonical}{alternates}
    <meta property="og:type" content="{og_type}">
    <meta property="og:locale" content="{locale}">
    <meta property="og:site_name" content="Kupfra">
    <meta property="og:url" content="{url}">
    <meta property="og:title" content="{title}">
    <meta property="og:description" content="{description}">
    <meta property="og:image" content="{domain}og-image.png">
    <meta property="og:image:width" content="1200">
    <meta property="og:image:height" content="630">
    <meta property="og:image:alt" content="The Kupfra app icon next to the words Stairs, cables and concrete, over a lit oak and concrete stair.">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{title}">
    <meta name="twitter:description" content="{description}">
    <meta name="twitter:image" content="{domain}og-image.png">
    <link rel="icon" href="/favicon.ico" sizes="48x48">
    <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">
    <link rel="icon" type="image/png" sizes="16x16" href="/favicon-16.png">
    <link rel="apple-touch-icon" href="/apple-touch-icon.png">
    <link rel="preload" href="/fonts/instrument-serif.woff2" as="font" type="font/woff2" crossorigin>
    <link rel="preload" href="/fonts/inter.woff2" as="font" type="font/woff2" crossorigin>
    <link rel="stylesheet" href="/styles.css?v={style_version}">
    <script>document.documentElement.classList.add("js")</script>"""

HEADER = """<header class="site-header">
        <div class="wrap bar">
            <a class="brand" href="/" aria-label="{home_aria}">
                <img src="/img/app-icon-64.webp" srcset="/img/app-icon-64.webp 1x, /img/app-icon-128.webp 2x" width="32" height="32" alt="">
                <span>Kupfra</span>
            </a>
            <nav class="nav" aria-label="{nav_aria}">
                <ul class="nav-links">
                    <li class="nav-modules"><a href="/#modules">{modules}</a></li>
                    <li><a href="/#calculators">{calculators}</a></li>
                    <li class="nav-stairs"><a href="/#stairs">{stairs}</a></li>
                    <li><a href="/#price">{price}</a></li>
                    <li class="nav-questions"><a href="/#questions">{questions}</a></li>
                    <li><a href="{guides_href}"{guides_current}>{guides}</a></li>
                </ul>
            </nav>
            <a class="badge badge-nav" href="{app_store}"><img src="/img/app-store-black-en-us.svg" width="120" height="40" alt="{badge_alt}"></a>
        </div>
    </header>"""

FOOTER = """<footer class="site-footer">
        <div class="wrap">
            <div class="footer-top">
                <div>
                    <a class="brand" href="/" aria-label="{home_aria}">
                        <img src="/img/app-icon-64.webp" srcset="/img/app-icon-64.webp 1x, /img/app-icon-128.webp 2x" width="32" height="32" alt="" loading="lazy" decoding="async">
                        <span>Kupfra</span>
                    </a>
                    <p class="footer-maker">{maker} <a href="mailto:{email}">{email}</a>.</p>
                </div>
                <nav aria-label="{footer_aria}">
                    <ul class="footer-links">
                        <li><a href="/#modules">{modules}</a></li>
                        <li><a href="/#calculators">{calculators}</a></li>
                        <li><a href="/#price">{price}</a></li>
                        <li><a href="/#questions">{questions}</a></li>
                        <li><a href="{guides_href}">{guides}</a></li>
                        <li><a href="/support.html">{support}</a></li>
                        <li><a href="/privacy.html">{privacy}</a></li>
                        <li><a href="/terms.html">{terms}</a></li>
                        <li><a href="https://vistoapps.com/apps.html">{more_apps}</a></li>
                    </ul>
                </nav>
            </div>
            <div class="footer-small">
                <p>{trademarks}</p>
                <p>{hosting} <a href="mailto:{email}">{email}</a>.</p>
                <p>&copy; 2026 {brand} <span class="footer-visto">{made_by} <a href="https://vistoapps.com">Visto Apps</a>.</span></p>
            </div>
        </div>
    </footer>"""

# The words of the header and footer. A guide language other than English brings its own in the
# "chrome" block of _tools/guides/i18n/<lang>.json; its links still go to the English pages.
CHROME_EN = {
    "locale": "en_US", "home_aria": "Kupfra, home", "nav_aria": "Main", "modules": "Modules",
    "calculators": "Calculators", "stairs": "Stairs", "price": "Free and unlock", "questions": "Questions",
    "guides": "Guides", "badge_alt": "Download Kupfra on the App Store",
    "maker": "Kupfra is made by Visto Apps, the brand of Darius Cirjan. Questions go straight to me:",
    "footer_aria": "Footer", "support": "Support", "privacy": "Privacy", "terms": "Terms",
    "more_apps": "More apps by Visto Apps",
    "trademarks": "iPhone, iPad and App Store are trademarks or service marks of Apple Inc. IEC, BS, NEC, DIN and IRC are named only to say which published guidance Kupfra follows. Kupfra is not affiliated with or endorsed by any standards body.",
    "hosting": "This website is hosted on GitHub Pages by GitHub, Inc. Contact:",
    "brand": "Visto Apps, the brand of Darius Cirjan.", "made_by": "Made by",
}


def render_head(page):
    title, description, path = PAGES[page]
    url = DOMAIN + (path or "")
    canonical = ('\n    <meta name="robots" content="noindex">' if path is None
                 else f'\n    <link rel="canonical" href="{url}">')
    alternates = "" if path is None else (f'\n    <link rel="alternate" hreflang="en" href="{url}">'
                                         f'\n    <link rel="alternate" hreflang="x-default" href="{url}">')
    return HEAD.format(app_id=APP_ID, title=title, description=description, canonical=canonical, alternates=alternates,
                       url=url, domain=DOMAIN, style_version=STYLE_VERSION, og_type="website", locale="en_US")



def faq_items(source):
    items = []
    for m in re.finditer(r"<details>\s*<summary>(.*?)</summary>\s*<div class=\"answer\">(.*?)</div>\s*</details>", source, re.S):
        q = htmllib.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()
        a = htmllib.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
        items.append({"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}})
    return items


def render_ld(page, source):
    title, description, path = PAGES[page]
    if path is None:
        return ""
    graph = []
    if page == "index.html":
        graph.append({
            "@type": "MobileApplication", "@id": DOMAIN + "#app", "name": "Kupfra",
            "alternateName": "Kupfra Construction Calculator", "description": description,
            "url": DOMAIN, "operatingSystem": "iOS 17.0 or later, iPadOS 17.0 or later",
            "applicationCategory": "UtilitiesApplication", "applicationSubCategory": "Construction and electrical calculators",
            "datePublished": "2026-11-13", "inLanguage": "en", "isAccessibleForFree": True,
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            "downloadUrl": APP_STORE, "installUrl": APP_STORE,
            "image": DOMAIN + "img/app-icon-256.webp",
            "screenshot": [DOMAIN + f"img/{s}-600.webp" for s in SHOTS],
            "author": ORG, "publisher": ORG})
        graph.append({"@type": "WebSite", "@id": DOMAIN + "#site", "name": "Kupfra", "url": DOMAIN, "inLanguage": "en", "publisher": ORG})
        faq = faq_items(source)
        if faq:
            graph.append({"@type": "FAQPage", "mainEntity": faq})
    else:
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Kupfra", "item": DOMAIN},
            {"@type": "ListItem", "position": 2, "name": CRUMBS[page], "item": DOMAIN + path}]})
    data = {"@context": "https://schema.org", "@graph": graph}
    return '<script type="application/ld+json">\n' + json.dumps(data, ensure_ascii=False, indent=1) + "\n    </script>"




def replace_block(source, name, body):
    pattern = re.compile(rf"(<!-- build:{name} -->)(.*?)(\s*<!-- /build:{name} -->)", re.S)
    if not pattern.search(source):
        raise SystemExit(f"missing build:{name} block")
    return pattern.sub(lambda m: f"{m.group(1)}\n    {body}{m.group(3)}", source, count=1)


# ---------------------------------------------------------------- guides
#
# How-to guides at /guides/<slug>/ and /<lang>/guides/<local slug>/. Sources:
#   _tools/guides/i18n/<lang>.json   titles, descriptions, slugs, the words around a guide and,
#                                    for a language other than English, the header/footer words
#   _tools/guides/<lang>/<slug>.html the body of one guide, named by its English slug
# Each guide page is written whole from a shell with the same build: regions as every other page,
# then filled like the rest, so header, footer, meta, hreflang, JSON-LD, sitemap and campaign links
# all come from this file. A guide body may use: <p class="guide-answer">, <ol class="guide-steps"
# data-howto="name"> with <li><h3>step</h3><p>text</p></li> (a HowTo in JSON-LD),
# <div class="guide-table"><table>...</table></div>, <p class="guide-formula"> and
# <details class="qa-item"><summary>question</summary><p>answer</p></details> (the FAQPage).
# Links to /guides/<en-slug>/ are rewritten to the guide in the page's language when it exists.

GUIDES_DIR = os.path.join(SITE, "_tools", "guides")
GUIDE_DATE = "2026-12-20"
ORIGIN = DOMAIN.rstrip("/")
esc = lambda text: htmllib.escape(text, quote=True)
APP_ABOUT = {"@type": "MobileApplication", "name": "Kupfra", "url": DOMAIN,
             "applicationCategory": "UtilitiesApplication",
             "operatingSystem": "iOS 17.0 or later, iPadOS 17.0 or later",
             "downloadUrl": APP_STORE, "installUrl": APP_STORE}


def load_guides():
    folder = os.path.join(GUIDES_DIR, "i18n")
    names = sorted(n[:-5] for n in os.listdir(folder) if n.endswith(".json")) if os.path.isdir(folder) else []
    data = {}
    for lang in ["en"] + [n for n in names if n != "en"]:
        path = os.path.join(folder, f"{lang}.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as handle:
                data[lang] = json.load(handle)
    return data


GUIDE_DATA = load_guides()
GUIDE_ORDER = list(GUIDE_DATA["en"]["guides"]) if "en" in GUIDE_DATA else []
GUIDE_PAGES = {}


def chrome(lang):
    return CHROME_EN if lang == "en" else dict(CHROME_EN, **GUIDE_DATA[lang]["chrome"])


def guide_index_page(lang):
    return ("" if lang == "en" else f"{lang}/") + "guides/index.html"


def guide_page(slug, lang):
    meta = GUIDE_DATA.get(lang, {}).get("guides", {}).get(slug)
    if not meta or not os.path.exists(os.path.join(GUIDES_DIR, lang, f"{slug}.html")):
        return None
    return ("" if lang == "en" else f"{lang}/") + f"guides/{meta['slug']}/index.html"


def guide_slugs(lang):
    """The language's guides in its own order (the order of its JSON), English slugs."""
    return [s for s in GUIDE_DATA[lang]["guides"] if s in GUIDE_ORDER and guide_page(s, lang)]


def guide_langs():
    """English first, then every language with at least one written guide."""
    return [lang for lang in GUIDE_DATA if lang == "en" or guide_slugs(lang)]


def register_guides():
    index_alts = {lang: guide_index_page(lang) for lang in guide_langs()}
    for lang in guide_langs():
        data = GUIDE_DATA[lang]
        GUIDE_PAGES[guide_index_page(lang)] = {
            "path": "/" + guide_index_page(lang).removesuffix("index.html"), "lang": lang, "kind": "guides",
            "title": data["index"]["title"], "description": data["index"]["description"],
            "crumb": data["ui"]["crumb_guides"], "alts": index_alts, "campaign": f"guides-{lang}",
        }
    for slug in GUIDE_ORDER:
        alts = {lang: guide_page(slug, lang) for lang in guide_langs() if guide_page(slug, lang)}
        short = GUIDE_DATA["en"]["guides"][slug]["ct"]
        for lang, page in alts.items():
            g = GUIDE_DATA[lang]["guides"][slug]
            GUIDE_PAGES[page] = {
                "path": "/" + page.removesuffix("index.html"), "lang": lang, "kind": "guide", "slug": slug,
                "title": g["title"], "description": g["description"], "crumb": g["h1"], "alts": alts,
                "campaign": f"guide-{short}-{lang}",
            }
    codes = [c for info in GUIDE_PAGES.values() for c in (info["campaign"], info["campaign"] + "-cta")]
    codes += ["home-en", "home-en-hero", "home-en-cta", "support-en", "privacy-en", "terms-en", "404"]
    assert len(codes) == len(set(codes)), "campaign codes repeat"
    assert all(len(c) <= CAMPAIGN_MAX for c in codes), "campaign code too long"


def page_url(page):
    return ORIGIN + GUIDE_PAGES[page]["path"]


def hreflang_pairs(page):
    alts = GUIDE_PAGES[page]["alts"]
    pairs = [(lang, page_url(p)) for lang, p in alts.items()]
    default = alts.get("en", page)
    return pairs + [("x-default", page_url(default))]


def guide_head(page):
    info = GUIDE_PAGES[page]
    url = page_url(page)
    links = "".join(f'\n    <link rel="alternate" hreflang="{code}" href="{href}">' for code, href in hreflang_pairs(page))
    return HEAD.format(app_id=APP_ID, title=esc(info["title"]), description=esc(info["description"]),
                       canonical=f'\n    <link rel="canonical" href="{url}">', alternates=links, url=url,
                       domain=DOMAIN, style_version=STYLE_VERSION,
                       og_type="article" if info["kind"] == "guide" else "website",
                       locale=chrome(info["lang"])["locale"])


def guide_ui(lang):
    return GUIDE_DATA[lang]["ui"]


ARROW = ('<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" focusable="false">'
         '<path d="M3 8h9M8.5 4.5 12 8l-3.5 3.5" fill="none" stroke="currentColor" stroke-width="1.6" '
         'stroke-linecap="round" stroke-linejoin="round"/></svg>')


def guide_cards(lang, slugs, level, pad=16):
    data = GUIDE_DATA[lang]
    cards = []
    for slug in slugs:
        g = data["guides"][slug]
        cards.append(f'<a class="guide-card" href="{GUIDE_PAGES[guide_page(slug, lang)]["path"]}">'
                     f'<{level}>{esc(g["h1"])}</{level}><p>{esc(g["card"])}</p>'
                     f'<span class="guide-more" aria-hidden="true">{esc(data["ui"]["read"])}{ARROW}</span></a>')
    inner = "\n".join(" " * (pad + 4) + c for c in cards)
    return f'<div class="guide-cards">\n{inner}\n{" " * pad}</div>'


def guides_teaser(lang):
    """The guides block on the English home page."""
    u = guide_ui(lang)
    return (
        '<section class="section guides-teaser" id="guides" aria-labelledby="guides-title">\n'
        '            <div class="wrap">\n'
        '                <div class="section-intro">\n'
        f'                    <h2 id="guides-title">{esc(u["teaser_h2"])}</h2>\n'
        f'                    <p class="guides-lede">{esc(u["teaser_lede"])}</p>\n'
        '                </div>\n'
        f'                {guide_cards(lang, guide_slugs(lang), "h3")}\n'
        f'                <p class="guides-all"><a href="{GUIDE_PAGES[guide_index_page(lang)]["path"]}">{esc(u["teaser_all"])}</a></p>\n'
        '            </div>\n'
        '        </section>'
    )


def localize_guide_links(body, lang):
    def fix(match):
        page = guide_page(match.group(1), lang)
        return f'href="{GUIDE_PAGES[page]["path"]}{match.group(2) or ""}"' if page else match.group(0)
    return re.sub(r'href="/guides/([a-z0-9-]+)/(#[^"]*)?"', fix, body)


def expand_faq(body):
    """<details class="qa-item"><summary>Q</summary><p>A</p></details> into the home page's FAQ
    markup, so the guide FAQ looks like the one on the home page."""
    body = body.replace('<div class="qa">', '<div class="faq">')
    return re.sub(r'<details class="qa-item">\s*<summary>(.*?)</summary>\s*(<p>.*?</p>)\s*</details>',
                  lambda m: ('<details class="qa-item">\n'
                             f'                        <summary>{m.group(1).strip()}</summary>\n'
                             f'                        <div class="answer">{m.group(2)}</div>\n'
                             '                    </details>'), body, flags=re.S)


def guide_lang_list(page):
    info = GUIDE_PAGES[page]
    u = guide_ui(info["lang"])
    items = [f'<li><a href="{GUIDE_PAGES[p]["path"]}" hreflang="{code}" lang="{code}">{esc(GUIDE_DATA[code]["ui"]["lang_self"])}</a></li>'
             for code, p in info["alts"].items() if code != info["lang"]]
    if not items:
        return ""
    return (f'<nav class="guide-langs" aria-label="{esc(u["langs_aria"])}"><span>{esc(u["langs_label"])}</span>'
            f'<ul>{"".join(items)}</ul></nav>')


def guide_crumbs(page):
    info = GUIDE_PAGES[page]
    items = [("Kupfra", "/")]
    if info["kind"] == "guide":
        items.append((guide_ui(info["lang"])["crumb_guides"], GUIDE_PAGES[guide_index_page(info["lang"])]["path"]))
    return items + [(info["crumb"], info["path"])]


def guide_cta(page):
    info = GUIDE_PAGES[page]
    u, c = guide_ui(info["lang"]), chrome(info["lang"])
    return (
        '            <section class="guide-cta" aria-labelledby="guide-cta-title">\n'
        f'                <h2 id="guide-cta-title">{esc(u["cta_h2"])}</h2>\n'
        f'                <p>{esc(u["cta_lede"])}</p>\n'
        f'                <a class="badge" href="{esc(store_link(info["campaign"] + "-cta"))}"><img src="/img/app-store-black-en-us.svg" width="135" height="45" alt="{esc(c["badge_alt"])}"></a>\n'
        f'                <p class="small">{esc(u["cta_req"])}</p>\n'
        '            </section>\n'
    )


def guide_article(page):
    info = GUIDE_PAGES[page]
    lang = info["lang"]
    u = guide_ui(lang)
    crumbs = guide_crumbs(page)
    crumb_html = "".join(
        f'<li><a href="{href}">{esc(name)}</a></li>' if i < len(crumbs) - 1 else f'<li aria-current="page">{esc(name)}</li>'
        for i, (name, href) in enumerate(crumbs))
    out = f'            <nav class="crumbs" aria-label="{esc(u["crumb_aria"])}"><ol>{crumb_html}</ol></nav>\n'
    if info["kind"] == "guides":
        data = GUIDE_DATA[lang]["index"]
        return (out +
                '            <div class="guide-head">\n'
                f'                <h1>{esc(data["h1"])}</h1>\n'
                f'                <p class="lede">{esc(data["lede"])}</p>\n'
                f'                {guide_lang_list(page)}\n'
                '            </div>\n'
                f'            {guide_cards(lang, guide_slugs(lang), "h2", 12)}\n'
                + guide_cta(page))
    g = GUIDE_DATA[lang]["guides"][info["slug"]]
    with open(os.path.join(GUIDES_DIR, lang, f"{info['slug']}.html"), encoding="utf-8") as handle:
        body = expand_faq(localize_guide_links(handle.read().strip(), lang))
    others = [s for s in guide_slugs(lang) if s != info["slug"]]
    related = ""
    if others:
        related = ('            <section class="guide-related" aria-labelledby="guide-more-title">\n'
                   f'                <h2 id="guide-more-title">{esc(u["more"])}</h2>\n'
                   f'                {guide_cards(lang, others, "h3")}\n'
                   '            </section>\n')
    return (out +
            '            <div class="guide-head">\n'
            f'                <h1>{esc(g["h1"])}</h1>\n'
            f'                <p class="guide-date">{esc(u["updated"])} <time datetime="{GUIDE_DATE}">{esc(u["date"])}</time></p>\n'
            f'                {guide_lang_list(page)}\n'
            '            </div>\n'
            '            <div class="guide-body">\n'
            f'            {body}\n'
            '            </div>\n'
            + guide_cta(page) + related)


def guide_shell(page):
    """A complete guide page with empty build: regions; fill() writes them."""
    lang = GUIDE_PAGES[page]["lang"]
    empty = lambda name: f"    <!-- build:{name} -->\n    <!-- /build:{name} -->\n"
    return (
        '<!DOCTYPE html>\n'
        f'<html lang="{lang}">\n'
        '<head>\n' + empty("head") + empty("ld") + '</head>\n'
        '<body>\n'
        f'    <a class="skip-link" href="#main">{esc(guide_ui(lang)["skip"])}</a>\n\n'
        + empty("header") +
        '\n    <main id="main" class="guide-main">\n'
        '        <article class="wrap guide">\n'
        f'{guide_article(page)}'
        '        </article>\n'
        '    </main>\n\n'
        + empty("footer") +
        '    <script src="/site.js" defer></script>\n'
        '</body>\n'
        '</html>\n'
    )


def plain_text(markup):
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", markup))).strip()


def guide_jsonld(page):
    info = GUIDE_PAGES[page]
    lang = info["lang"]
    url = page_url(page)
    crumbs = [{"@type": "ListItem", "position": i + 1, "name": name, "item": ORIGIN + href}
              for i, (name, href) in enumerate(guide_crumbs(page))]
    graph = []
    if info["kind"] == "guides":
        graph.append({
            "@type": "CollectionPage", "@id": url + "#page", "url": url, "name": info["title"],
            "description": info["description"], "inLanguage": lang, "publisher": ORG,
            "mainEntity": {"@type": "ItemList", "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "url": page_url(guide_page(s, lang)),
                 "name": GUIDE_DATA[lang]["guides"][s]["h1"]} for i, s in enumerate(guide_slugs(lang))]},
        })
    else:
        with open(os.path.join(GUIDES_DIR, lang, f"{info['slug']}.html"), encoding="utf-8") as handle:
            markup = handle.read()
        graph.append({
            "@type": "Article", "@id": url + "#article", "headline": info["crumb"],
            "description": info["description"], "inLanguage": lang, "datePublished": GUIDE_DATE,
            "dateModified": GUIDE_DATE, "mainEntityOfPage": url, "image": DOMAIN + "og-image.png",
            "author": ORG, "publisher": ORG, "about": APP_ABOUT,
        })
        for name, steps in re.findall(r'<ol class="guide-steps" data-howto="([^"]+)">(.*?)</ol>', markup, re.S):
            items = []
            for i, li in enumerate(re.findall(r"<li>(.*?)</li>", steps, re.S), 1):
                title = re.search(r"<h3>(.*?)</h3>", li, re.S)
                items.append({"@type": "HowToStep", "position": i, "name": plain_text(title.group(1)),
                              "text": plain_text(re.sub(r"<h3>.*?</h3>", "", li, flags=re.S))})
            graph.append({"@type": "HowTo", "name": htmllib.unescape(name), "inLanguage": lang, "step": items})
        faq = [{"@type": "Question", "name": plain_text(q), "acceptedAnswer": {"@type": "Answer", "text": plain_text(a)}}
               for q, a in re.findall(r'<details class="qa-item">\s*<summary>(.*?)</summary>\s*<p>(.*?)</p>\s*</details>', markup, re.S)]
        if faq:
            graph.append({"@type": "FAQPage", "@id": url + "#faq", "inLanguage": lang, "mainEntity": faq})
    graph.append({"@type": "BreadcrumbList", "itemListElement": crumbs})
    body = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1)
    return '<script type="application/ld+json">\n' + body.replace("</", "<\\/") + "\n    </script>"


def write_llms_guides():
    """The Guides block of llms.txt, rewritten from the guide list on every build."""
    path = os.path.join(SITE, "llms.txt")
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    text = re.sub(r"\n## Guides\n.*?(?=\n## |\Z)", "", text, flags=re.S).rstrip("\n") + "\n"
    lines = ["## Guides", f"- [{GUIDE_DATA['en']['index']['h1']}]({page_url(guide_index_page('en'))})"]
    lines += [f"- [{GUIDE_DATA['en']['guides'][s]['h1']}]({page_url(guide_page(s, 'en'))})" for s in guide_slugs("en")]
    for lang in guide_langs()[1:]:
        lines.append(f"- [{GUIDE_DATA[lang]['index']['h1']} ({GUIDE_DATA[lang]['ui']['lang_self']})]"
                     f"({page_url(guide_index_page(lang))})")
        lines += [f"  - [{GUIDE_DATA[lang]['guides'][s]['h1']}]({page_url(guide_page(s, lang))})" for s in guide_slugs(lang)]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text + "\n" + "\n".join(lines) + "\n")


def write_sitemap():
    rows = []
    for page, (title, description, path) in PAGES.items():
        if path is None:
            continue
        url = DOMAIN + path
        lastmod = HOME_LASTMOD if page == "index.html" else LASTMOD
        rows.append(f'    <url><loc>{url}</loc><lastmod>{lastmod}</lastmod>'
                    f'<xhtml:link rel="alternate" hreflang="en" href="{url}"/>'
                    f'<xhtml:link rel="alternate" hreflang="x-default" href="{url}"/></url>')
    for page in GUIDE_PAGES:
        links = "".join(f'<xhtml:link rel="alternate" hreflang="{code}" href="{href}"/>'
                        for code, href in hreflang_pairs(page))
        rows.append(f'    <url><loc>{page_url(page)}</loc><lastmod>{GUIDE_DATE}</lastmod>{links}</url>')
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
           'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n")
    with open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8") as handle:
        handle.write(xml)


register_guides()


def guides_href(page):
    lang = GUIDE_PAGES[page]["lang"] if page in GUIDE_PAGES else "en"
    return GUIDE_PAGES[guide_index_page(lang)]["path"]


def fill(page, source, head, ld, words):
    source = re.sub(r"\n?\s*<script type=\"application/ld\+json\">.*?</script>", "", source, flags=re.S)
    if "<!-- build:ld -->" not in source:
        source = source.replace("</head>", "    <!-- build:ld -->\n    <!-- /build:ld -->\n</head>", 1)
    source = replace_block(source, "ld", ld)
    source = replace_block(source, "head", head)
    current = ' aria-current="page"' if page in GUIDE_PAGES and GUIDE_PAGES[page]["kind"] == "guides" else ""
    words = dict(words, guides_href=guides_href(page), guides_current=current, email=EMAIL)
    source = replace_block(source, "header", HEADER.format(app_store=tracked_link(page), **words))
    source = replace_block(source, "footer", FOOTER.format(**words))
    if "<!-- build:guides-teaser -->" in source:
        source = replace_block(source, "guides-teaser", guides_teaser("en").strip())
    for dash in FORBIDDEN:
        if dash in source:
            sys.exit(f"{page}: contains a forbidden dash {dash!r}")
    with open(os.path.join(SITE, page), "w", encoding="utf-8") as handle:
        handle.write(source)
    print("built", page)


def main():
    for page in PAGES:
        with open(os.path.join(SITE, page), encoding="utf-8") as handle:
            source = handle.read()
        fill(page, source, render_head(page), render_ld(page, source), CHROME_EN)
    for page in GUIDE_PAGES:
        os.makedirs(os.path.dirname(os.path.join(SITE, page)), exist_ok=True)
        fill(page, guide_shell(page), guide_head(page), guide_jsonld(page), chrome(GUIDE_PAGES[page]["lang"]))
    write_sitemap()
    write_llms_guides()


if __name__ == "__main__":
    main()
