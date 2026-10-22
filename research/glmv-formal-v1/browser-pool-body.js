async page => {
 const states=__STATES__,root=page.locator('.glmv-lab[data-glmv-mode="pool"]'),shots=[]
 const fmt=v=>v===null?'无定义':String(Number(v.toFixed(6))),pct=v=>`${Number((v*100).toFixed(4))}%`
 async function check(name,value){const text=(await root.locator(`[data-value="${name}"]`).innerText()).trim();if(text!==value)throw new Error(name+': '+text+' != '+value)}
 let numbers=0
 for(const s of states){
  await root.getByLabel('单份获奖概率 p',{exact:true}).selectOption(String(s.p))
  await root.getByLabel('同题回答数 K',{exact:true}).selectOption(String(s.k))
  await root.getByLabel('尝试多少组 M',{exact:true}).fill(String(s.m))
  await check('q',pct(s.q));await check('expected',fmt(s.expected));await check('probability',pct(s.probability))
  await check('expectation-budget',s.expectationBudget===null?'任何有限预算都不够':s.expectationBudget+'组')
  await check('min95',s.min95===null?'128组内无法达到':s.min95+'组')
  await check('answers',fmt(s.answersPerRetained)+(s.answersPerRetained===null?'':'份'));numbers+=6
  if(await root.locator('.gv-bin').count()!==s.k+1)throw new Error('histogram bins')
  const condition=await root.locator('[data-value="condition"]').innerText()
  if(s.q===0?!condition.includes('没有可保留组'):!condition.includes('不是必然成功'))throw new Error('condition')
 }
 async function shot(name){await root.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'));const file='output/playwright/glmv-formal/'+name+'.png';await page.screenshot({path:file});shots.push(file);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow '+name)}
 await root.getByRole('button',{name:'复位本例',exact:true}).click();await shot('pool-default')
 await root.getByRole('button',{name:'尝试11组',exact:true}).click();await check('probability','96.1031%')
 await root.getByLabel('尝试多少组 M',{exact:true}).fill('0');if(!(await root.getByRole('alert').innerText()).includes('1至128'))throw new Error('invalid budget not rejected');await shot('pool-invalid')
 await root.getByRole('button',{name:'复位本例',exact:true}).click()
 await page.setViewportSize({width:390,height:844});await root.getByLabel('同题回答数 K',{exact:true}).selectOption('8');await shot('pool-390-k8')
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'));await shot('pool-320-dark')
 await root.getByLabel('单份获奖概率 p',{exact:true}).selectOption('0');await shot('pool-zero-320')
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});await root.getByRole('button',{name:'复位本例',exact:true}).click()
 return {passed:true,states:states.length,numeric_checks:numbers,conditions:states.length,invalid_budget_rejected:true,budget_preset_11:true,screenshots:shots}
}
