(() => [...document.querySelectorAll('.vp-doc button.copy')].map((e, index) => ({
  index, className: e.className, label: e.getAttribute('aria-label'),
  before: getComputedStyle(e, '::before').content,
})).filter(e => /copied/.test(e.className)))()
