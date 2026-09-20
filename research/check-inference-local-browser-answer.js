(() => {
  const detail=document.querySelectorAll('.vp-doc details')[3];
  detail.scrollIntoView({block:'center'});
  return {index:3,open:detail.open,text:detail.textContent.trim(),height:detail.getBoundingClientRect().height};
})()
