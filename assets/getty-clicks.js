// Counts clicks on links to Getty Images as GoatCounter events. Every page loads this file, and it
// looks at links when they are clicked, so new stories need nothing extra.
// Event name: getty/<page>/<Getty picture number>, e.g. getty/tunis-medina-2022/1469793883.
// A Getty link that is not one picture uses its own words: getty/about/the-latest-pictures.
(function () {
  function count(event) {
    if (event.type === 'auxclick' && event.button !== 1) return;   // the middle button opens a tab; the right one only a menu
    const link = event.target.closest('a[href]');
    if (!link || !/(^|\.)gettyimages\.[a-z.]+$/.test(link.hostname)) return;
    if (!window.goatcounter || !window.goatcounter.count) return;   // blocked, or not loaded yet

    const page = location.pathname.split('/').pop().replace(/\.html$/, '') || 'index';
    const words = link.textContent.trim().replace(/\s+/g, ' ');
    const picture = link.pathname.match(/^\/detail\/(?:.*\/)?(\d+)\/?$/);
    const name = picture ? picture[1] : words.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
    const image = link.closest('figure')?.querySelector('img');
    window.goatcounter.count({
      path: 'getty/' + (page === 'index' ? 'home' : page) + '/' + name,
      title: (picture && image && image.alt) || words,
      event: true,
    });
  }
  document.addEventListener('click', count);
  document.addEventListener('auxclick', count);
})();
