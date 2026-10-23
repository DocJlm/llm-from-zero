async page => {
 const base='http://127.0.0.1:4207/llm-from-zero/zh-cn/',checks=[]
 for(const from of ['models/hunyuan-dense','models/hunyuan-a13b','papers/hunyuan-a13b','labs/mode-boundaries']){
  await page.goto(base+from);await page.locator('[data-head-geometry]').waitFor()
  for(const to of ['models/hunyuan-dense','models/hunyuan-a13b','papers/hunyuan-a13b','labs/mode-boundaries'].filter(x=>x!==from)){
   const link=page.locator('.vp-doc a[href="/llm-from-zero/zh-cn/'+to+'"]').first();await link.click();await page.waitForFunction(p=>location.pathname.endsWith(p),'/'+to);await page.locator('[data-mode-boundary]').waitFor();checks.push({from,to});await page.goto(base+from);await page.locator('[data-head-geometry]').waitFor()
  }
 }
 return {passed:true,checks}
}
