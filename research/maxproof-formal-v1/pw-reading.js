async page => {
 if(new URL(page.url()).hash||!page.url().endsWith('/papers/maxproof'))throw Error('Clean paper URL required')
 const id='paper-maxproof',shots=[]
 await page.getByRole('button',{name:'阅读设置',exact:true}).click()
 const slider=page.getByRole('slider',{name:/^字号/}),maximum=await slider.getAttribute('max');await slider.focus();await slider.press('End')
 await page.waitForFunction(maximum=>parseFloat(getComputedStyle(document.querySelector('.vp-doc p')).fontSize)===Number(maximum),maximum)
 await page.getByRole('button',{name:'阅读设置',exact:true}).click()
 const layouts=[]
 for(const width of [320,390]){await page.setViewportSize({width,height:844});await page.locator('.vp-doc h2').first().evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-135));const g=await page.evaluate(()=>({width:innerWidth,font:getComputedStyle(document.querySelector('.vp-doc p')).fontSize,client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));if(g.scroll>g.client+1)throw Error('Font overflow');layouts.push(g);const path='output/playwright/maxproof-formal/paper-font22-'+width+'.png';await page.screenshot({path,animations:'disabled',timeout:15000});shots.push(path)}
 await page.setViewportSize({width:1365,height:1000});await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.getByRole('button',{name:'阅读设置',exact:true}).click()
 if(await page.getByRole('button',{name:'收藏本篇',exact:true}).count())await page.getByRole('button',{name:'收藏本篇',exact:true}).click()
 await page.waitForFunction(id=>JSON.parse(localStorage.getItem('llm0-favorites-v1')||'[]').includes(id),id)
 const target=await page.evaluate(()=>{const y=Math.round(Math.min(4000,(document.documentElement.scrollHeight-innerHeight)*.65));scrollTo(0,y);return y})
 await page.waitForFunction(y=>{const b=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null');return b&&Math.abs(b.scrollY-y)<60},target)
 const before=await page.evaluate(()=>JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)));await page.reload();await page.waitForFunction(y=>Math.abs(scrollY-y)<100,before.scrollY);const restored=await page.evaluate(()=>scrollY)
 await page.getByRole('button',{name:/按回车回到顶部/}).press('Enter');await page.waitForFunction(()=>scrollY<10)
 await page.getByRole('link',{name:'我的阅读',exact:true}).click();await page.locator('.reading-library').waitFor({state:'visible'});const saved=await page.locator('.saved-item').allTextContents();if(!saved.some(s=>s.includes('MaxProof')))throw Error('Favorite missing')
 const path='output/playwright/maxproof-formal/reading-library.png';await page.screenshot({path,timeout:15000});shots.push(path)
 return {passed:true,id,maximum,layouts,before,restored,keyboard_top:true,saved,screenshots:shots}
}
