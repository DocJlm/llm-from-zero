async page => {
 const kind=page.url().includes('/models/')?'model':page.url().includes('/papers/')?'paper':'lab',screenshots=[],layouts=[],answerChecks=[]
 await page.locator('[data-expert-capacity]').waitFor();await page.locator('[data-kv-storage]').waitFor()
 if(await page.locator('.vp-doc h2').count()!==8||await page.locator('.vp-doc details').count()!==6||await page.locator('.katex-error').count())throw Error('Article structure')
 const formulas=await page.locator('.vp-doc .katex-display').count();if(formulas!==(kind==='lab'?1:4))throw Error('Formulas')
 for(let i=0;i<6;i++){const item=page.locator('.vp-doc details').nth(i);await item.locator('summary').click();if(await item.getAttribute('open')===null||(await item.innerText()).length<30)throw Error('Answer');answerChecks.push(i+1);await item.locator('summary').click()}
 for(const dark of [false,true])for(const width of [320,390,768,1365]){
  await page.setViewportSize({width,height:1000});await page.emulateMedia({colorScheme:dark?'dark':'light',reducedMotion:'reduce'});await page.waitForFunction(d=>document.documentElement.classList.contains('dark')===d,dark)
  const row=await page.evaluate(()=>{const over=[];for(const root of document.querySelectorAll('[data-expert-capacity],[data-kv-storage]')){const r=root.getBoundingClientRect();for(const e of root.querySelectorAll('p,li,label,button,dt,dd,strong,small')){const b=e.getBoundingClientRect();if(b.width&&((b.left<r.left-1)||(b.right>r.right+1)))over.push({text:e.textContent.slice(0,50),left:b.left,right:b.right,rootLeft:r.left,rootRight:r.right})}}return {width:innerWidth,dark:document.documentElement.classList.contains('dark'),client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,over}})
  if(row.scroll>row.client+1||row.over.length)throw Error('Layout '+JSON.stringify(row));layouts.push(row)
 }
 await page.setViewportSize({width:1365,height:2000});await page.emulateMedia({colorScheme:'light',reducedMotion:'reduce'});await page.waitForFunction(()=>!document.documentElement.classList.contains('dark'))
 for(const [name,selector]of [['route','[data-expert-capacity]'],['cache','[data-kv-storage]']]){
  await page.locator(selector).evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));const file='output/playwright/hunyuan-large-formal/'+kind+'-'+name+'-wide-v1.png';await page.screenshot({path:file,animations:'disabled',timeout:15000});screenshots.push(file)
 }
 const width=kind==='paper'?390:320,dark=kind!=='model';await page.setViewportSize({width,height:844});await page.emulateMedia({colorScheme:dark?'dark':'light',reducedMotion:'reduce'});await page.waitForFunction(d=>document.documentElement.classList.contains('dark')===d,dark)
 for(const [name,selector]of [['route-top','[data-expert-capacity]'],['route-results','[data-expert-capacity] .route-loads'],['cache-top','[data-kv-storage]'],['cache-results','[data-kv-storage] .kv-selected']]){
  await page.locator(selector).evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-135));await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));const file='output/playwright/hunyuan-large-formal/'+kind+'-'+name+'-'+width+'-v1.png';await page.screenshot({path:file,animations:'disabled',timeout:15000});screenshots.push(file)
 }
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light',reducedMotion:'reduce'});return {passed:true,kind,url:page.url(),headings:8,answers:answerChecks,formulas,layouts,screenshots,errors:page.__hunyuanAudit.errors}
}
