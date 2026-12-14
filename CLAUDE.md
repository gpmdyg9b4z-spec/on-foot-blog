# On Foot blog

How the site is built: see `README.md`. Don't edit `index.html` by hand; it is generated from `.github/templates/index.html`.

This blog is one of several linked projects; Getty Images sales come first. Cross-project priorities, open decisions and the backlog live in the hub: https://github.com/gpmdyg9b4z-spec/knowledge-base/tree/main/hub. Read `hub/backlog.md` before larger changes, and update it when you finish one.

- British English, direct tone.
- Never name guides, volunteers or members of the public.
- Every photo should link to its Getty Images page. A photo without one is a submission to chase.
- The lead picture is the shoot's cover pick, a frame Sergio rated with a star and labelled purple in Lightroom (his Flickr album cover), and it shows the post's main subject.
- The blog showcases Sergio's photography as much as the stories: use only his best frames. Pick his marked frames first (a Lightroom rating of 1 or more and/or the purple colour label), then add an unmarked frame only where the story has a real gap, and only the strongest frame of each subject. Shorter and stronger beats complete.
- Before working on a post, review the shoot's Lightroom stars, purple labels and Pick flags (read-only). If too few marked frames are live on Getty to carry the story, ask Sergio to mark a few more, and give him the gaps by subject, before drafting.
- Run `python3 .github/scripts/build_site.py` after changing posts, and check that it reports no unexpected changes.
