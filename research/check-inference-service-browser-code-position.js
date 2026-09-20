(() => {
  const pre = document.querySelectorAll('.vp-doc div[class*="language-"] pre')[6];
  pre.scrollIntoView({block: 'center'});
  pre.focus();
  return {index: 6, prefix: pre.textContent.slice(0, 160), focused: document.activeElement === pre,
    scrollLeft: pre.scrollLeft, clientWidth: pre.clientWidth, scrollWidth: pre.scrollWidth};
})()
