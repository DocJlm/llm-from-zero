async page => {
 const general=await page.getByRole('option').getByRole('link').evaluateAll(a=>a.map(x=>({text:x.textContent,href:x.getAttribute('href')})))
 for(const suffix of ['/papers/chatglm#','/models/chatglm-glm4#','/labs/chatglm-context-budget#'])if(!general.some(x=>x.href.includes(suffix)))throw new Error('search missing new page '+suffix)
 const screenshots=[],queries=[]
 const first='output/playwright/chatglm-formal-final/search-chatglm.png';await page.screenshot({path:first});screenshots.push(first)
 for(const [q,suffix] of [['先认清发布版本','/labs/chatglm-context-budget#'],['ChatGLM到2024','/models/chatglm-glm4#'],['分母可能不同','/papers/chatglm#_4-']]){
  await page.getByRole('searchbox').fill(q)
  await page.waitForFunction(s=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(s)),suffix)
  queries.push({query:q,links:await page.getByRole('option').getByRole('link').evaluateAll(a=>a.map(x=>({text:x.textContent,href:x.getAttribute('href')})))})
 }
 const specific='output/playwright/chatglm-formal-final/search-denominator.png';await page.screenshot({path:specific});screenshots.push(specific)
 await page.getByRole('option').getByRole('link').filter({hasText:'4 看似同一个分数，分母可能不同'}).first().click()
 await page.waitForFunction(()=>location.pathname.endsWith('/papers/chatglm')&&decodeURIComponent(location.hash).startsWith('#_4-'))
 await page.waitForFunction(()=>{const h=document.querySelectorAll('.vp-doc h2')[3];return h&&h.getBoundingClientRect().top>=0&&h.getBoundingClientRect().top<400})
 const landed={url:page.url(),heading:await page.locator('.vp-doc h2').nth(3).innerText(),top:await page.locator('.vp-doc h2').nth(3).evaluate(el=>el.getBoundingClientRect().top)}
 const landing='output/playwright/chatglm-formal-final/search-landing.png';await page.screenshot({path:landing});screenshots.push(landing)
 await page.getByRole('link',{name:'我的阅读',exact:true}).click()
 return {passed:true,general_results:general,queries,landed,screenshots}
}
