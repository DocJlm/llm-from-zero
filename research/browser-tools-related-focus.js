(() => {
 const anchor = [...document.querySelectorAll('.VPDocFooter a')].find(a=>
   a.textContent.trim()==='给助手一件工具，先写清怎样使用' && a.getAttribute('href').includes('/limited-tools'));
 if (!anchor) throw Error('Observed related link missing');
 anchor.scrollIntoView({block:'center',behavior:'instant'});
 anchor.focus();
 return {text:anchor.textContent,href:anchor.href,focused:document.activeElement===anchor};
})()
