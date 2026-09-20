(() => {
  const table=document.querySelectorAll('.vp-doc table')[2];
  return {index:2,after:table.scrollLeft,width:table.clientWidth,content:table.scrollWidth,focused:document.activeElement===table,viewport:[innerWidth,innerHeight],pageWidth:document.documentElement.scrollWidth};
})()
