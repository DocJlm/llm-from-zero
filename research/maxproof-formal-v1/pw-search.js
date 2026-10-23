async page => {
 await page.setViewportSize({width:1365,height:1000});await page.getByRole('button',{name:'搜索教程',exact:true}).click();const queries=[],shots=[]
 for(const [query,suffix,key,name]of [['MaxProof','/papers/maxproof#','MaxProof','paper'],['Lab144','/labs/proof-population#','Lab144','lab'],['共同盲点','/papers/maxproof#judge-agreement','共同盲点','section']]){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0)
  await page.getByRole('searchbox').fill(query);await page.waitForFunction(({suffix,key})=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)),{suffix,key})
  const links=await page.getByRole('option').getByRole('link').evaluateAll(as=>as.map(a=>({text:a.textContent,href:a.getAttribute('href')})));queries.push({query,rank:links.findIndex(a=>a.href.includes(suffix)&&a.text.includes(key))+1,links})
  const path='output/playwright/maxproof-formal/search-'+name+'.png';await page.screenshot({path,timeout:15000});shots.push(path)
 }
 await page.getByRole('option').getByRole('link').filter({hasText:'共同盲点'}).first().click();await page.waitForFunction(()=>location.pathname.endsWith('/papers/maxproof')&&location.hash==='#judge-agreement')
 await page.waitForFunction(()=>{const heading=document.getElementById('judge-agreement');if(!heading)return false;const r=heading.getBoundingClientRect();return r.top>=0&&r.top<400})
 return {passed:true,queries,landing:{url:page.url(),top:await page.locator('#judge-agreement').evaluate(el=>el.getBoundingClientRect().top)},screenshots:shots}
}
