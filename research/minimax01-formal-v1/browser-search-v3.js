async page => {
 await page.setViewportSize({width:1365,height:1000});await page.getByRole('button',{name:'搜索教程',exact:true}).click()
 const queries=[],screenshots=[]
 for(const [q,suffix,key,name] of [
  ['MiniMax 线性状态与长上下文','/models/minimax01#','线性状态与长上下文','model'],
  ['长窗口为什么还会找错答案','/papers/minimax01#','长窗口为什么还会找错答案','paper'],
  ['Lab136 线性状态','/labs/lightning-state#','Lab136','lab'],
  ['同一篇论文 为什么能有不同的运行边界','/models/minimax01#text-code','同一篇论文','section']
 ]){
  await page.getByRole('searchbox').fill(q)
  await page.waitForFunction(({suffix,key})=>Array.from(document.querySelectorAll('[role="option"] a')).some(a=>a.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)),{suffix,key})
  const links=await page.getByRole('option').getByRole('link').evaluateAll(as=>as.map(a=>({text:a.textContent,href:a.getAttribute('href')})))
  const rank=links.findIndex(x=>x.href.includes(suffix)&&x.text.includes(key))+1
  queries.push({query:q,rank,links});const path='output/playwright/minimax01-formal/v3/search-'+name+'.png';await page.screenshot({path});screenshots.push(path)
 }
 await page.getByRole('option').getByRole('link').filter({hasText:'同一篇论文'}).first().click()
 await page.waitForFunction(()=>location.pathname.endsWith('/models/minimax01')&&location.hash==='#text-code')
 await page.waitForFunction(()=>{const h=document.getElementById('text-code');return h&&h.getBoundingClientRect().top>=0&&h.getBoundingClientRect().top<400})
 const landing={url:page.url(),top:await page.locator('#text-code').evaluate(el=>el.getBoundingClientRect().top)}
 const path='output/playwright/minimax01-formal/v3/search-section-landing.png';await page.screenshot({path});screenshots.push(path)
 const report={passed:true,queries,landing,screenshots};page.__mmAudit.searchV3=report;return report
}
