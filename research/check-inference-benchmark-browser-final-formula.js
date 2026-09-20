(() => {
  const article = document.querySelector('.vp-doc');
  const formulas = [...article.querySelectorAll('.katex')];
  const displays = [...article.querySelectorAll('.katex-display')];
  const e = displays.find(e => /Q\(0\.95\)/.test(e.querySelector('annotation')?.textContent || ''));
  return {url: location.href, heading: article.querySelector('h1')?.textContent,
    viewport: [innerWidth, innerHeight], pageWidth: document.documentElement.scrollWidth,
    formulaCount: formulas.length, displayCount: displays.length,
    katexErrors: [...article.querySelectorAll('.katex-error')].map(e => e.textContent),
    p95: {tex: e.querySelector('annotation')?.textContent, width: e.clientWidth,
      content: e.scrollWidth, height: e.getBoundingClientRect().height},
    detailsCount: article.querySelectorAll('details').length,
    tableCount: article.querySelectorAll('table').length,
    codeCount: article.querySelectorAll('div[class*="language-"]').length};
})()
