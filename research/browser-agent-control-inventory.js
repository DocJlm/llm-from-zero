(() => {
  const article = document.querySelector('.vp-doc');
  const rect = element => {
    const r = element.getBoundingClientRect();
    return {width:r.width, height:r.height};
  };
  const math = [...article.querySelectorAll('.katex')];
  const wide = [...article.querySelectorAll('table, pre, .katex-display, .diagram-scroll')].map((el,index) => ({
    index, tag:el.tagName, className:el.className, id:el.id,
    width:el.clientWidth, scrollWidth:el.scrollWidth,
    scrollLeft:el.scrollLeft, overflowX:getComputedStyle(el).overflowX,
    tabindex:el.getAttribute('tabindex'), label:el.textContent.trim().slice(0,80),
  })).filter(el => el.scrollWidth > el.width + 1 && el.width > 0);
  return JSON.stringify({
    title: document.title, url:location.href, viewport:[innerWidth,innerHeight],
    rootWidth:document.documentElement.clientWidth,
    rootScrollWidth:document.documentElement.scrollWidth,
    article:rect(article), h1:article.querySelector('h1')?.textContent,
    mathCount:math.length, displayMath:article.querySelectorAll('.katex-display').length,
    hiddenMathCount:math.filter(e=>e.closest('details:not([open])')).length,
    badMath:math.filter(e=>!e.closest('details:not([open])')).map((e,i)=>({index:i,...rect(e)})).filter(r=>r.width<=0||r.height<=0),
    mathErrors:article.querySelectorAll('.katex-error').length,
    answers:[...article.querySelectorAll('details:not(.diagram-source)')].map((e,i)=>({
      index:i,open:e.open,summary:e.querySelector('summary')?.textContent,
      textLength:e.textContent.length,
    })),
    pythonBlocks:[...article.querySelectorAll('div.language-python')].map((el,index)=>({
      index,className:el.className,chars:el.querySelector('code')?.textContent.length,
      first:el.querySelector('code')?.textContent.slice(0,95),
      button:el.querySelector('button')?.outerHTML,
    })),
    wide,
    overlays:!!document.querySelector('vite-error-overlay,.vite-error-overlay'),
  });
})()
