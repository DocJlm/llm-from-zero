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
  return {url: location.href, viewport: [innerWidth, innerHeight], pageWidth: document.documentElement.scrollWidth,
    nativeSummaryClickChecks: clicks,
    exerciseAnswers: clicks.filter(x => /展开详解|展开解答/.test(x.label)).length,
    renderedMath: formulas.length,
    zeroSizeFormulas: formulas.map((el,index)=>({index,width:el.getBoundingClientRect().width,height:el.getBoundingClientRect().height})).filter(x=>!x.width||!x.height),
    codeBlocks: document.querySelectorAll('.vp-doc div[class*="language-"]').length,
    copyButtons: document.querySelectorAll('.vp-doc button.copy').length,
    textHasLiteralDollar: [...document.querySelectorAll('.vp-doc p')].filter(e=>e.textContent.includes('$')).map(e=>e.textContent),
    summaryCount: details.length,
    overlay: !!document.querySelector('vite-error-overlay, .vite-error-overlay')};
})()
