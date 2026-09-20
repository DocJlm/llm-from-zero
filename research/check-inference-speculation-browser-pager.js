(() => ({
  url:location.href,
  pagerParent:document.querySelector('.pager')?.parentElement.outerHTML,
  navigation:[...document.querySelectorAll('nav,[role="navigation"]')].map(e=>({tag:e.tagName,label:e.getAttribute('aria-label'),cls:e.className}))
}))()
