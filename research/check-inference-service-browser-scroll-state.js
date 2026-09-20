(() => {
  const e = document.activeElement;
  return {tag: e.tagName, text: e.textContent.slice(0, 160), scrollLeft: e.scrollLeft,
    clientWidth: e.clientWidth, scrollWidth: e.scrollWidth, pageWidth: document.documentElement.scrollWidth};
})()
