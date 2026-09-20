(() => [...document.querySelectorAll('.vp-doc details')].map((d, index) => ({
  index, open: d.open, summary: d.querySelector('summary')?.textContent,
  html: d.querySelector('summary')?.outerHTML,
  width: d.getBoundingClientRect().width, height: d.getBoundingClientRect().height,
})))()
