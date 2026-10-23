async page => {
 const kind=page.url().includes('/papers/')?'paper':'lab',shots=[],layout=[]
 const h2=await page.locator('.vp-doc h2').count(),answers=page.locator('.vp-doc details')
 if(h2!==8||await answers.count()!==6||await page.locator('.katex-error').count())throw Error('Article structure')
 const answerChecks=[]
 for(let i=0;i<6;i++){const item=answers.nth(i);await item.locator('summary').click();const content=await item.innerText();if(content.length<30)throw Error('Empty answer');answerChecks.push({index:i,opened:await item.getAttribute('open')!==null,text_length:content.length});await item.locator('summary').click()}
 const formulas=await page.locator('.vp-doc .katex-display').count();if(formulas!==(kind==='paper'?4:2))throw Error('Formula count')
 const regions=[['probability','[data-judge-agreement]'],['selection','[data-proof-selection]']]
 const capture=async(name,selector,position='top')=>{
  await page.locator(selector).evaluate((el,position)=>{const y=position==='bottom'?el.getBoundingClientRect().bottom+scrollY-innerHeight+30:el.getBoundingClientRect().top+scrollY-(innerWidth<960?135:95);scrollTo(0,y)},position)
  const filename='output/playwright/maxproof-formal/'+kind+'-'+name+'-v2.png';await page.screenshot({path:filename,animations:'disabled',timeout:15000});shots.push(filename)
 }
 await page.setViewportSize({width:1365,height:2000});await page.emulateMedia({colorScheme:'light',reducedMotion:'reduce'})
 await page.getByRole('checkbox',{name:'显示独立精确检查（不参与选答）',exact:true}).check()
 for(const [name,selector]of regions)await capture(name+'-wide',selector)
 const width=kind==='paper'?320:390,scheme=kind==='paper'?'light':'dark'
 await page.setViewportSize({width,height:844});await page.emulateMedia({colorScheme:scheme,reducedMotion:'reduce'})
 await page.waitForFunction(dark=>document.documentElement.classList.contains('dark')===dark,scheme==='dark')
 for(const [name,selector]of regions){await capture(name+'-'+width+'-top',selector);if(name==='selection')await capture(name+'-'+width+'-candidate-b',selector+' [data-candidate="B"]');await capture(name+'-'+width+'-bottom',selector,'bottom')}
 const geometry=await page.evaluate(()=>({width:innerWidth,client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,dark:document.documentElement.classList.contains('dark')}));if(geometry.scroll>geometry.client+1)throw Error('Horizontal overflow');layout.push(geometry)
 const result={passed:true,kind,url:page.url(),headings:h2,answers:answerChecks,formulas,layout,screenshots:shots,errors:page.__maxproofAudit.errors};if(result.errors.length)throw Error('Page errors')
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light',reducedMotion:'reduce'})
 return result
}
