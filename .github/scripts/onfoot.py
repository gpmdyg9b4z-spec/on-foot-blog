"""Shared helpers for the On Foot build scripts: site constants, post chrome
(navigation bar, meta tags) and the theme/location vocabularies used by the index."""

import html
import os
import re

SITE_URL = "https://gpmdyg9b4z-spec.github.io/on-foot-blog"
SITE_NAME = "On Foot"
SITE_TITLE = "On Foot — Photographs and the Stories Behind Them"
TAGLINE = "Photographs and the stories behind them, found on foot"
SITE_DESCRIPTION = ("Photographs by Sergio Amiti, a London-based editorial photographer, and the stories behind them, "
                    "with an archive of notes from guided walks.")
INSTAGRAM = "https://www.instagram.com/sergioamiti/"
GOATCOUNTER = "https://on-foot-blog.goatcounter.com/count"
MODEL = "claude-opus-5-5"


def site_bar(root: str = "", current: str = "") -> str:
    """The bar at the top of every page; assets/site.css styles it. root is "../" for posts.
    current is "home", "seen-in", "about" or "" (a post). On the homepage the name is the h1."""
    here = lambda page: ' aria-current="page"' if page == current else ""
    tag = "h1" if current == "home" else "div"
    return (f'<div class="site-bar"><{tag} class="site-name"><a href="{root}index.html"{here("home")}>On <em>Foot</em></a></{tag}>'
            f'<nav class="site-links" aria-label="Site"><a href="{root}seen-in.html"{here("seen-in")}>Seen in</a>'
            f'<a href="{root}about.html"{here("about")}>About</a></nav></div>')


def site_foot(root: str = "", current: str = "") -> str:
    """The end of every page's footer: the site's menu, then its line. root and current as in site_bar."""
    here = lambda page: ' aria-current="page"' if page == current else ""
    return (f'<div class="site-foot"><nav class="foot-links" aria-label="Footer">'
            f'<a href="{root}index.html"{here("home")}>All posts</a>'
            f'<a href="{root}seen-in.html"{here("seen-in")}>Seen in</a>'
            f'<a href="{root}about.html"{here("about")}>About</a>'
            f'<a href="#top">Back to top &uarr;</a></nav>'
            f'{TAGLINE} · Est. 2026 · <a href="{INSTAGRAM}">Instagram</a></div>')


def site_counter(root: str = "") -> str:
    """The visitor counter, the last thing in every page: clicks on Getty links, then GoatCounter itself."""
    return (f'<script src="{root}assets/getty-clicks.js" defer></script>\n'
            f'<script data-goatcounter="{GOATCOUNTER}" async src="https://gc.zgo.at/count.js"></script>\n')


_COUNTER = re.compile(r'<script [^>]*(?:getty-clicks\.js|data-goatcounter=)[^>]*></script>\n?')


def set_counter(page: str, root: str = "") -> str:
    """Write (or refresh) the visitor counter just before </body>, once."""
    head, end, tail = _COUNTER.sub("", page).rpartition("</body>")
    return head + site_counter(root) + end + tail if end else page


_BAR = re.compile(r'<div class="site-bar">.*?</nav></div>', re.S)
_FOOT = re.compile(r'<div class="site-foot">.*?</div>', re.S)


def set_bar_and_foot(page: str, root: str = "", current: str = "") -> str:
    """Refresh the bar and the footer line in a page that already has them."""
    page = _BAR.sub(lambda m: site_bar(root, current), page, count=1)
    return _FOOT.sub(lambda m: site_foot(root, current), page, count=1)


def post_footer(page: str) -> str:
    """A post's footer: its own notes, then the site's line."""
    m = re.search(r"<footer[^>]*>(.*?)</footer>", page, re.S)
    if not m or "site-foot" in m.group(1):
        return page
    notes = re.sub(r'<div class="footer-links">.*?</div>', "", m.group(1), flags=re.S)
    notes = re.sub(r"<span>\s*ON FOOT[^<]*</span>\s*(·|&middot;|—|&mdash;)?\s*", "", notes, count=1)
    notes = re.sub(re.escape(TAGLINE) + r"\s*(·\s*Est\. 2026)?\s*", "", notes)
    notes = re.sub(r"^(\s|<br\s*/?>)+|(\s|<br\s*/?>)+$", "", notes)
    notes = notes[:1].upper() + notes[1:]
    notes = f'  <div class="post-notes">\n  {notes}\n  </div>\n' if notes else ""
    return page[:m.start()] + f"<footer>\n{notes}  {site_foot()}\n</footer>" + page[m.end():]


def trim_description(text: str, limit: int = 170) -> str:
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", "", text)).split())
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(",;:—–- ") + "…"


def meta_tags(slug: str, title: str, description: str) -> str:
    e = lambda t: html.escape(t, quote=True)
    url = f"{SITE_URL}/_posts/{slug}.html"
    d = trim_description(description)
    tags = [
        f'<meta name="description" content="{e(d)}">',
        f'<link rel="canonical" href="{url}">',
        f'<meta property="og:site_name" content="{SITE_NAME}">',
        '<meta property="og:type" content="article">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:description" content="{e(d)}">',
        f'<meta property="og:url" content="{url}">',
        '<meta property="og:locale" content="en_GB">',
        '<meta name="twitter:card" content="summary">',
    ]
    return "\n".join(tags)


def finalise_post(slug: str, page: str, description: str) -> str:
    """Make a generated page conform to the site: shared stylesheet, nav bar,
    en-GB language tag and meta/Open Graph tags. Safe to run more than once."""
    if 'href="../assets/post.css"' not in page:
        page = re.sub(r"(</title>\n?)", r'\1<link rel="stylesheet" href="../assets/post.css">\n', page, count=1)
    page = re.sub(r'<html lang="en">', '<html lang="en-GB">', page, count=1)
    if 'href="../assets/site.css"' not in page:
        page = page.replace("</head>", '<link rel="stylesheet" href="../assets/site.css">\n</head>', 1)
    page = re.sub(r'<(nav|div) class="home-nav">.*?</\1>\n?', "", page, flags=re.S)
    if not _BAR.search(page):
        page = re.sub(r"(<body[^>]*>\n?)", lambda m: m.group(1) + site_bar("../") + "\n", page, count=1)
    page = re.sub(r'(<meta property="og:site_name" content=")[^"]*"', lambda m: f'{m.group(1)}{SITE_NAME}"', page, count=1)
    page = page.replace("<span>ON FOOT — WALKING TOUR NOTES</span>", "<span>ON FOOT</span>")
    page = page.replace("Notes from the street, the square and the river's edge", TAGLINE)
    page = set_bar_and_foot(post_footer(page), "../")
    page = set_counter(page, "../")
    if 'name="description"' not in page:
        title_m = re.search(r"<title>(.*?)</title>", page, re.S)
        title = html.unescape(title_m.group(1).strip()) if title_m else slug
        page = re.sub(r"(<title>.*?</title>\n?)", lambda m: m.group(1) + meta_tags(slug, title, description) + "\n",
                      page, count=1, flags=re.S)
    return page


PHOTOGRAPHER = "Sergio Amiti"
GETTY_LICENCE = "https://www.gettyimages.com/eula"   # Getty's content licence agreement
_FIGURE = re.compile(r'<figure class="photo[^"]*"[^>]*>(.*?)</figure>', re.S)
_LICENCE_BLOCK = re.compile(r'<script type="application/ld\+json" id="photo-licences">.*?</script>\n?', re.S)


def photo_objects(slug: str, page: str, year: str) -> list:
    """schema.org ImageObjects for a post's photos, so Google Images can show them as
    licensable. A photo linked to Getty gets licence fields pointing at its Getty page;
    one without a link gets creator and copyright only."""
    objs = []
    for fig in _FIGURE.finditer(page):
        body = fig.group(1)
        src = re.search(r'<img [^>]*?src="([^"]+)"', body)
        if not src:
            continue
        path = src.group(1)
        url = f"{SITE_URL}/{path[3:]}" if path.startswith("../") else (
            path if path.startswith("http") else f"{SITE_URL}/_posts/{path}")
        obj = {"@type": "ImageObject", "contentUrl": html.unescape(url),
               "creator": {"@type": "Person", "name": PHOTOGRAPHER},
               "copyrightNotice": f"© {year} {PHOTOGRAPHER}"}
        getty = re.search(r'<a class="photo-licence" href="(https://www\.gettyimages\.[a-z.]+/[^"]+)"', body)
        if getty:
            credit = re.search(r'<span class="photo-credit">([^<]+)</span>', body)
            obj.update({"license": GETTY_LICENCE,
                        "acquireLicensePage": html.unescape(getty.group(1)),
                        "creditText": html.unescape(credit.group(1)).strip() if credit
                        else f"{PHOTOGRAPHER} / Getty Images"})
        objs.append(obj)
    return objs


def set_photo_licences(slug: str, page: str, year: str):
    """Write (or refresh) the post's photo-licences JSON-LD block just before </head>.
    Returns (page, number of photos, number with licence fields)."""
    import json
    objs = photo_objects(slug, page, year)
    page = _LICENCE_BLOCK.sub("", page)
    if objs:
        data = {"@context": "https://schema.org", "@graph": objs}
        text = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
        block = f'<script type="application/ld+json" id="photo-licences">\n{text}\n</script>\n'
        page = page.replace("</head>", block + "</head>", 1)
    return page, len(objs), sum("acquireLicensePage" in o for o in objs)


def strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else ""
        if text.rstrip().endswith("```"):
            text = text.rstrip()[:-3]
    return text.strip()


def index_vocabulary(index_html: str):
    """Return the location and theme filter values already on the index page."""
    locs = re.findall(r'data-filter="location" data-value="([^"]+)">([^<]+)</button>', index_html)
    themes = re.findall(r'data-filter="theme" data-value="([^"]+)">([^<]+)</button>', index_html)
    return locs, themes


# ─── Vocabularies ────────────────────────────────────────────────
# Codes are stored in each post's walk-meta block; labels are what readers see.
# Add new codes here; an unknown code still works and is shown title-cased.

THEMES = {
    "architecture": "Architecture",
    "regeneration": "Housing & regeneration",
    "industry": "Industry & trade",
    "water": "Rivers & coast",
    "nature": "Nature & gardens",
    "faith": "Faith",
    "migration": "Migration",
    "war": "War & conflict",
    "ancient": "Roman & ancient",
    "medieval": "Medieval & Tudor",
    "science": "Science & engineering",
    "arts": "Arts, books & film",
    "empire": "Empire",
    "activism": "Protest & community",
    "food": "Food & drink",
}

# What a post is. A post with no "kind" in its walk-meta block is a guided walk.
# "self-guided" is a walk done from a published route, app or itinerary with no guide.
KINDS = {
    "walk": "Guided walks",
    "self-guided": "Self-guided walks",
    "place": "Places",
    "event": "Events",
    "essay": "Photo stories",
}
DEFAULT_KIND = "walk"

SERIES = {
    "open-house": "Open House",
    "lfa": "London Festival of Architecture",
    "open-city": "Open City tours",
    "free-tours": "Free walking tours",
}

PLACES = {
    "london/central": "Central", "london/n": "North", "london/nw": "North-west",
    "london/e": "East", "london/se": "South-east", "london/sw": "South-west", "london/w": "West",
    "uk/sussex": "East Sussex", "uk/essex": "Essex",
}


def label(vocab: dict, code: str) -> str:
    return vocab.get(code) or code.split("/")[-1].replace("-", " ").title()


def read_walk_meta(page: str):
    """Return the JSON walk-meta block embedded in a post, or None."""
    import json
    m = re.search(r'<script type="application/json" id="walk-meta">(.*?)</script>', page, re.S)
    return json.loads(m.group(1)) if m else None


def walk_meta_block(meta: dict) -> str:
    import json
    return ('<script type="application/json" id="walk-meta">\n'
            + json.dumps(meta, ensure_ascii=False, indent=1) + "\n</script>\n")
