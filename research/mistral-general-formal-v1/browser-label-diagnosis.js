async page => {
 const target=page.locator('[data-revision-ledger] .mg-events li>span').first();
 const styles=await target.evaluate(el=>{const rows=[];for(let x=el;x;x=x.parentElement){const s=getComputedStyle(x);rows.push({tag:x.tagName,classes:x.className,color:s.color,background:s.backgroundColor,warn:s.getPropertyValue('--mg-warn')})}return rows});
 await target.scrollIntoViewIfNeeded();const screenshot='output/playwright/mistral-general-formal-v1/production-v1/visual/label-contrast-failure.png';await page.screenshot({path:screenshot,animations:'disabled'});
 return {url:page.url(),viewport:page.viewportSize(),dark:await page.evaluate(()=>document.documentElement.classList.contains('dark')),styles,screenshot,audit:page.__mistralGeneralAudit};
}
