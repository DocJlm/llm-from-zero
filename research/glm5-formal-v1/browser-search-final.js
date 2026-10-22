async page => {
 const queries=[],screenshots=[]
 for(const [q,suffix,key,name] of [['同样的权重数值','/labs/glm5-async-credit#','同样的权重数值','lab'],['一段任务跨过几次','/models/glm5#','一段任务跨过几次','model'],['复制样本 中心化','/papers/glm5#_6-','复制样本','section']]){
  await page.getByRole('searchbox').fill(q)
  await page.waitForFunction(({suffix,key})=>{const a=document.querySelector('[role="option"] a');return a?.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)},{suffix,key})
  const links=await page.getByRole('option').getByRole('link').evaluateAll(a=>a.map(x=>({text:x.textContent,href:x.getAttribute('href')})))
  const path='output/playwright/glm5-formal/final/search-'+name+'.png';await page.mouse.move(1,1);await page.screenshot({path});screenshots.push(path);queries.push({query:q,links})
 }
 await page.getByRole('option').getByRole('link').filter({hasText:'6. 复制样本、中心化与分母'}).first().click()
 await page.waitForFunction(()=>location.pathname.endsWith('/papers/glm5')&&decodeURIComponent(location.hash).startsWith('#_6-'))
 await page.waitForFunction(()=>{const el=document.querySelectorAll('.vp-doc h2')[5];return el&&el.getBoundingClientRect().top>=0&&el.getBoundingClientRect().top<400})
 await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'))
 const landed={url:page.url(),heading:await page.locator('.vp-doc h2').nth(5).innerText(),top:await page.locator('.vp-doc h2').nth(5).evaluate(el=>el.getBoundingClientRect().top)}
 const path='output/playwright/glm5-formal/final/search-landing.png';await page.screenshot({path});screenshots.push(path)
 await page.getByRole('link',{name:'我的阅读',exact:true}).click()
 return {passed:true,queries,landed,screenshots,wait_condition:'first search result must match each current query, including target section after synchronous interaction'}
}
