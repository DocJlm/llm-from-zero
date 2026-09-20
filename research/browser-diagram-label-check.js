(() => {
  const diagrams = [...document.querySelectorAll('.diagram-scroll')].map((diagram, index) => {
    const labels = [...diagram.querySelectorAll('foreignObject')].map(box => {
      const text = box.querySelector('p');
      if (!text) return null;
      const bounds = box.getBoundingClientRect();
      const content = text.getBoundingClientRect();
      return { text: text.textContent, boxHeight: bounds.height, textHeight: content.height,
        lineHeight: getComputedStyle(text).lineHeight,
        clipped: content.bottom > bounds.bottom + 1 || content.top < bounds.top - 1 };
    }).filter(Boolean);
    return { index, width: diagram.clientWidth, contentWidth: diagram.scrollWidth, labels };
  });
  return { page: location.pathname, viewport: innerWidth,
    readerLineHeight: getComputedStyle(document.documentElement).getPropertyValue('--ev-doc-line-height'),
    diagrams, clippedLabels: diagrams.flatMap(d => d.labels).filter(l => l.clipped).length };
})()
