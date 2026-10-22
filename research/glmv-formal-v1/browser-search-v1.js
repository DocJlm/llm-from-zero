async page => {
 const general=await page.getByRole('option').getByRole('link').evaluateAll(a=>a.map(x=>({text:x.textContent,href:x.getAttribute('href')})))
 for(const suffix of ['/papers/glmv#','/models/glmv#'])if(!general.some(x=>x.href.includes(suffix)))throw new Error('search missing '+suffix)
 const screenshots=[],queries=[]
 const first='output/playwright/glmv-formal/search-glmv.png';await page.screenshot({path:first});screenshots.push(first)
 for(const [q,suffix] of [['多采一些答案','/labs/glmv-curriculum-sampling#'],['从看清一张图','/models/glmv#'],['课程采样 扩采样 两层选择','/papers/glmv#_5-']]){
  await page.getByRole('searchbox').fill(q)
  await page.waitForFunction(s=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(s)),suffix)
  queries.push({query:q,links:await page.getByRole('option').getByRole('link').evaluateAll(a=>a.map(x=>({text:x.textContent,href:x.getAttribute('href')})))})
 }
 const specific='output/playwright/glmv-formal/search-curriculum.png';await page.screenshot({path:specific});screenshots.push(specific)
 await page.getByRole('option').getByRole('link').filter({hasText:'5. 课程采样与扩采样：两层选择'}).first().click()
 await page.waitForFunction(()=>location.pathname.endsWith('/papers/glmv')&&decodeURIComponent(location.hash).startsWith('#_5-'))
 await page.waitForFunction(()=>{const h=document.querySelectorAll('.vp-doc h2')[4];return h&&h.getBoundingClientRect().top>=0&&h.getBoundingClientRect().top<400})
 const landed={url:page.url(),heading:await page.locator('.vp-doc h2').nth(4).innerText(),top:await page.locator('.vp-doc h2').nth(4).evaluate(el=>el.getBoundingClientRect().top)}
 const landing='output/playwright/glmv-formal/search-landing.png';await page.screenshot({path:landing});screenshots.push(landing)
 await page.getByRole('link',{name:'我的阅读',exact:true}).click()
 return {passed:true,general_results:general,queries,landed,screenshots}
}
