(() => {
  const block = document.querySelector('.vp-doc .language-python');
  const pre = block.querySelector('pre');
  block.scrollIntoView({block:'start'});
  window.scrollBy(0,-110);
  pre.focus({preventScroll:true});
  return {prefix:pre.textContent.slice(0,180),scrollLeft:pre.scrollLeft,width:pre.clientWidth,content:pre.scrollWidth,
    active:document.activeElement===pre,copyClass:block.querySelector('button.copy')?.className};
})()
