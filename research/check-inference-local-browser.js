(() => {
  const article = document.querySelector('.vp-doc');
  if (!article) return {failure: 'No .vp-doc article', url: location.href};
  const details = [...article.querySelectorAll('details')];
  for (const detail of details) detail.open = true;
  const summaryStates = details.map((detail, index) => {
    const summary = detail.querySelector('summary');
    return {
      index, label: summary.textContent.trim(),
      openForMeasurement: detail.open,
      expandedHeight: detail.getBoundingClientRect().height,
    };
  });
  const formulas = [...article.querySelectorAll('.katex')];
  const displays = [...article.querySelectorAll('.katex-display')];
  const tables = [...article.querySelectorAll('table')];
  const blocks = [...article.querySelectorAll('div[class*="language-"]')];
  return {
    url: location.href,
    heading: article.querySelector('h1')?.textContent,
    viewport: [innerWidth, innerHeight],
    pageWidth: document.documentElement.scrollWidth,
    summaryStates,
    exerciseAnswers: summaryStates.filter(x => /展开详解|展开解答/.test(x.label)).length,
    renderedMath: formulas.length,
    displayMath: displays.length,
    mathErrors: [...article.querySelectorAll('.katex-error')].map(e => e.textContent),
    zeroSizeFormulas: formulas.map((e, index) => ({
      index, width: e.getBoundingClientRect().width, height: e.getBoundingClientRect().height,
    })).filter(x => !x.width || !x.height),
    wideMath: displays.map((e, index) => ({
      index, tex: e.querySelector('annotation')?.textContent,
      content: e.scrollWidth, available: e.clientWidth,
    })).filter(x => x.content > x.available + 2),
    inlineOutsidePage: formulas.map((e, index) => ({
      index, tex: e.querySelector('annotation')?.textContent,
      left: e.getBoundingClientRect().left, right: e.getBoundingClientRect().right,
      table: !!e.closest('table'), display: !!e.closest('.katex-display'),
    })).filter(x => !x.table && !x.display && (x.left < -2 || x.right > innerWidth + 2)),
    tables: tables.map((e, index) => ({
      index, width: e.clientWidth, content: e.scrollWidth,
      left: e.getBoundingClientRect().left, right: e.getBoundingClientRect().right,
      overflow: getComputedStyle(e).overflowX, tabindex: e.tabIndex,
      headers: [...e.querySelectorAll('th')].map(x => x.textContent.trim()),
    })),
    codeBlocks: blocks.map((e, index) => {
      const pre = e.querySelector('pre');
      const code = e.querySelector('code');
      return {
        index, languageClass: e.className, hasCopyButton: !!e.querySelector('button.copy'),
        blockWidth: e.clientWidth, blockContent: e.scrollWidth,
        left: e.getBoundingClientRect().left, right: e.getBoundingClientRect().right,
        preWidth: pre?.clientWidth, preContent: pre?.scrollWidth,
        preOverflow: pre ? getComputedStyle(pre).overflowX : null,
        preTabindex: pre?.tabIndex,
        codePrefix: code?.textContent.slice(0, 120),
      };
    }),
    copyButtonCount: article.querySelectorAll('button.copy').length,
    codeLinks: [...document.querySelectorAll('a[href]')].filter(e =>
      /labs\/79-local-deployment|verify_artifact\.py|下载代码|实验代码/.test(e.href + ' ' + e.textContent)
    ).map(e => ({label: e.textContent.trim(), href: e.href, target: e.target, download: e.download})),
    badImages: [...article.querySelectorAll('img')].filter(e =>
      !e.complete || !e.naturalWidth
    ).map(e => e.src),
    overlay: !!document.querySelector('vite-error-overlay, .vite-error-overlay'),
    allFormulas: formulas.map((e, index) => ({
      index, tex: e.querySelector('annotation')?.textContent,
      width: e.getBoundingClientRect().width, height: e.getBoundingClientRect().height,
      display: !!e.closest('.katex-display'),
    })),
  };
})()
