(() => {
 const links = [...document.querySelectorAll('.VPDocFooter a')];
 const anchor = links.find(a=>a.textContent.includes('上一节') && a.getAttribute('href').includes('/structured-output'));
 if (!anchor) throw Error('Observed previous-chapter link missing');
 anchor.scrollIntoView({block:'center',behavior:'instant'});
 anchor.focus();
 return {text:anchor.textContent,href:anchor.href,focused:document.activeElement===anchor};
})()
