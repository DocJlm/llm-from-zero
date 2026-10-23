async page => {
 const kind=page.url().includes('/models/')?'model':'lab',doc=page.locator('.vp-doc'),screenshots=[];
 await page.emulateMedia({reducedMotion:'reduce'});await doc.locator('h1').waitFor();await page.waitForLoadState('networkidle');
 if(await doc.locator('h2').count()!==8||await doc.locator('details').count()!==6)throw new Error('structure');
 for(const answer of await doc.locator('details').all()){if(await answer.getAttribute('open')===null)await answer.locator('summary').click();if((await answer.innerText()).length<25)throw new Error('answer');}
 const formulas=await doc.locator('.katex-display').count();if(formulas!==(kind==='model'?2:1)||await doc.locator('.katex-error').count())throw new Error('formula');
 if(kind==='lab'&&await doc.locator('h3').filter({hasText:/^[1-8]\. /}).count()!==8)throw new Error('full design');
 if(await doc.locator('[data-music-hierarchy]').count()!==1||await doc.locator('[data-music-window]').count()!==1)throw new Error('widgets');
 async function shot(name,loc){await loc.evaluate(el=>scrollTo({top:el.getBoundingClientRect().top+scrollY-100,behavior:'instant'}));await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw new Error('overflow');const path=`output/playwright/minimax-music3-formal/${name}.png`;await page.screenshot({path});screenshots.push(path)}
 await page.setViewportSize({width:1365,height:1000});await shot(kind+'-top',doc.locator('h1'));
 await page.setViewportSize({width:390,height:844});await shot(kind+'-formula-390',doc.locator('.katex-display').first());await shot(kind+'-answers-390',doc.locator('details').nth(4));
 await page.setViewportSize({width:1365,height:1000});
 const report={passed:true,kind,sections:8,answers_open:6,formulas,full_design_sections:kind==='lab'?8:0,screenshots};(page.__musicAudit.articles??=[]).push(report);return report;
}
