(() => {
  const target = document.querySelectorAll('.vp-doc .katex-display')[0];
  target.scrollIntoView({block:'center'});
  return {tex:target.querySelector('annotation')?.textContent, rect:target.getBoundingClientRect().toJSON(), pageWidth:document.documentElement.scrollWidth};
})()
