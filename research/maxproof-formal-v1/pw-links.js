async page => {
 const base='http://127.0.0.1:4205/llm-from-zero/zh-cn/', results=[]
 const pairs=[['papers/','/papers/maxproof'],['labs/','/labs/proof-population'],['models/minimax-m3','/papers/maxproof'],['papers/minimax-m1-cispo','/papers/maxproof'],['course/11-reinforcement/answer-verifiers','/papers/maxproof#judge-agreement'],['papers/maxproof','/labs/proof-population'],['labs/proof-population','/papers/maxproof']]
 for(const [from,to] of pairs){
  await page.goto(base+from);await page.locator('.vp-doc h1').waitFor()
  const links=page.locator('.vp-doc a');const hrefs=await links.evaluateAll(as=>as.map(a=>a.getAttribute('href')))
  const href=hrefs.find(h=>h&&h.endsWith(to));if(!href)throw Error('Missing '+from+' -> '+to)
  const target=page.locator('.vp-doc a').all();let clicked=false
  for(const a of await target){if(await a.getAttribute('href')===href){await a.click();clicked=true;break}}
  if(!clicked)throw Error('Not clicked')
  await page.waitForFunction(to=>location.pathname+location.hash==='/llm-from-zero/zh-cn'+to,to)
  await page.locator('.vp-doc h1').waitFor();results.push({from,to,href,url:page.url(),title:await page.locator('.vp-doc h1').innerText()})
 }
 return {passed:true,results}
}
