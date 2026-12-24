#!/usr/bin/env python3
"""
Build the site from the posts.

Each post carries a <script type="application/json" id="walk-meta"> block with its
date, place, themes, series and card text. From those this script:
  1. writes index.html from .github/templates/index.html (featured photos from
     _data/homepage.json, cards, filters, counts);
  2. writes a "More from On Foot" block (previous/next and related posts) at the foot of each post;
  3. makes sure each post has the shared stylesheet, nav bar and meta tags;
  4. writes seen-in.html from _data/seen-in.json and .github/templates/seen-in.html.

Run from the repo root:  python .github/scripts/build_site.py
It is safe to run repeatedly; it only rewrites files whose content changes.
"""

import glob
import html
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(__file__))
from make_variants import dims  # noqa: E402
from onfoot import (DEFAULT_KIND, GETTY_LICENCE, INSTAGRAM, KINDS, PHOTOGRAPHER, PLACE_GROUPS, PLACES, SERIES, SITE_DESCRIPTION,  # noqa: E402
                    SITE_NAME, SITE_TITLE, SITE_URL, STORY_KINDS, TAGLINE, THEMES, finalise_post, label, read_walk_meta, set_photo_licences)

TEMPLATE = ".github/templates/index.html"
HOMEPAGE = "_data/homepage.json"
SEEN_IN = "_data/seen-in.json"
SEEN_TEMPLATE = ".github/templates/seen-in.html"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
e = lambda t: html.escape(t or "", quote=True)
warnings = []


unlinked = []   # (slug, photos without a Getty link, photos)


def load_walks():
    walks = []
    for path in sorted(glob.glob("_posts/*.html")):
        slug = os.path.basename(path)[:-5]
        if slug == "index":
            continue
        page = open(path, encoding="utf-8").read()
        if 'http-equiv="refresh"' in page:   # a removed post: its address only redirects
            continue
        meta = read_walk_meta(page)
        if meta is None:
            side = f"_data/{slug}.json"
            if os.path.exists(side):
                meta = json.load(open(side, encoding="utf-8")).get("walk_meta")
        if meta is None:
            warnings.append(f"{slug}: no walk-meta block — shown with defaults; add one to place it properly.")
            h1 = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)
            sub = re.search(r'<div class="header-sub">(.*?)</div>', page, re.S)
            meta = {"date": "1900-01-01", "place": "", "location_label": "", "themes": [], "series": [],
                    "title_html": re.sub(r"\s*<br\s*/?>\s*", " ", h1.group(1)).strip() if h1 else slug,
                    "subtitle": html.unescape(re.sub(r"<[^>]+>", "", sub.group(1))).strip() if sub else "",
                    "excerpt": "", "search": ""}
        meta["slug"] = slug
        meta["kind"] = meta.get("kind") or DEFAULT_KIND
        meta["lead_photo"] = lead_photo(slug, page)
        meta["cover"] = cover_figure(page)
        photos, linked = page.count('<figure class="photo'), page.count('class="photo-licence"')
        if photos > linked:
            unlinked.append((slug, photos - linked, photos))
        meta["title_html"] = re.sub(r"\s*<br\s*/?>\s*", " ", meta.get("title_html", slug))
        walks.append(meta)
    for side in glob.glob("_data/*.json"):
        slug = os.path.basename(side)[:-5]
        if not os.path.exists(f"_posts/{slug}.html") and "walk_meta" in json.load(open(side, encoding="utf-8")):
            warnings.append(f"{slug}: card data saved in {side} but the post isn't in _posts/ — not listed.")
    walks.sort(key=lambda w: (w["date"], w["slug"]), reverse=True)
    return walks


def lead_photo(slug, page):
    """The post's first photo, for its homepage card: (src, alt), preferring images/<slug>/card.jpg."""
    m = re.search(r'<figure class="photo[^"]*"[^>]*>\s*<img src="\.\./(images/[^"]+)"[^>]*? alt="([^"]*)"', page)
    if not m:
        return None
    card = f"images/{slug}/card.jpg"
    return (card if os.path.exists(card) else m.group(1)), m.group(2)


def cover_figure(page):
    """The post's first photo at full size, for the homepage: src, alt and Getty ID ("" if it has none)."""
    m = re.search(r'<figure class="photo[^"]*"([^>]*)>\s*<img src="\.\./(images/[^"]+)"[^>]*? alt="([^"]*)"', page)
    if not m:
        return None
    getty = re.search(r'data-getty="(\d+)"', m.group(1))
    return {"src": m.group(2), "alt": m.group(3), "getty": getty.group(1) if getty else ""}


def fmt_date(iso):
    y, m, d = iso.split("-")
    return int(d), f"{MONTHS[int(m) - 1]} {y}"


def card_html(w):
    day, monthyear = fmt_date(w["date"])
    tags = '<span class="tag tag-kind">Self-guided</span>' if w["kind"] == "self-guided" else ""
    tags += "".join(f'<span class="tag">{e(label(THEMES, t))}</span>' for t in w.get("themes", []))
    photo = w.get("lead_photo")
    thumb = (f'\n        <img class="post-thumb" src="{photo[0]}" alt="" loading="lazy" width="480" height="320">'
             if photo else "")
    cls = "post-card has-photo" if photo else "post-card"
    return f'''      <a class="{cls}" href="_posts/{w["slug"]}.html" data-kind="{e(w["kind"])}" data-place="{e(w.get("place"))}" data-themes="{e(" ".join(w.get("themes", [])))}" data-series="{e(" ".join(w.get("series", [])))}" data-search="{e(w.get("search", "").lower())}">
        <div class="post-date"><span class="date-day">{day}</span><span class="date-monthyear">{monthyear}</span></div>{thumb}
        <div class="post-body">
          <div class="post-location-label">{e(w.get("location_label"))}</div>
          <h2 class="post-title">{w["title_html"]}</h2>
          <div class="post-subtitle">{e(w.get("subtitle"))}</div>
          <div class="post-excerpt">{e(w.get("excerpt"))}</div>
          <div class="post-meta">{tags}<span class="read-link">Read &rarr;</span></div>
        </div>
      </a>'''


def featured_html(walks):
    """The large photographs at the top of the homepage: the cover of each post named in _data/homepage.json."""
    by_slug = {w["slug"]: w for w in walks}
    figs = []
    for slug in json.load(open(HOMEPAGE, encoding="utf-8"))["featured"]:
        w = by_slug.get(slug)
        c = w and w["cover"]
        if not c or not os.path.exists(c["src"]):
            warnings.append(f"{slug}: named in {HOMEPAGE} but has no post or no cover photo; left out.")
            continue
        width, height = dims(c["src"])
        ratio = round(width / height, 3)
        small = c["src"][:-4] + "-800.jpg"
        srcset = ""
        if os.path.exists(small):
            srcset = (f' srcset="{small} {dims(small)[0]}w, {c["src"]} {width}w"'
                      f' sizes="(max-width: 720px) 100vw, min(100vw - 4rem, 1200px, (100vh - 190px) * {ratio})"')
        first = not figs
        url = f"_posts/{slug}.html"
        licence = (f'\n      <a class="feature-licence" href="https://www.gettyimages.com/detail/{c["getty"]}">Licence on Getty Images</a>'
                   if c["getty"] else "")
        figs.append(f'''  <figure class="feature" style="--ratio: {ratio}">
    <a class="feature-photo" href="{url}" tabindex="-1"><img src="{c["src"]}"{srcset} alt="{c["alt"]}" {'fetchpriority="high"' if first else 'loading="lazy"'} width="{width}" height="{height}"></a>
    <figcaption>
      <span class="feature-place">{e(w.get("location_label"))}</span>
      <a class="feature-title" href="{url}">{w["title_html"]}</a>{licence}
    </figcaption>
  </figure>''')
    if not figs:
        return ""
    return '<section class="features" aria-label="Featured photographs">\n' + "\n".join(figs) + "\n</section>\n"


def og_image(walks):
    """Share picture for the homepage: the first featured photo."""
    by_slug = {w["slug"]: w for w in walks}
    for slug in json.load(open(HOMEPAGE, encoding="utf-8"))["featured"]:
        c = by_slug.get(slug, {}).get("cover")
        if c and os.path.exists(c["src"]):
            w, h = dims(c["src"])
            return (f'<meta property="og:image" content="{SITE_URL}/{c["src"]}">\n'
                    f'<meta property="og:image:width" content="{w}">\n<meta property="og:image:height" content="{h}">\n'
                    f'<meta property="og:image:alt" content="{c["alt"]}">\n')
    return ""


def button(filter_, value, text, n, active=False):
    cls = "filter-btn active" if active else "filter-btn"
    return f'          <button class="{cls}" data-filter="{filter_}" data-value="{e(value)}"><span>{e(text)}</span><span class="n">{n}</span></button>'


def filters_html(walks):
    total = len(walks)
    kinds = Counter(w["kind"] for w in walks)
    out = ['      <div class="sidebar-section">', '        <span class="sidebar-label">Kind</span>',
           '        <div class="filter-buttons">', button("kind", "", "Everything", total, True)]
    out += [button("kind", k, label(KINDS, k), kinds[k])
            for k in list(KINDS) + sorted(set(kinds) - set(KINDS)) if kinds[k]]
    out += ["        </div>", "      </div>"]
    places = Counter(w.get("place", "") for w in walks)
    groups = Counter(p.split("/")[0] for p in places.elements() if p)
    out += ['      <div class="sidebar-section">', '        <span class="sidebar-label">Where</span>',
           '        <div class="filter-buttons">', button("place", "", "Everywhere", total, True)]
    for g in list(PLACE_GROUPS) + sorted(set(groups) - set(PLACE_GROUPS)):
        if not groups[g]:
            continue
        out.append(f'          <span class="filter-sub">{e(label(PLACE_GROUPS, g))}</span>')
        out.append(button("place", g, {"london": "All London", "uk": "All rest of UK", "abroad": "All abroad"}.get(g, "All"), groups[g]))
        subs = sorted((p for p in places if p.startswith(g + "/")),
                      key=lambda p: (list(PLACES).index(p) if p in PLACES else 99, label(PLACES, p)))
        out += [button("place", p, label(PLACES, p), places[p]) for p in subs]
    out += ["        </div>", "      </div>"]

    themes = Counter(t for w in walks for t in w.get("themes", []))
    out += ['      <div class="sidebar-section">', '        <span class="sidebar-label">Theme</span>',
            '        <div class="filter-buttons">', button("theme", "", "All themes", total, True)]
    out += [button("theme", t, label(THEMES, t), n)
            for t, n in sorted(themes.items(), key=lambda kv: label(THEMES, kv[0]))]
    out += ["        </div>", "      </div>"]

    series = Counter(s for w in walks for s in w.get("series", []))
    if series:
        out += ['      <div class="sidebar-section">', '        <span class="sidebar-label">Organised by</span>',
                '        <div class="filter-buttons">', button("series", "", "Anyone", total, True)]
        out += [button("series", s, label(SERIES, s), n)
                for s, n in sorted(series.items(), key=lambda kv: label(SERIES, kv[0]))]
        out += ["        </div>", "      </div>"]
    return "\n".join(out)


def related(w, walks, exclude):
    def score(o):
        s = 2 * len(set(w.get("themes", [])) & set(o.get("themes", [])))
        if w.get("place") and o.get("place") == w.get("place"):
            s += 3
        elif w.get("place") and o.get("place", "").split("/")[0] == w["place"].split("/")[0]:
            s += 1
        s += len(set(w.get("series", [])) & set(o.get("series", [])))
        return s
    pool = [o for o in walks if o["slug"] not in exclude]
    pool.sort(key=lambda o: (score(o), o["date"]), reverse=True)
    return [o for o in pool[:3] if score(o) > 0]


def link(o, kicker, cls=""):
    c = f' class="{cls}"' if cls else ""
    return (f'<a href="{o["slug"]}.html"{c}><span class="walk-kicker">{kicker}</span>'
            f'<span class="walk-name">{o["title_html"]}</span>'
            f'<span class="walk-where">{e(o.get("location_label"))}</span></a>')


def walk_links_html(i, walks):
    w = walks[i]
    newer = walks[i - 1] if i > 0 else None
    older = walks[i + 1] if i + 1 < len(walks) else None
    pn = []
    if older:
        pn.append(link(older, "&larr; Previous", "prev"))
    if newer:
        pn.append(link(newer, "Next &rarr;", "next"))
    rel = related(w, walks, {w["slug"]} | {o["slug"] for o in (newer, older) if o})
    parts = ["<!-- walk-links: generated by build_site.py, do not edit -->",
             '<aside class="walk-links" aria-label="More from On Foot">',
             "  <h2>More from On Foot</h2>"]
    if pn:
        parts.append('  <nav class="walk-pn">' + "".join(pn) + "</nav>")
    if rel:
        parts.append('  <div class="walk-related">' + "".join(link(o, "Related") for o in rel) + "</div>")
    parts += ['  <a class="walk-index" href="../index.html#stories">All stories and walks &rarr;</a>', "</aside>",
              "<!-- /walk-links -->"]
    return "\n".join(parts) + "\n"


def write_if_changed(path, text):
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    if old != text:
        open(path, "w", encoding="utf-8").write(text)
        return True
    return False


def plain(html_text):
    return html.unescape(re.sub(r"<[^>]+>", "", html_text or "")).strip()


def sitemap_xml(walks):
    """sitemap.xml: the homepage, the about and seen-in pages and every walk, so search engines find them all."""
    rows = [f"  <url><loc>{SITE_URL}/</loc><lastmod>{walks[0]['date']}</lastmod></url>" if walks else "",
            f"  <url><loc>{SITE_URL}/about.html</loc></url>",
            f"  <url><loc>{SITE_URL}/seen-in.html</loc></url>"]
    rows += [f"  <url><loc>{SITE_URL}/_posts/{w['slug']}.html</loc><lastmod>{w['date']}</lastmod></url>"
             for w in walks if w["date"] > "1900"]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(r for r in rows if r) + "\n</urlset>\n")


def feed_xml(walks, limit=20):
    """feed.xml: RSS 2.0 of the newest walks, with the lead photo, for feed readers and newsletters."""
    from email.utils import format_datetime
    from datetime import datetime, timezone
    items = []
    for w in [w for w in walks if w["date"] > "1900"][:limit]:
        url = f"{SITE_URL}/_posts/{w['slug']}.html"
        when = format_datetime(datetime.fromisoformat(w["date"]).replace(hour=12, tzinfo=timezone.utc))
        photo = w.get("lead_photo")
        enc = (f'\n      <enclosure url="{SITE_URL}/{e(photo[0])}" type="image/jpeg" length="0"/>' if photo else "")
        items.append(f"""    <item>
      <title>{e(plain(w["title_html"]))} — {e(w.get("location_label", ""))}</title>
      <link>{url}</link>
      <guid isPermaLink="true">{url}</guid>
      <pubDate>{when}</pubDate>
      <description>{e(w.get("excerpt", ""))}</description>{enc}
    </item>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{e(SITE_TITLE)}</title>
    <link>{SITE_URL}/</link>
    <atom:link href="{SITE_URL}/feed.xml" rel="self" type="application/rss+xml"/>
    <description>{e(SITE_DESCRIPTION)}</description>
    <language>en-gb</language>
{chr(10).join(items)}
  </channel>
</rss>
"""


def seen_in_html():
    """seen-in.html: selected published uses of the photographs, one entry each in _data/seen-in.json."""
    uses = json.load(open(SEEN_IN, encoding="utf-8"))["uses"]
    figs, objs = [], []
    for u in uses:
        missing = [k for k in ("image", "alt", "title", "outlet", "date", "date_is", "topic", "getty_id") if not u.get(k)]
        if missing or u["date_is"] not in ("published", "seen") or not os.path.exists(u["image"]):
            sys.exit(f"{SEEN_IN}: check the entry {u.get('title') or u.get('image')!r} "
                     f"(missing: {', '.join(missing) or 'none'}; date_is must be published or seen; the image must exist).")
        w, h = dims(u["image"])
        small = u["image"][:-4] + "-800.jpg"
        srcset = ""
        if os.path.exists(small):
            srcset = (f' srcset="{e(small)} {dims(small)[0]}w, {e(u["image"])} {w}w"'
                      ' sizes="(max-width: 760px) calc(100vw - 3rem), 470px"')
        day, monthyear = fmt_date(u["date"])
        when = f'{"Published" if u["date_is"] == "published" else "Seen"} {day} {monthyear}'
        getty = f"https://www.gettyimages.com/detail/{u['getty_id']}"
        article = (f'<a href="{e(u["article"])}" rel="noopener">Article<span class="vh"> in {e(u["outlet"])}: {e(u["topic"])}</span></a>'
                   if u.get("article") else "")
        figs.append(f"""  <figure>
    <img src="{e(u["image"])}"{srcset} alt="{e(u["alt"])}" loading="lazy" width="{w}" height="{h}">
    <figcaption>
      <span class="outlet">{e(u["outlet"])}</span>
      <span class="when">{when}</span>
      <span class="topic">{e(u["topic"])}</span>
      <span class="picture">{e(u["title"])}. {PHOTOGRAPHER} / Getty Images</span>
      <span class="links">{article}<a href="{getty}">Licence on Getty Images<span class="vh">: {e(u["title"])}</span></a></span>
    </figcaption>
  </figure>""")
        objs.append({"@type": "ImageObject", "contentUrl": f"{SITE_URL}/{u['image']}",
                     "creator": {"@type": "Person", "name": PHOTOGRAPHER}, "copyrightNotice": f"© {PHOTOGRAPHER}",
                     "license": GETTY_LICENCE, "acquireLicensePage": getty,
                     "creditText": f"{PHOTOGRAPHER} / Getty Images"})
    outlets = sorted({u["outlet"] for u in uses}, key=lambda o: re.sub(r"^The ", "", o).lower())
    ld = json.dumps({"@context": "https://schema.org", "@graph": objs}, ensure_ascii=False, indent=1).replace("</", "<\\/")
    page = open(SEEN_TEMPLATE, encoding="utf-8").read()
    return (page.replace("{{SITE_URL}}", SITE_URL)
                .replace("{{INSTAGRAM}}", INSTAGRAM)
                .replace("{{OG_IMAGE}}", f"{SITE_URL}/{e(uses[0]['image'])}")
                .replace("{{LICENCES}}", ld)
                .replace("{{OUTLETS}}", "\n".join(f"    <li>{e(o)}</li>" for o in outlets))
                .replace("{{USES}}", "\n".join(figs)))


ROBOTS = f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n"


def main():
    walks = load_walks()
    changed = []

    tpl = open(TEMPLATE, encoding="utf-8").read()
    stories = [w for w in walks if w["kind"] in STORY_KINDS]
    archive = [w for w in walks if w["kind"] not in STORY_KINDS]
    index = (tpl.replace("{{SITE_URL}}", SITE_URL)
                .replace("{{SITE_NAME}}", e(SITE_NAME)).replace("{{SITE_TITLE}}", e(SITE_TITLE))
                .replace("{{TAGLINE}}", e(TAGLINE)).replace("{{INSTAGRAM}}", INSTAGRAM).replace("{{DESCRIPTION}}", e(SITE_DESCRIPTION))
                .replace("{{OG_IMAGE}}", og_image(walks))
                .replace("{{FEATURED}}", featured_html(walks))
                .replace("{{FILTERS}}", filters_html(walks))
                .replace("{{STORIES}}", "\n\n".join(card_html(w) for w in stories))
                .replace("{{WALKS}}", "\n\n".join(card_html(w) for w in archive))
                .replace("{{COUNT}}", str(len(walks))))
    if write_if_changed("index.html", index):
        changed.append("index.html")

    licensed = photos = 0
    for i, w in enumerate(walks):
        path = f"_posts/{w['slug']}.html"
        page = open(path, encoding="utf-8").read()
        page = finalise_post(w["slug"], page, w.get("excerpt", ""))
        page, n_photos, n_licensed = set_photo_licences(w["slug"], page, str(w.get("photo_year") or w["date"][:4]))
        photos += n_photos
        licensed += n_licensed
        block = walk_links_html(i, walks)
        page, n = re.subn(r"<!-- walk-links:.*?<!-- /walk-links -->\n?", lambda m: block, page, count=1, flags=re.S)
        if not n:
            page, n = re.subn(r"(\n?<footer)", lambda m: "\n" + block + m.group(1).lstrip("\n"), page, count=1)
            if not n:
                page = page.replace("</body>", block + "</body>", 1)
        if write_if_changed(path, page):
            changed.append(path)

    for path, text in (("sitemap.xml", sitemap_xml(walks)), ("feed.xml", feed_xml(walks)), ("robots.txt", ROBOTS),
                       ("seen-in.html", seen_in_html())):
        if write_if_changed(path, text):
            changed.append(path)


    print(f"{len(walks)} posts ({len(stories)} stories, {len(archive)} walks); {len(changed)} files updated.")
    print(f"Image licence markup: {photos} photos, {licensed} with Getty licence fields.")
    for c in changed:
        print("  updated", c)
    for w_ in warnings:
        print("  note:", w_)
    if unlinked:
        print(f"Photos with no Getty link: {sum(n for _, n, _ in unlinked)} in {len(unlinked)} posts "
              "(submit them, or add the link):")
        for slug, n, total in sorted(unlinked, key=lambda x: -x[1]):
            print(f"  {slug}: {n} of {total}")


if __name__ == "__main__":
    main()
