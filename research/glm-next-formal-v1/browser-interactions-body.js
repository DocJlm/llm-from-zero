async page => {
 const reference=__REFERENCE__,screenshots=[],states=[];let numbers=0,conditions=0
 const base='http://127.0.0.1:4198/llm-from-zero'
 async function num(locator,want){const value=Number(await locator.innerText());if(!Number.isFinite(value)||Math.abs(value-want)>0.00000051)throw new Error('numeric '+value+' != '+want);numbers++}
 async function text(locator,want){if((await locator.innerText())!==want)throw new Error('text mismatch '+want);conditions++}
 async function layout(width,height,dark=false){await page.setViewportSize({width,height});await page.emulateMedia({colorScheme:dark?'dark':'light'});await page.waitForFunction(d=>document.documentElement.classList.contains('dark')===d,dark)}
 async function shot(name,target){await page.mouse.move(1,1);await target.evaluate(el=>scrollTo({top:el.getBoundingClientRect().top+scrollY-100,behavior:'instant'}));await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));const path='output/playwright/glm-next-formal/final/'+name+'.png';await page.screenshot({path});screenshots.push(path);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('document overflow '+name)}
 await page.goto(base+'/zh-cn/models/glm51-glm52');await layout(1365,1000)
 const index=page.locator('[data-index-reuse]')
 for(const s of reference.index){
  await index.locator('[data-pattern="full"]').click()
  for(let i=1;i<8;i++)if(s.pattern[i]==='S')await index.getByRole('button',{name:'第'+(i+1)+'层：计算索引',exact:true}).click()
  await num(index.locator('[data-value="full"]'),[...s.pattern].filter(x=>x==='F').length)
  await num(index.locator('[data-value="changed"]'),s.rows.filter(r=>Math.abs(r.actual-r.baseline)>1e-12).length)
  await num(index.locator('[data-value="max-error"]'),Math.max(...s.rows.map(r=>Math.abs(r.actual-r.baseline))))
  for(const r of s.rows){const row=index.locator('[data-layer="'+r.layer+'"]');await text(row.locator('[data-col="anchor"]'),'第'+(r.anchor+1)+'层');await text(row.locator('[data-col="indices"]'),'['+r.indices.join(', ')+']');await num(row.locator('[data-col="baseline"]'),r.baseline);await num(row.locator('[data-col="actual"]'),r.actual)}
  states.push({mode:'index',pattern:s.pattern})
 }
 if(!await index.getByRole('button',{name:'第1层：计算索引',exact:true}).isDisabled())throw new Error('first layer editable')
 await index.locator('[data-pattern="half"]').click();await shot('index-desktop-paired',index)
 await index.locator('[data-pattern="quarter"]').click();await layout(390,844);await shot('index-390-quarter',index)
 const region=index.getByRole('region');await region.evaluate(el=>el.scrollLeft=0);await region.focus();await region.press('ArrowRight');await page.waitForFunction(()=>document.querySelector('.index-scroll').scrollLeft>0);conditions++
 await region.evaluate(el=>el.scrollLeft=el.scrollWidth);await shot('index-390-table-right',region)
 await layout(320,780,true);await shot('index-320-dark',index.locator('.index-condition'));await layout(1365,1000)
 for(const [kind,path] of [['paper','/zh-cn/papers/bebop'],['lab','/zh-cn/labs/bebop-rejection']]){
  await page.goto(base+path);await layout(1365,1000)
  const root=page.locator('[data-rs-mode="distribution"]')
  for(const s of reference.distributions){
   if(s.id!=='tiny')await root.locator('[data-preset="'+s.id+'"]').click()
   else{await root.getByLabel('目标分布 p',{exact:true}).fill(s.pText);await root.getByLabel('草稿分布 q',{exact:true}).fill(s.qText)}
   if(await root.getByRole('alert').count())throw new Error('valid rejected '+s.id)
   for(const k of ['rs','to','tv','entropy'])await num(root.locator('[data-value="'+k+'"]'),s[k])
   for(let i=0;i<3;i++){const row=root.locator('[data-symbol="'+['A','B','C'][i]+'"]');for(const k of ['p','q','joint','residualMass','output'])await num(row.locator('[data-col="'+k+'"]'),s[k][i])}
   const message=await root.locator('[data-value="residual"]').innerText()
   if(s.residual? !message.includes('条件分布'):!message.includes('没有拒绝分支'))throw new Error('residual branch '+s.id)
   conditions++;states.push({page:kind,mode:'distribution',preset:s.id})
  }
  for(const bad of ['0.2,0.2,0.2','NaN,0,1','0.5,,0.5']){
   await root.getByLabel('目标分布 p',{exact:true}).fill(bad);await root.getByRole('alert').waitFor()
   if(await root.locator('[data-value="rs"]').count())throw new Error('stale result visible')
   conditions++;states.push({page:kind,mode:'invalid',input:bad})
  }
  await shot(kind+'-distribution-invalid',root)
  await root.getByRole('button',{name:'恢复初始例子',exact:true}).click();await shot(kind+'-distribution-desktop',root)
  await layout(390,844);await shot(kind+'-distribution-390',root)
  const region=root.getByRole('region');await region.evaluate(el=>el.scrollLeft=el.scrollWidth);await shot(kind+'-distribution-390-right',region)
  await layout(320,780,true);await shot(kind+'-distribution-320-dark',root.locator('[data-value="residual"]'))
  await layout(1365,1000)
  const chain=page.locator('[data-rs-mode="chain"]')
  for(const s of reference.chains)for(const wrongAverage of [false,true]){
   await chain.getByLabel('故意使用未筛选前缀的平均接受率',{exact:true}).setChecked(wrongAverage)
   await chain.getByLabel('故意把额外token移回前一位置',{exact:true}).setChecked(s.oldBonus)
   await num(chain.locator('[data-value="second"]'),wrongAverage?.6:13/15);await num(chain.locator('[data-value="mean"]'),wrongAverage?.96:1.12);await num(chain.locator('[data-value="block"]'),2.12)
   for(let i=0;i<8;i++){const row=chain.locator('[data-sequence="'+i.toString(2).padStart(3,'0')+'"]');await num(row.locator('[data-col="expected"]'),s.expected[i]);await num(row.locator('[data-col="actual"]'),s.actual[i]);await num(row.locator('[data-col="error"]'),Math.abs(s.actual[i]-s.expected[i]))}
   await num(chain.locator('[data-value="max-error"]'),s.maxError)
   if(!(await chain.locator('[data-value="average-condition"]').innerText()).includes(wrongAverage?'忽略了前缀':'两步一起通过'))throw new Error('average message')
   if(!(await chain.locator('[data-value="bonus-condition"]').innerText()).includes(s.oldBonus?'不再是目标分布':'恢复目标概率'))throw new Error('bonus message')
   conditions+=2;states.push({page:kind,mode:'chain',oldBonus:s.oldBonus,wrongAverage})
  }
  await shot(kind+'-chain-wrong-desktop',chain)
  await layout(390,844);await shot(kind+'-chain-390',chain)
  await layout(320,780,true);await shot(kind+'-chain-320-dark',chain.locator('[data-value="bonus-condition"]'))
  await layout(1365,1000);await chain.getByRole('button',{name:'恢复初始例子',exact:true}).click()
  await num(chain.locator('[data-value="mean"]'),1.12);await num(chain.locator('[data-value="max-error"]'),0)
 }
 return {passed:true,states,numeric_checks:numbers,condition_checks:conditions,screenshots,scope:'three components across model/paper/lab; invalid inputs, reset and mobile table keyboard scroll'}
}
