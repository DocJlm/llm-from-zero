async page => {
 const base='http://127.0.0.1:4198/llm-from-zero/zh-cn/',screenshots=[],routes=[]
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 for(const route of ['models/glm53','papers/sao','papers/mhc','labs/index-pool','labs/mhc-mixing','labs/sao-credit']){
  const r=await page.goto(base+route);await page.locator('.vp-doc h1').waitFor()
  if(r.status()!==200)throw new Error('Route failed '+route)
  routes.push({route,status:r.status(),title:await page.locator('.vp-doc h1').innerText()})
 }
 async function shot(name,target){
  await target.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100))
  await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'))
  if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('Horizontal page overflow '+name)
  const path='output/playwright/glm53-formal/final-v4/'+name+'.png';await page.screenshot({path});screenshots.push(path)
 }
 await page.goto(base+'models/glm53');await page.locator('.vp-doc h1').waitFor()
 const q='三题各尝试两次，只有前两题各成功一次，为什么会得到2/6或2/3？'
 const summary=page.locator('.vp-doc summary').filter({hasText:q})
 if(await summary.count()!==1)throw new Error('Corrected question absent')
 await summary.click();const answer=await summary.locator('..').innerText()
 if(!answer.includes('以尝试次数为分母')||!answer.includes('至少一次成功'))throw new Error('Answer context missing')
 await shot('model-question-desktop',summary)
 await page.setViewportSize({width:390,height:844});await shot('model-question-390',summary)
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'})
 await page.waitForFunction(()=>document.documentElement.classList.contains('dark'))
 await shot('model-question-320-dark',summary)
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 await page.goto(base+'labs/sao-credit');await page.locator('.vp-doc h1').waitFor()
 const code=page.locator('.vp-doc pre code').first(),command=await code.innerText()
 if(command.trim()!=='python -B -X utf8 run.py --out my-sao-credit')throw new Error('Incorrect standalone command '+command)
 if(!(await page.locator('.vp-doc').innerText()).includes('在解压后的lab134目录，用Python 3运行'))throw new Error('Working directory missing')
 await shot('credit-heading-desktop',page.locator('.vp-doc h1'))
 await page.setViewportSize({width:390,height:844});await shot('credit-command-390',code)
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'})
 await page.waitForFunction(()=>document.documentElement.classList.contains('dark'));await shot('credit-command-320-dark',code)
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 const report={passed:true,routes,question:q,answer,command:command.trim(),viewports:[1365,390,320],screenshots}
 page.__glm53Audit.corrections=report;return report
}
