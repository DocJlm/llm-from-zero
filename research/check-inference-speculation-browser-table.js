(() => {
  const table=document.querySelectorAll('.vp-doc table')[2];
  table.scrollIntoView({block:'center'});
  table.focus();
  return {index:2,before:table.scrollLeft,width:table.clientWidth,content:table.scrollWidth,focused:document.activeElement===table};
})()
