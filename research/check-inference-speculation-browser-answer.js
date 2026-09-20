(() => {
  const detail=document.querySelectorAll('.vp-doc details')[5];
  detail.scrollIntoView({block:'center'});
  return {index:5,open:detail.open,text:detail.textContent,viewport:[innerWidth,innerHeight]};
})()
