(() => {
  const detail=document.querySelectorAll('.vp-doc details')[2];
  if(!detail.open) detail.querySelector('summary').click();
  detail.scrollIntoView({block:'center'});
  return {index:2,open:detail.open,height:detail.getBoundingClientRect().height,
    text:detail.textContent,viewport:[innerWidth,innerHeight],pageWidth:document.documentElement.scrollWidth};
})()
