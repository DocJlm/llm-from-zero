async page => {
 const base='http://127.0.0.1:4206/llm-from-zero/zh-cn/',results=[]
 const pairs=[['models/','/models/hunyuan-large'],['papers/','/papers/hunyuan-large'],['labs/','/labs/expert-cache'],['course/09-modern-architectures/mixture-of-experts','/models/hunyuan-large#capacity-order'],['course/09-modern-architectures/scaling-laws','/models/hunyuan-large'],['course/06-transformer/causal-attention','/labs/expert-cache#cache-contract'],['models/hunyuan-large','/papers/hunyuan-large'],['papers/hunyuan-large','/labs/expert-cache'],['labs/expert-cache','/models/hunyuan-large']]
 for(const [from,to]of pairs){await page.goto(base+from);await page.locator('.vp-doc h1').waitFor();const hrefs=await page.locator('.vp-doc a').evaluateAll(as=>as.map(a=>a.getAttribute('href'))),href=hrefs.find(h=>h?.endsWith(to));if(!href)throw Error('Missing link '+from+' '+to);for(const a of await page.locator('.vp-doc a').all()){if(await a.getAttribute('href')===href){await a.click();break}}await page.waitForFunction(to=>location.pathname+location.hash==='/llm-from-zero/zh-cn'+to,to);await page.locator('.vp-doc h1').waitFor();results.push({from,to,url:page.url()})}
 return {passed:true,results}
}
