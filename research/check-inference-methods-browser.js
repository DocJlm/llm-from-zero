(() => {
  const details = [...document.querySelectorAll('.vp-doc details')];
  for (const detail of details) detail.open = false;
  const clicks = details.map((detail, index) => {
    const summary = detail.querySelector('summary');
    summary.click();
    return {index, label: summary.textContent.trim(), openAfterNativeClick: detail.open,
      heightAfterClick: detail.getBoundingClientRect().height};
  });
  const formulas = [...document.querySelectorAll('.vp-doc .katex')];
  const displays = [...document.querySelectorAll('.vp-doc .katex-display')];
  return {url: location.href, heading: document.querySelector('.vp-doc h1')?.textContent,
    viewport: [innerWidth, innerHeight], pageWidth: document.documentElement.scrollWidth,
    nativeSummaryClickChecks: clicks,
    exerciseAnswers: clicks.filter(x => /展开详解|展开解答/.test(x.label)).length,
    renderedMath: formulas.length, displayMath: displays.length,
    zeroSizeFormulas: formulas.map((el,index)=>({index,width:el.getBoundingClientRect().width,height:el.getBoundingClientRect().height})).filter(x=>!x.width||!x.height),
    wideMath: displays.map((el,index)=>({index,text:el.querySelector('annotation')?.textContent,content:el.scrollWidth,available:el.clientWidth})).filter(x=>x.content>x.available+2),
    mathErrors: [...document.querySelectorAll('.katex-error')].map(e=>e.textContent),
    codeBlocks: document.querySelectorAll('.vp-doc div[class*="language-"]').length,
    copyButtons: document.querySelectorAll('.vp-doc button.copy').length,
    tables: [...document.querySelectorAll('.vp-doc table')].map((e,index)=>({index,width:e.clientWidth,content:e.scrollWidth})),
    badImages: [...document.querySelectorAll('.vp-doc img')].filter(e=>!e.complete||!e.naturalWidth).map(e=>e.src),
    textHasLiteralDollar: [...document.querySelectorAll('.vp-doc p')].filter(e=>e.textContent.includes('$')).map(e=>e.textContent),
    summaryCount: details.length,
    overlay: !!document.querySelector('vite-error-overlay, .vite-error-overlay')};
})()
