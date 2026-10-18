async page => {
  page.evidenceQA={errors:[],console:[],failedRequests:[],badResponses:[]}
  page.on('pageerror',e=>page.evidenceQA.errors.push(String(e)))
  page.on('console',m=>{if(['error','warning'].includes(m.type()))page.evidenceQA.console.push({type:m.type(),text:m.text()})})
  page.on('requestfailed',r=>page.evidenceQA.failedRequests.push({url:r.url(),failure:r.failure()}))
  page.on('response',r=>{if(r.status()>=400)page.evidenceQA.badResponses.push({status:r.status(),url:r.url()})})
  await page.setViewportSize({width:1440,height:1000})
  await page.goto('http://127.0.0.1:4189/llm-from-zero/zh-cn/course/16-multimodal/multimodal-evidence-assistant')
  await page.waitForFunction(()=>document.querySelectorAll('.en-lab').length===6)
  await page.evaluate(()=>document.fonts.ready)
  const counts=await page.locator('.vp-doc').evaluate(e=>({h1:e.querySelector('h1')?.textContent,h2:e.querySelectorAll('h2').length,h3:e.querySelectorAll('h3').length,math:e.querySelectorAll('.katex').length,mathErrors:e.querySelectorAll('.katex-error').length,images:[...e.querySelectorAll('img')].map(x=>({src:x.getAttribute('src'),loaded:x.complete&&x.naturalWidth>0})),ids:[...e.querySelectorAll('.en-lab')].map(x=>x.getAttribute('aria-labelledby'))}))
  await page.screenshot({path:'output/playwright/evidence1618-formal/course-desktop.png'})
  return {passed:counts.h2===8&&counts.h3===100&&counts.math===102&&counts.mathErrors===0&&counts.images.length===4&&counts.images.every(x=>x.loaded)&&new Set(counts.ids).size===6&&Object.values(page.evidenceQA).every(a=>!a.length),counts,
    toolbar:await page.locator('.reading-toolbar').ariaSnapshot(),pager:await page.getByRole('navigation',{name:'Pager',exact:true}).ariaSnapshot(),related:await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).ariaSnapshot(),widgets:await page.locator('.en-lab').evaluateAll(es=>es.map(e=>({mode:e.dataset.mode,text:e.innerText.slice(0,200)}))),diagnostics:page.evidenceQA}
}
