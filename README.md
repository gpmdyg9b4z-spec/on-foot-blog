# On Foot

A photographer's site: photographs and the stories behind them, with an archive of notes from guided walks. A static site, built by GitHub Actions; walk posts can be written up from notes with the Claude API.

## How it works

The homepage (`index.html`) and the "More from On Foot" links at the foot of each post are **generated** from the posts by `.github/scripts/build_site.py`. Don't edit `index.html` by hand; change `.github/templates/index.html` instead.

Every post carries a small data block in its `<head>` that drives its place on the homepage, the feed and the related links:

```html
<script type="application/json" id="walk-meta">
{
 "date": "2026-08-01",
 "kind": "walk",
 "place": "uk/sussex",
 "location_label": "Hastings Old Town · East Sussex",
 "card_title": "Nets and Tar",
 "card_place": "Hastings, East Sussex",
 "title_html": "Nets, Tar &amp; the <em>Ghost of Dunkirk</em>",
 "subtitle": "The Stade Historic Fishing Quarter Walk · Old Hastings Preservation Society",
 "excerpt": "Two or three sentences for the feed and link previews.",
 "themes": ["water", "industry", "war"],
 "series": [],
 "search": "lowercase keywords places people organisations"
}
</script>
```

- `photo_year` (optional): the year the pictures were taken, for the copyright line, when it differs from `date`. A photo story made from older pictures uses its publication day as `date`, so it appears at the top of the list.
- `kind`: `walk` (a guided walk; the default when the field is missing), `self-guided` (a walk done from a published route, app or itinerary, with no guide), `place`, `event` or `essay` (photo story). It is not shown on the homepage; the post itself says what it is.
- `place`: `london/central`, `london/n`, `london/nw`, `london/e`, `london/se`, `london/sw`, `london/w`, `uk/<county>` or `abroad/<country>`.
- `themes` (1–3): `architecture`, `regeneration`, `industry`, `water`, `nature`, `faith`, `migration`, `war`, `ancient`, `medieval`, `science`, `arts`, `empire`, `activism`, `food`.
- `series`: `open-house`, `lfa`, `open-city`, `free-tours`, or empty.

Labels for these codes live in `.github/scripts/onfoot.py`; a new code works straight away and can be given a nicer label there.

### Two ways to add a walk

**Upload a finished post** to `_posts/` (include the data block above). On push to `main`, the Action rebuilds the homepage and walk links and commits the result. A post without a data block still appears, at the bottom, with a warning in the Action log.

**Or push your notes** to `_notes/<slug>.txt`. The Action sends it to Claude, which writes the post (using the newest post as its template), the data block, and a metadata sidecar in `_data/<slug>.json` for Getty captioning; then it rebuilds the site. To regenerate a post, run the workflow manually from the **Actions** tab with its slug.

**How the Action builds:** `.github/scripts/build_and_push.sh` always starts from the newest `main` and tries again if another merge gets in first, so merges close together do not lose a build.

**Removing a post:** GitHub Pages has no server redirects here, so replace the file in `_posts/` with a small page that forwards readers (copy `_posts/british-library-2023.html` and change the two addresses). The build leaves such pages out of the homepage, the links, the feed and the sitemap. Delete the post's folder in `images/` and its file in `_data/`, if it has one.

**Footer menu:** All posts, Seen in, About and Back to top, at the foot of every page. It is written by `site_foot()` in `.github/scripts/onfoot.py`; `assets/site.css` styles it.

**Instagram link:** the last line of every footer (`site_foot()`), and on the About page. The address is `INSTAGRAM` in `.github/scripts/onfoot.py`; `about.html` has its own copy.

To build locally: `python .github/scripts/build_site.py` from the repo root.

Photos need no local step: on push, the Action runs `.github/scripts/make_variants.py`, which shrinks each photo to 1200px on the long edge (the largest size the site serves, so nothing on the blog is worth taking instead of licensing), writes an 800px copy next to it and adds `srcset`, so phones download the smaller one. You can still run it locally (Pillow, or macOS `sips`) before building.

The build also writes `sitemap.xml`, `robots.txt` and an RSS feed, `feed.xml`, of the 20 newest walks.

## Setup

### 1. Add your Anthropic API key as a repo secret

Go to **Settings → Secrets and variables → Actions → New repository secret**

- Name: `ANTHROPIC_API_KEY`
- Value: your key from console.anthropic.com

### 2. Enable GitHub Pages

Go to **Settings → Pages**

- Source: `Deploy from a branch`
- Branch: `main`, folder: `/ (root)`

Your blog will be live at `https://gpmdyg9b4z-spec.github.io/on-foot-blog/`

### 3. Push your notes

Name your file descriptively — the filename becomes the post slug and URL:

```
_notes/wandsworth-lfa-2026.txt   →   _posts/wandsworth-lfa-2026.html
_notes/hampstead-garden-suburb.txt →  _posts/hampstead-garden-suburb.html
```

The Action infers the title, organiser, location, date, and route from the notes. Guides and members of the public are not named in posts.

## File structure

```
_notes/           ← drop .txt notes here
_posts/           ← posts (hand-uploaded or written by the Action)
_data/            ← Getty metadata sidecars written by the Action
assets/post.css   ← shared post styles; a post's own <style> holds only overrides
images/           ← web-sized photos for posts (see "Photographs" below)
index.html        ← homepage (generated — edit .github/templates/index.html)
about.html        ← about page (edit manually)
seen-in.html      ← published uses (generated — edit _data/seen-in.json)
.github/
  workflows/
    generate-post.yml   ← the Action
  scripts/
    generate_post.py    ← calls the Claude API, writes post HTML + sidecar
    build_site.py       ← builds index.html and the "More from On Foot" links from the posts
    make_variants.py    ← 1200px cap, 800px copies + srcset (run by the Action)
    onfoot.py           ← shared helpers and the theme/place/series vocabularies
  templates/
    index.html          ← homepage template
```

## Photographs

Posts can carry photos styled by `assets/post.css`. Put a copy in `images/<slug>/` (any size; the Action shrinks it to 1200px) and link it to its Getty Images page:

```html
<figure class="photo">
  <img src="../images/<slug>/<file>.jpg" alt="Describe the picture" loading="lazy" width="1200" height="800">
  <figcaption>Caption text.
    <a class="photo-licence" href="https://www.gettyimages.co.uk/detail/news-photo/…">Licence on Getty Images</a>
  </figcaption>
</figure>
```

Use `class="photo wide"` to let an image run wider than the text column.

Put the credit before the link: `<span class="photo-credit">Sergio Amiti / Getty Images</span>`. Add `og:image` (the lead photo) to the post's `<head>` so shared links show it.

The build also writes a `photo-licences` JSON-LD block (schema.org `ImageObject`) into each post's `<head>`, so Google Images can label the photos as licensable. A photo with a `photo-licence` link gets `license`, `acquireLicensePage` (its Getty page), `creditText`, `creator` and `copyrightNotice`; one without gets creator and copyright only. Don't edit the block by hand: add the Getty link to the figure and rebuild. To check a page, paste its URL into Google's Rich Results Test (https://search.google.com/test/rich-results) and look for "Image metadata".

The homepage shows the post's first photo. If `images/<slug>/card.jpg` exists (960×640), it is used instead. `make_variants.py` cuts a 600×400 copy of it for phones. Photos on the posts and the homepage ignore right-click, drag and long-press, which deters casual saving but cannot prevent screenshots.

## Top bar and footer

Every page has the same bar (On Foot, Seen in, About) and the same last footer line. Their HTML comes from `site_bar()` and `site_foot()` in `.github/scripts/onfoot.py` and their styles from `assets/site.css`; the build writes them into every page. Change them there, never in a page. A post's own closing notes stay in its footer, above that line.

## Visitor counter

Every page loads [GoatCounter](https://www.goatcounter.com) just before `</body>`; the figures are at https://on-foot-blog.goatcounter.com. The HTML comes from `site_counter()` in `.github/scripts/onfoot.py`, and the build writes it into every page, new posts included. Pages that only forward readers have no counter, because the page they lead to counts the visit.

Clicks on links to Getty Images are counted as events by `assets/getty-clicks.js`, on every page and with nothing to add to a post. The event name is `getty/<page>/<Getty picture number>`, for example `getty/tunis-medina-2022/1469793883`.

GoatCounter ignores visits to a local copy (localhost), so previews are not counted.

## Homepage

One list: pictures with a short title and a place, the first one large, then plain links to every other post, by place. Readers can choose All, London or Beyond London.

- `_data/homepage.json` names the posts shown as pictures, in order. Strongest first; use only posts whose cover has a star or a purple label in Lightroom. The first one is also the homepage's share picture.
- **A new photo story must be added to that list.** A post that is not in it appears only as a link.
- `card_title` and `card_place` in the post's data block give the short title and the place. Without them the full title and `location_label` are used.
- London is any post whose `place` starts with `london`; everything else is Beyond London.

## Seen in

`seen-in.html` shows a selection of places where the photographs have been published. It is **generated** from `_data/seen-in.json`; the layout is in `.github/templates/seen-in.html`. To add a use, put the picture in `images/seen-in/` (any size) and add one entry to `uses`, where it should appear on the page:

```json
{
 "image": "images/seen-in/<file>.jpg",
 "alt": "Describe the picture",
 "title": "What and where",
 "outlet": "Publication",
 "date": "2026-12-23",
 "date_is": "seen",
 "topic": "The subject of the article, in our own words",
 "getty_id": "1234567890",
 "article": ""
}
```

- `date_is` is `published` when the article's own date is known, otherwise `seen` (the day the use was found).
- `article` is the page address; leave it empty if it is not known or doesn't open.
- Add a use only when the published page itself credits Sergio Amiti, and use his own picture, never a screenshot, logo or the article's headline or text.
- The list of outlets at the top of the page is made from the entries.

## Notes tips

- Rough notes work fine — Claude tidies them up
- The fuller the notes, the better the post
- No need to add metadata — location, distance etc. are inferred
