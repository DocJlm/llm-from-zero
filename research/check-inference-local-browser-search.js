(() => ({
  url:location.href,
  inputs:[...document.querySelectorAll('input')].map(e=>({id:e.id,type:e.type,placeholder:e.placeholder,role:e.getAttribute('role'),rect:e.getBoundingClientRect().toJSON()})),
  dialogs:[...document.querySelectorAll('dialog,[role="dialog"]')].map(e=>({tag:e.tagName,id:e.id,class:e.className,text:e.textContent.slice(0,150),rect:e.getBoundingClientRect().toJSON()})),
  searchButtons:[...document.querySelectorAll('button')].filter(e=>/搜索/.test(e.textContent+' '+e.getAttribute('aria-label'))).map(e=>({text:e.textContent,aria:e.getAttribute('aria-label'),class:e.className,disabled:e.disabled})),
  active:document.activeElement?.outerHTML.slice(0,300),
}))()
