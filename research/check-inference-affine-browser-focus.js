(() => {
  const formulas = [...document.querySelectorAll('.katex-display')];
  formulas[4].scrollIntoView({block: 'center'});
  return formulas.map((element,index) => ({index, text: element.querySelector('annotation')?.textContent,
    width: element.scrollWidth, client: element.clientWidth}));
})()
