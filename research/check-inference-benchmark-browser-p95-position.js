(() => {
  const e = [...document.querySelectorAll('.vp-doc .katex-display')].find(e =>
    /Q\(0\.95\)/.test(e.querySelector('annotation')?.textContent || ''));
  e.scrollIntoView({block: 'center'});
  return {tex: e.querySelector('annotation')?.textContent, width: e.clientWidth, content: e.scrollWidth};
})()
