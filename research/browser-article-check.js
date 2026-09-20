(() => {
  for (const item of document.querySelectorAll('.vp-doc details')) item.open = true;
  const math = [...document.querySelectorAll('.katex-display')];
  const width = document.documentElement.clientWidth;
  return {
    url: location.pathname,
    heading: document.querySelector('.vp-doc h1')?.textContent,
    viewport: width,
    pageWidth: document.documentElement.scrollWidth,
    answers: document.querySelectorAll('.vp-doc details').length,
    renderedMath: document.querySelectorAll('.katex').length,
    mathErrors: [...document.querySelectorAll('.katex-error')].map(e => e.textContent),
    wideMath: math.filter(e => e.scrollWidth > e.clientWidth + 2).map(e => ({
      text: e.querySelector('annotation')?.textContent,
      contentWidth: e.scrollWidth,
      availableWidth: e.clientWidth,
    })),
    tables: [...document.querySelectorAll('.vp-doc table')].map(e => ({
      width: e.clientWidth, content: e.scrollWidth,
    })),
    badImages: [...document.querySelectorAll('.vp-doc img')].filter(e => !e.complete || !e.naturalWidth).map(e => e.src),
    mermaid: document.querySelectorAll('.diagram-scroll svg').length,
    overlay: !!document.querySelector('vite-error-overlay'),
  };
})()
