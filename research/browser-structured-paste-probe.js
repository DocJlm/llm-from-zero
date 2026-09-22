(() => {
  if (location.href !== 'about:blank') throw Error('Paste probe must be in its own blank tab');
  const textarea = document.createElement('textarea');
  textarea.id = 'structured-paste-probe';
  textarea.setAttribute('aria-label','复制验证临时输入');
  document.body.append(textarea);
  textarea.focus();
  return {probeCreated:true,focused:document.activeElement===textarea};
})()
