(() => {
  const button = document.querySelectorAll('.vp-doc button.copy')[2];
  return {class:button.className,title:button.title,feedback:getComputedStyle(button,'::before').content,clipboardRead:false};
})()
