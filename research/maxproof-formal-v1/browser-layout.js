async () => {
 const expectedDark=matchMedia('(prefers-color-scheme: dark)').matches
 if(document.documentElement.classList.contains('dark')!==expectedDark){document.querySelector('.VPSwitchAppearance').click();await Promise.resolve();await Promise.resolve()}
 const roots=[...document.querySelectorAll('[data-judge-agreement],[data-proof-selection]')]
 for(const root of roots){const reveal=root.querySelector('[data-control="reveal"]');if(reveal&&!reveal.checked)reveal.click()}
 await Promise.resolve();await Promise.resolve()
 const overflow=document.documentElement.scrollWidth>document.documentElement.clientWidth+1
 const controls=roots.flatMap(root=>[...root.querySelectorAll('input,select,button')].map(el=>{const r=el.getBoundingClientRect(),p=root.getBoundingClientRect();return {key:el.dataset.control||el.textContent.trim(),left:r.left,right:r.right,width:r.width,inside:r.left>=p.left-1&&r.right<=p.right+1&&r.width>0}}))
 if(overflow||controls.some(c=>!c.inside))throw Error('Responsive overflow '+JSON.stringify({overflow,controls}))
 if(document.documentElement.classList.contains('dark')!==expectedDark)throw Error('Theme mismatch')
 return {passed:true,url:location.href,width:innerWidth,height:innerHeight,clientWidth:document.documentElement.clientWidth,scrollWidth:document.documentElement.scrollWidth,dark:expectedDark,background:getComputedStyle(document.body).backgroundColor,widgets:roots.map(root=>({name:root.querySelector('h3').textContent,width:root.getBoundingClientRect().width,height:root.getBoundingClientRect().height})),controls:controls.length}
}
