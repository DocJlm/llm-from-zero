async page => {
  page.unifiedFormalQA={errors:[],console:[],failedRequests:[],badResponses:[]}
  page.on('pageerror',e=>page.unifiedFormalQA.errors.push(String(e)))
  page.on('console',m=>{if(['error','warning'].includes(m.type()))page.unifiedFormalQA.console.push({type:m.type(),text:m.text()})})
  page.on('requestfailed',r=>page.unifiedFormalQA.failedRequests.push({url:r.url(),failure:r.failure()}))
  page.on('response',r=>{if(r.status()>=400)page.unifiedFormalQA.badResponses.push({status:r.status(),url:r.url()})})
  await page.setViewportSize({width:1440,height:1000})
  await page.goto('http://127.0.0.1:4188/llm-from-zero/zh-cn/course/16-multimodal/unified-multimodal')
  await page.waitForFunction(()=>document.querySelectorAll('[data-unified-mode]').length===6)
  await page.evaluate(()=>document.fonts.ready)
  const counts=await page.locator('.vp-doc').evaluate(e=>({h1:e.querySelector('h1')?.textContent,h2:e.querySelectorAll('h2').length,h3:e.querySelectorAll('h3').length,math:e.querySelectorAll('.katex').length,mathErrors:e.querySelectorAll('.katex-error').length,details:e.querySelectorAll('details').length}))
  return {passed:counts.h2===9&&counts.h3===122&&counts.math===312&&counts.mathErrors===0&&Object.values(page.unifiedFormalQA).every(a=>!a.length),
    url:page.url(),title:await page.title(),counts,
    modes:await page.locator('[data-unified-mode]').evaluateAll(es=>es.map(e=>e.dataset.unifiedMode)),
    header:await page.getByRole('banner').ariaSnapshot(),toolbar:await page.locator('.reading-toolbar').ariaSnapshot(),
    pager:await page.getByRole('navigation',{name:'Pager',exact:true}).ariaSnapshot(),
    related:await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).ariaSnapshot(),
    firstWidget:await page.locator('[data-unified-mode="vocabulary"]').ariaSnapshot(),diagnostics:page.unifiedFormalQA}
}
