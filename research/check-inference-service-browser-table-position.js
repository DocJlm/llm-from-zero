(() => {
  const table = document.querySelectorAll('.vp-doc table')[1];
  table.scrollIntoView({block: 'start'});
  table.focus();
  return {index: 1, headers: [...table.querySelectorAll('th')].map(e => e.textContent),
    focused: document.activeElement === table, scrollLeft: table.scrollLeft,
    clientWidth: table.clientWidth, scrollWidth: table.scrollWidth};
})()
