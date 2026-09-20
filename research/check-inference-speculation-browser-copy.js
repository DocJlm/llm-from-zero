(async () => {
  const block = document.querySelectorAll('.vp-doc div[class*="language-"]')[2];
  const button = block.querySelector('button.copy');
  block.scrollIntoView({block:'start'});
  const before = {class:button.className,title:button.title};
  button.click();
  await new Promise(resolve=>setTimeout(resolve,80));
  return {codePrefix:block.querySelector('code')?.textContent.slice(0,160),before,after:{class:button.className,title:button.title,feedback:getComputedStyle(button,'::before').content},clipboardRead:false};
})()
