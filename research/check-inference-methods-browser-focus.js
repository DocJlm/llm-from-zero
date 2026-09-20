(() => {
  const formulas = [...document.querySelectorAll('.vp-doc .katex-display')];
  formulas[8].scrollIntoView({block:'center'});
  return {formulaIndex:8,text:formulas[8].querySelector('annotation')?.textContent,
    content:formulas[8].scrollWidth,width:formulas[8].clientWidth};
})()
