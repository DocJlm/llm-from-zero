(() => {
  const table=document.querySelectorAll('.vp-doc table')[6];
  table.scrollIntoView({block:'start'});
  window.scrollBy(0,-90);
  table.focus({preventScroll:true});
  return {index:6,scrollLeft:table.scrollLeft,width:table.clientWidth,content:table.scrollWidth,active:document.activeElement===table,headers:[...table.querySelectorAll('th')].map(e=>e.textContent)};
})()
