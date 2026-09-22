(() => {
 window.scrollTo({top:0,behavior:'instant'});
 return {url:location.href,scrollY:window.scrollY,title:document.querySelector('.vp-doc h1')?.textContent};
})()
