(() => {
  const table=document.querySelectorAll('.vp-doc table')[6];
  return {index:6,scrollLeft:table.scrollLeft,width:table.clientWidth,content:table.scrollWidth,active:document.activeElement===table,pageWidth:document.documentElement.scrollWidth};
})()
