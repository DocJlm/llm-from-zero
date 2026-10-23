async page => {
 await page.locator('[data-mode-boundary] input[type=range]').evaluate(el=>{window.__rangeEvents=[];for(const type of ['input','change','keydown','keyup'])el.addEventListener(type,e=>window.__rangeEvents.push({type,key:e.key,value:el.value,trusted:e.isTrusted,defaultPrevented:e.defaultPrevented,count:el.closest('section').querySelector('[data-value=consumed]').textContent}))})
 const el=page.locator('[data-mode-boundary] input[type=range]');await el.press('End');await el.press('Home');await el.press('ArrowRight');
 return await page.evaluate(()=>({events:window.__rangeEvents,range:document.querySelector('[data-mode-boundary] input').outerHTML,value:document.querySelector('[data-mode-boundary] input').value,count:document.querySelector('[data-mode-boundary] [data-value=consumed]').textContent,reason:document.querySelector('[data-mode-boundary] [data-value=reason]').textContent}))
}
