(() => {
  const e = document.querySelectorAll('.vp-doc table')[8];
  e.scrollIntoView({block: 'center'});
  e.focus();
  return {index: 8, headers: [...e.querySelectorAll('th')].map(e => e.textContent),
    focused: document.activeElement === e, scrollLeft: e.scrollLeft,
    clientWidth: e.clientWidth, scrollWidth: e.scrollWidth};
})()
