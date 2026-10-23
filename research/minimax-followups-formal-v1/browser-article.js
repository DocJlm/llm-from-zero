async page => {
 const kind=page.url().includes('/models/')?'model':'lab',screenshots=[],doc=page.locator('.vp-doc');await doc.locator('h1').waitFor({state:'visible'});await page.waitForLoadState('networkidle');
 const h2=await doc.locator('h2').allTextContents();if(h2.length!==8)throw new Error('section count '+kind);
 const answers=doc.locator('details').filter({hasText:'看答案'});if(await answers.count()!==6)throw new Error('answer count');
 for(const answer of await answers.all()){if(await answer.getAttribute('open')===null)await answer.locator('summary').click();if((await answer.innerText()).length<25)throw new Error('emptyanswer')}
 const formulas=await doc.locator('.katex-display').count();if(formulas!==({model:3,lab:1}[kind])||await doc.locator('.katex-error').count())throw new Error('formulas');
 if(kind==='lab'&&await doc.locator('h3').filter({hasText:/^[1-8]\. /}).count()!==8)throw new Error('full design sections');
 const links=await doc.getByRole('link').evaluateAll(as=>as.map(a=>({text:a.textContent,href:a.getAttribute('href')})).filter(a=>a.href?.includes('/zh-cn/')));
 if(!links.some(x=>x.href.includes(kind==='model'?'/labs/workflow-selection':'/models/minimax-m2-followups')))throw new Error('crosslink');
 async function shot(name,loc){await loc.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.mouse.move(1,1);await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow');const path=`output/playwright/minimax-followups-formal/v2/${name}.png`;await page.screenshot({path});screenshots.push(path)}
 await page.setViewportSize({width:1365,height:1000});await shot(kind+'-top',doc.locator('h1'));await shot(kind+'-middle',doc.locator(kind==='model'?'#selection-bias':'#full-design'));
 await page.setViewportSize({width:390,height:844});await shot(kind+'-answers-390',answers.nth(4));await page.setViewportSize({width:1365,height:1000});
 const report={passed:true,kind,sections:h2,answers_open:6,display_formulas:formulas,internal_links:links,screenshots};(page.__mmAudit.articles??=[]).push(report);return report;
}
