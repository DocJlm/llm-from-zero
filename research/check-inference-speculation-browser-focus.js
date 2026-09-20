(() => {
  const formula = [...document.querySelectorAll('.vp-doc .katex-display')].find(e => e.textContent.includes('返回'));
  formula.scrollIntoView({block:'center'});
  return {tex:formula.querySelector('annotation')?.textContent,viewport:[innerWidth,innerHeight],y:scrollY};
})()
