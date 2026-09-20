(() => {
  const e = document.querySelector('.vp-doc .katex-display');
  e.scrollIntoView({block: 'center'});
  return {tex: e.querySelector('annotation')?.textContent, width: e.clientWidth, content: e.scrollWidth};
})()
