(() => {
  window.scrollTo(0,0);
  return {url:location.href,heading:document.querySelector('.vp-doc h1')?.textContent,viewport:[innerWidth,innerHeight],pageWidth:document.documentElement.scrollWidth};
})()
