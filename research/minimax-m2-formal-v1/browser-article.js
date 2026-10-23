async page => {
 const kind=page.url().includes('/models/')?'model':page.url().includes('/papers/')?'paper':'lab',screenshots=[];
 const doc=page.locator('.vp-doc');await doc.locator('h1').waitFor({state:'visible'});await page.waitForLoadState('networkidle');
 const h2=await doc.locator('h2').allTextContents();if(h2.length!==8)throw new Error(kind+' h2 count '+h2.length);
 const details=doc.locator('details');if(await details.count()!==6)throw new Error(kind+' answers');
 for(const detail of await details.all()){await detail.locator('summary').click();if(await detail.getAttribute('open')===null)throw new Error('details not open');if((await detail.innerText()).trim().length<25)throw new Error('empty answer');}
 const formulas=await doc.locator('.katex-display').count();if(formulas!==({model:0,paper:3,lab:1}[kind]))throw new Error('formula count '+kind+' '+formulas);
 if(await doc.locator('.katex-error').count())throw new Error('KaTeX error');
 const internal=await doc.getByRole('link').evaluateAll(as=>as.map(a=>({text:a.textContent,href:a.getAttribute('href')})).filter(a=>a.href?.includes('/zh-cn/')));
 if(!internal.some(a=>a.href.includes(kind==='model'?'/papers/minimax-m2-forge':'/models/minimax-m2')))throw new Error('missing counterpart crosslink');
 async function shot(name,target){await target.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-95));await page.mouse.move(1,1);await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));const path='output/playwright/minimax-m2-formal/v1/'+name+'.png';await page.screenshot({path});screenshots.push(path);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('horizontal page overflow');}
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});await shot(kind+'-article-top',doc.locator('h1'));
 const midpoint=kind==='lab'?doc.getByRole('heading',{name:/^8\. 完成与停止条件/}):kind==='paper'?doc.locator('.katex-display').first():doc.locator('#task-order');
 await shot(kind+'-article-middle',midpoint);await page.setViewportSize({width:390,height:844});await shot(kind+'-answers-390',details.nth(4));
 await page.setViewportSize({width:1365,height:1000});
 const report={passed:true,kind,sections:h2,answers_open:6,display_formulas:formulas,internal_crosslinks:internal,screenshots};page.__mmAudit.articles??=[];page.__mmAudit.articles.push(report);return report;
}
