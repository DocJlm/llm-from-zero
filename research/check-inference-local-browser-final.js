(() => ({
  url:location.href,
  viewport:[innerWidth,innerHeight],
  firstDisplay:document.querySelector('.vp-doc .katex-display annotation')?.textContent,
  codeLinks:[...document.querySelectorAll('.vp-doc a[href]')].filter(e=>/labs\/79-local-deployment/.test(e.href)).map(e=>({label:e.textContent.trim(),href:e.href,target:e.target})),
  mathCount:document.querySelectorAll('.vp-doc .katex').length,
  pageWidth:document.documentElement.scrollWidth,
}))()
