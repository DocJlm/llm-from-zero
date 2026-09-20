(() => {
  const table=document.querySelector('.vp-doc table');
  table.scrollIntoView({block:'center'});
  table.focus();
  return {before:table.scrollLeft,width:table.clientWidth,content:table.scrollWidth,focused:document.activeElement===table};
})()
