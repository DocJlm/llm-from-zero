async page => {
 const base='http://127.0.0.1:4199/llm-from-zero/zh-cn/',shots=[],widgets=[];
 async function shot(name,target){await target.evaluate(el=>scrollTo(0,scrollY+el.getBoundingClientRect().top-100));await page.mouse.move(1,1);await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));const path='output/playwright/minimax01-formal/v2/'+name+'.png';await page.screenshot({path});shots.push(path);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow')}
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});await page.goto(base+'models/minimax01');await page.waitForLoadState('networkidle');
 const doc=page.locator('.vp-doc');if((await doc.innerText()).includes('带读候选'))throw new Error('candidate residue');
 await shot('model-link',doc.getByRole('link',{name:'原报告带读',exact:true}).first());
 const image=page.locator('[data-minimax-image]');if((await image.locator('[data-value=tokens]').innerText()).replace(/,/g,'').trim()!=='1752')throw new Error('image default');
 await doc.getByRole('link',{name:'原报告带读',exact:true}).first().click();await page.waitForURL('**/papers/minimax01');
 for(const kind of ['paper','lab']){
  if(kind==='lab'){await page.locator('.vp-doc').getByRole('link',{name:'Lab136',exact:true}).first().click();await page.waitForURL('**/labs/lightning-state')}
  await page.waitForLoadState('networkidle');await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});
  const lab=page.locator('[data-lightning-state]');if(await lab.locator('h3').innerText()!=='这一词的输出，来自哪两部分？')throw new Error('title');
  const labelled=await lab.evaluate(el=>!!document.getElementById(el.getAttribute('aria-labelledby')));if(!labelled)throw new Error('label');
  await lab.getByRole('button',{name:'恢复三步手算',exact:true}).click();if(await lab.locator('[data-value=output]').innerText()!=='9')throw new Error('default');
  const heights=await lab.locator('.state-sum>div').evaluateAll(es=>es.map(e=>e.getBoundingClientRect().height));if(Math.max(...heights)-Math.min(...heights)>1)throw new Error('card heights');
  await shot(kind+'-title-320',lab);await shot(kind+'-cards-320',lab.locator('.state-sum'));
  widgets.push({kind,title:await lab.locator('h3').innerText(),aria_label_resolves:labelled,default_output:9,card_heights:heights,width:320});
 }
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});
 const report={passed:true,model_candidate_label_removed:true,image_default_tokens:1752,actual_crosslinks:['model -> paper','paper -> lab'],widgets,screenshots:shots};page.__mmAudit.v2=report;return report;
}
