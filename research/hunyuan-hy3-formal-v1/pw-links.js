async page => {
 const base='http://127.0.0.1:4209/llm-from-zero/zh-cn/',checks=[]
 for(const from of ['models/hunyuan-hy3','papers/hunyuan-hy3','labs/rule-drafts']){
  await page.goto(base+from);await page.locator('[data-rule-revision]').waitFor()
  for(const to of ['models/hunyuan-hy3','papers/hunyuan-hy3','labs/rule-drafts'].filter(x=>x!==from)){
   const link=page.locator('.vp-doc a[href="/llm-from-zero/zh-cn/'+to+'"]').first();await link.click();await page.waitForFunction(p=>location.pathname.endsWith(p),'/'+to);await page.locator('[data-draft-verification]').waitFor();checks.push({from,to});await page.goto(base+from);await page.locator('[data-rule-revision]').waitFor()
  }
 }
 return {passed:true,checks}
}
