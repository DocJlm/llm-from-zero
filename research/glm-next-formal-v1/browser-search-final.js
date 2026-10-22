async page => {
 const queries=[],screenshots=[]
 for(const [q,suffix,key,name] of [['草稿被拒绝之后','/labs/bebop-rejection#','草稿被拒绝之后','lab'],['GLM 5.1到5.2','/models/glm51-glm52#','GLM 5.1到5.2','model'],['图表真正支持','/papers/bebop#_6-','图表真正支持','section']]){
  await page.getByRole('searchbox').fill(q)
  await page.waitForFunction(({suffix,key})=>Array.from(document.querySelectorAll('[role="option"] a')).some(a=>a.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)),{suffix,key})
  const links=await page.getByRole('option').getByRole('link').evaluateAll(a=>a.map(x=>({text:x.textContent,href:x.getAttribute('href')})))
  const path='output/playwright/glm-next-formal/final-v2/search-'+name+'.png';await page.mouse.move(1,1);await page.screenshot({path});screenshots.push(path);queries.push({query:q,links})
 }
 await page.getByRole('option').getByRole('link').filter({hasText:'6. 图表真正支持多少结论？'}).first().click()
 await page.waitForFunction(()=>location.pathname.endsWith('/papers/bebop')&&decodeURIComponent(location.hash).startsWith('#_6-'))
 await page.waitForFunction(()=>{const el=document.querySelectorAll('.vp-doc h2')[5];return el&&el.getBoundingClientRect().top>=0&&el.getBoundingClientRect().top<400})
 await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'))
 const landed={url:page.url(),heading:await page.locator('.vp-doc h2').nth(5).innerText(),top:await page.locator('.vp-doc h2').nth(5).evaluate(el=>el.getBoundingClientRect().top)}
 const path='output/playwright/glm-next-formal/final-v2/search-landing.png';await page.screenshot({path});screenshots.push(path)
 await page.getByRole('link',{name:'我的阅读',exact:true}).click()
 return {passed:true,queries,landed,screenshots,wait_condition:'current query must have a matching result; rank is recorded, not prescribed; target section is below two synchronous interactions'}
}
