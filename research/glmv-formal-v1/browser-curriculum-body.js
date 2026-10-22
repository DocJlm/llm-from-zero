async page => {
 const states=__STATES__,root=page.locator('.glmv-lab[data-glmv-mode="curriculum"]'),shots=[]
 const n=v=>v===null?'无定义':String(Number(v.toFixed(6))),pct=v=>v===null?'无定义':`${Number((v*100).toFixed(4))}%`
 let checks=0
 for(const s of states){
  await root.getByLabel('同题回答数 K',{exact:true}).selectOption(String(s.k))
  await root.getByLabel('查看哪轮观测后的预算',{exact:true}).selectOption(String(s.step))
  for(let i=0;i<4;i++){const text=await root.locator(`[data-domain="${'ABCD'[i]}"] [data-value="share"]`).innerText();if(text!==pct(s.shares[i]))throw new Error('domain '+i);checks++}
  for(const key of ['ratio','inverse','attempts']){const text=await root.locator(`[data-value="${key}"]`).innerText();if(text!==n(s[key]))throw new Error('EMA '+key);checks++}
  const cap=await root.locator('[data-value="cap"]').innerText();if(s.capped?!cap.includes('无定义'):!cap.includes('没有触发'))throw new Error('cap text')
  const condition=await root.locator('[data-value="condition"]').innerText();if(s.defined?!condition.includes('领域A消失'):!condition.includes('无定义'))throw new Error('domain condition')
 }
 async function shot(name,target=root){await target.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'));const file='output/playwright/glmv-formal/'+name+'.png';await page.screenshot({path:file});shots.push(file);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow '+name)}
 await root.getByRole('button',{name:'复位本例',exact:true}).click();await shot('curriculum-domains')
 await root.getByLabel('查看哪轮观测后的预算',{exact:true}).selectOption('2');await shot('curriculum-ema-order',root.locator('h4'))
 await page.setViewportSize({width:390,height:844});await root.getByLabel('查看哪轮观测后的预算',{exact:true}).selectOption('5');await shot('curriculum-390-cap',root.locator('h4'))
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'))
 await root.getByLabel('同题回答数 K',{exact:true}).selectOption('1');await shot('curriculum-320-empty')
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});await root.getByRole('button',{name:'复位本例',exact:true}).click()
 return {passed:true,states:states.length,numeric_checks:checks,cap_conditions:states.length,domain_conditions:states.length,screenshots:shots}
}
