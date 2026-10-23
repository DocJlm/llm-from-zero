async page => {
 if(new URL(page.url()).hash)throw new Error('Bookmark test requires an articleURL without explicitsectionhash');
 const id='model-minimax-m2-followups',screenshots=[]
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();const font=page.getByRole('slider',{name:/^字号/}),maximum=await font.getAttribute('max');await font.focus();await font.press('End')
 const computed=await page.locator('.vp-doc p').first().evaluate(el=>getComputedStyle(el).fontSize);if(parseFloat(computed)!==Number(maximum))throw new Error('font mismatch')
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.setViewportSize({width:390,height:844});await page.locator('.vp-doc h2').first().evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'))
 const shot='output/playwright/minimax-followups-formal/v2/model-font22-390.png';await page.screenshot({path:shot});screenshots.push(shot);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('font overflow')
 await page.setViewportSize({width:1365,height:1000});await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.getByRole('button',{name:'阅读设置',exact:true}).click()
 if(await page.getByRole('button',{name:'收藏本篇',exact:true}).count())await page.getByRole('button',{name:'收藏本篇',exact:true}).click()
 await page.waitForFunction(id=>JSON.parse(localStorage.getItem('llm0-favorites-v1')||'[]').includes(id),id)
 const target=await page.evaluate(()=>{const y=Math.round(Math.min(4000,(document.documentElement.scrollHeight-innerHeight)*.65));scrollTo(0,y);return y})
 await page.waitForFunction(y=>{const b=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null');return b&&Math.abs(b.scrollY-y)<60},target)
 const before=await page.evaluate(()=>JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)));await page.reload();await page.waitForFunction(y=>Math.abs(scrollY-y)<100,before.scrollY);const restored=await page.evaluate(()=>scrollY)
 await page.getByRole('button',{name:/按回车回到顶部/}).press('Enter');await page.waitForFunction(()=>scrollY<10);await page.getByRole('link',{name:'我的阅读',exact:true}).click();await page.locator('.reading-library').waitFor({state:'visible'})
 const saved=await page.locator('.saved-item').allTextContents();if(!saved.some(x=>x.includes('分数提高时')))throw new Error('favorite missing')
 const path='output/playwright/minimax-followups-formal/v2/reading-library.png';await page.screenshot({path});screenshots.push(path)
 const report={passed:true,maximum,computed,font_reset:true,favorite:id,before,restored,keyboard_top:true,saved,screenshots};page.__mmAudit.reading=report;return report
}
