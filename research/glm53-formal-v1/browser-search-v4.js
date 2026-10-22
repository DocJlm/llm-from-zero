async page => {
 await page.setViewportSize({width:1365,height:1000})
 await page.getByRole('button',{name:'搜索教程',exact:true}).click()
 const queries=[],screenshots=[]
 for(const [q,suffix,key,name] of [
  ['GLM 5.3与Flash','/models/glm53#','GLM 5.3','glm53'],
  ['少等一组','/papers/sao#','少等一组','sao'],
  ['多路残差为什么要约束混合','/papers/mhc#','多路残差','mhc'],
  ['先选分组卡片','/labs/index-pool#','先选分组卡片','indexpool'],
  ['观察不是动作','/labs/sao-credit#','观察不是动作','credit'],
  ['多路混合保留了什么','/labs/mhc-mixing#','多路混合','mixing'],
  ['为什么单看混合矩阵','/papers/mhc#_5-','为什么单看混合矩阵','section']
 ]){
  await page.getByRole('searchbox').fill(q)
  await page.waitForFunction(({suffix,key})=>Array.from(document.querySelectorAll('[role="option"] a')).some(a=>a.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)),{suffix,key})
  const links=await page.getByRole('option').getByRole('link').evaluateAll(as=>as.map(a=>({text:a.textContent,href:a.getAttribute('href')})))
  const rank=links.findIndex(x=>x.href.includes(suffix)&&x.text.includes(key))+1
  const path='output/playwright/glm53-formal/final-v4/search-'+name+'.png';await page.mouse.move(1,1);await page.screenshot({path});screenshots.push(path);queries.push({query:q,rank,links})
 }
 await page.getByRole('option').getByRole('link').filter({hasText:'为什么单看混合矩阵'}).first().click()
 await page.waitForFunction(()=>location.pathname.endsWith('/papers/mhc')&&decodeURIComponent(location.hash).startsWith('#_5-'))
 await page.waitForFunction(()=>{const h=document.querySelectorAll('.vp-doc h2')[4];return h&&h.getBoundingClientRect().top>=0&&h.getBoundingClientRect().top<400})
 const landing={url:page.url(),heading:await page.locator('.vp-doc h2').nth(4).innerText(),top:await page.locator('.vp-doc h2').nth(4).evaluate(el=>el.getBoundingClientRect().top)}
 const path='output/playwright/glm53-formal/final-v4/search-section-landing.png';await page.screenshot({path});screenshots.push(path)
 await page.getByRole('link',{name:'GLM专题中的四路残差',exact:true}).click()
 await page.waitForFunction(()=>location.pathname.endsWith('/models/glm53')&&location.hash==='#streams')
 await page.waitForFunction(()=>{const h=document.getElementById('streams');return h&&h.getBoundingClientRect().top>=0&&h.getBoundingClientRect().top<400})
 const crossLink={url:page.url(),heading:await page.locator('#streams').innerText(),top:await page.locator('#streams').evaluate(el=>el.getBoundingClientRect().top)}
 const crossPath='output/playwright/glm53-formal/final-v4/crosslink-streams.png';await page.screenshot({path:crossPath});screenshots.push(crossPath)
 const report={passed:true,queries,landing,crossLink,screenshots}
 page.__glm53Audit.search=report;return report
}
