(() => {
  const block = document.querySelectorAll('.vp-doc div.language-json')[6];
  if (!block?.querySelector('code')?.textContent.includes('"$schema"')) throw Error('Wrong schema block');
  const button = block.querySelector('button.copy');
  button.scrollIntoView({block:'center',behavior:'instant'});
  button.focus();
  return {focused:document.activeElement === button,
    text:block.querySelector('code').textContent,
    buttonTop:button.getBoundingClientRect().top};
})()
