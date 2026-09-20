(() => {
  scrollTo(0,0);
  return {url:location.href,viewport:[innerWidth,innerHeight],heading:document.querySelector('.vp-doc h1')?.textContent};
})()
