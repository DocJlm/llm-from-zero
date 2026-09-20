(() => {
  const pre = document.querySelectorAll('.vp-doc div[class*="language-"] pre')[5];
  pre.scrollIntoView({block: 'start'});
  pre.focus();
  return {index: 5, prefix: pre.textContent.slice(0, 160), focused: document.activeElement === pre,
    scrollLeft: pre.scrollLeft, clientWidth: pre.clientWidth, scrollWidth: pre.scrollWidth};
})()
