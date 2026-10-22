async page => {
 const name=page.url().split('/').pop(),expected={
  glm53:{sections:8,answers:6,formulas:0},sao:{sections:8,answers:6,formulas:5},mhc:{sections:8,answers:6,formulas:5},
  'index-pool':{sections:8,answers:6,formulas:1},'sao-credit':{sections:6,answers:0,formulas:0},'mhc-mixing':{sections:6,answers:0,formulas:0}
 }[name]
 if(!expected)throw new Error('unknown article')
 const screenshots=[],answers=[]
 async function shot(suffix,target){await page.mouse.move(1,1);await target.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));const path='output/playwright/glm53-formal/final-v2/article-'+name+'-'+suffix+'.png';await page.screenshot({path});screenshots.push(path);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('article horizontal overflow '+name+' '+suffix)}
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 const title=await page.locator('.vp-doc h1').innerText(),headings=await page.locator('.vp-doc h2').allTextContents()
 if(headings.length!==expected.sections)throw new Error('section count '+name)
 await shot('heading',page.locator('.vp-doc h1'))
 const formulas=await page.locator('.vp-doc .katex-display').count();if(formulas!==expected.formulas)throw new Error('display formula count '+name)
 if(formulas)await shot('formula',page.locator('.vp-doc .katex-display').first())
 const details=await page.locator('.vp-doc details').all();if(details.length!==expected.answers)throw new Error('answer count')
 for(const d of details){await d.locator('summary').click();if(await d.getAttribute('open')===null||await d.locator('p').count()===0)throw new Error('missing opened answer');answers.push(await d.innerText())}
 if(details.length)await shot('answers',details[0])
 const evidence=page.locator('.vp-doc h2').nth(Math.min(5,headings.length-1))
 await page.setViewportSize({width:390,height:844});await shot('390-evidence',evidence)
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'));await shot('320-dark',evidence)
 const broken=await page.locator('.vp-doc img').evaluateAll(imgs=>imgs.filter(i=>!i.complete||i.naturalWidth===0).map(i=>i.src));if(broken.length)throw new Error('broken image')
 const links=await page.locator('.vp-doc a[href]').evaluateAll(as=>as.filter(a=>a.hash&&a.origin===location.origin&&a.pathname===location.pathname).map(a=>({href:a.getAttribute('href'),exists:!!document.getElementById(decodeURIComponent(a.hash.slice(1)))})))
 if(links.some(x=>!x.exists))throw new Error('missing same-page anchor')
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 const report={passed:true,name,title,sections:headings.length,formulas,answers,internal_fragment_links:links,screenshots}
 page.__glm53Audit.articles??=[];page.__glm53Audit.articles.push(report);return report
}
