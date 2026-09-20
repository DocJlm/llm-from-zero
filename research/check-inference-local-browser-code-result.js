(() => {
  const block=document.querySelector('.vp-doc .language-python');
  const pre=block.querySelector('pre');
  const button=block.querySelector('button.copy');
  return {scrollLeft:pre.scrollLeft,width:pre.clientWidth,content:pre.scrollWidth,active:document.activeElement===pre,
    copyClass:button?.className,copyFeedback:button?getComputedStyle(button,'::after').content:null,
    copyBefore:button?getComputedStyle(button,'::before').content:null,
    pageWidth:document.documentElement.scrollWidth};
})()
