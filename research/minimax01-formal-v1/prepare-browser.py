from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
refs=json.loads((R/'tests/fixtures/minimax01-ui.json').read_bytes())
chosen=[]
for name,r,b,step in [('hand',.5,2,3),('hand',.5,3,3),('hand',0,1,3),('hand',.75,4,2),('signs',1,2,2),('signs',.25,3,3),('longer',.5,4,6),('longer',1,3,5)]:
 row=next(x for x in refs['scalar'] if x['preset']==name and x['decay']==r and x['block']==b);chosen.append(dict(preset=name,decay=r,block=b,step=step,expected=row['rows'][step-1]))
scalar='''async page => {
 const refs=REFS,root=page.locator('[data-lightning-state]'),shots=[],states=[];let values=0
 await root.waitFor({state:'visible'});await page.waitForLoadState('networkidle')
 async function number(key,n){const value=Number(await root.locator('[data-value="'+key+'"]').innerText());if(!Number.isFinite(value)||Math.abs(value-n)>5.1e-7)throw new Error(key+':'+value+' != '+n);values++}
 async function shot(name,target=root){await target.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-90));await page.mouse.move(1,1);await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));const path='output/playwright/minimax01-formal/v1/'+name+'.png';await page.screenshot({path});shots.push(path);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow '+name)}
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 for(let i=0;i<refs.length;i++){
  const r=refs[i];await root.getByRole('button',{name:{hand:'三步手算',signs:'相反的写入',longer:'六步与尾块'}[r.preset],exact:true}).click()
  await root.locator('[data-control="decay"]').selectOption(String(r.decay));await root.locator('[data-control="block"]').selectOption(String(r.block));await root.locator('[data-control="step"]').selectOption(String(r.step));await root.getByRole('checkbox').check()
  for(const key of ['carry','previous','within','output','state'])await number(key,r.expected[key]);await number('wrong',r.expected.premature)
  states.push(r);if(i===0||i===7)await shot('scalar-desktop-'+i)
 }
 await page.setViewportSize({width:390,height:844});await shot('scalar-390-top');await shot('scalar-390-sum',root.locator('.state-sum'))
 const region=root.locator('.branch-scroll');await region.focus();await region.press('ArrowRight');await region.press('ArrowRight');await region.press('ArrowRight');await page.waitForFunction(()=>document.querySelector('[data-lightning-state] .branch-scroll').scrollLeft>0)
 const scroll=await region.evaluate(el=>({left:el.scrollLeft,width:el.scrollWidth,client:el.clientWidth}));await region.evaluate(el=>{el.scrollLeft=el.scrollWidth});await shot('scalar-390-table-right',region)
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'));await shot('scalar-320-dark',root.locator('.state-sum'))
 const reset=root.getByRole('button',{name:'恢复三步手算',exact:true});await reset.focus();await reset.press('Enter');const focus=await reset.evaluate(el=>getComputedStyle(el).outlineWidth);if(parseFloat(focus)<2)throw new Error('focus invisible')
 for(const [key,n] of Object.entries({carry:3,previous:3,within:6,output:9,state:4.5}))await number(key,n)
 if(await root.locator('[data-value="wrong"]').count())throw new Error('wrong example did not reset');await shot('scalar-320-reset',reset)
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 const report={passed:true,states,numeric_values:values,keyboard_table_scroll:scroll,keyboard_reset:true,focus,screenshots:shots};page.__mmAudit.scalar=report;return report
}
'''.replace('REFS',json.dumps(chosen,ensure_ascii=False))
(D/'browser-scalar.js').write_text(scalar,encoding='utf8')
images=[next(x for x in refs['images'] if x['width']==w and x['height']==h) for w,h in [(336,336),(672,336),(336,672),(1000,673),(2016,1008),(1008,2016),(335,336)]]
image='''async page => {
 const refs=REFS,root=page.locator('[data-minimax-image]'),states=[],shots=[];let values=0
 await root.waitFor({state:'visible'});await page.waitForLoadState('networkidle')
 async function number(key,n){const value=Number(await root.locator('[data-value="'+key+'"]').innerText());if(value!==n)throw new Error(key+':'+value+' != '+n);values++}
 async function check(r){for(const key of ['tiles','thumbnail','local','newlines','tokens'])await number(key,r[key]);if(await root.locator('[data-value="grid"]').innerText()!==r.gridWidth+'×'+r.gridHeight)throw new Error('grid');if(await root.locator('[data-value="shape"]').innerText()!==r.keptRows+'×'+r.keptCols)throw new Error('shape');values+=2}
 async function shot(name,target=root){await target.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-90));await page.mouse.move(1,1);await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));const path='output/playwright/minimax01-formal/v1/'+name+'.png';await page.screenshot({path});shots.push(path);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow '+name)}
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 for(let i=0;i<6;i++){const r=refs[i];await root.locator('[data-control="width"]').fill(String(r.width));await root.locator('[data-control="height"]').fill(String(r.height));await check(r);states.push(r);if([1,3,5].includes(i))await shot('image-desktop-'+i)}
 await root.getByRole('button',{name:'交换宽高',exact:true}).click();await check(refs[4]);states.push({case:'swap',reference:refs[4]})
 for(const value of ['', '13','4097']){await root.locator('[data-control="width"]').fill(value);await root.getByRole('alert').waitFor({state:'visible'});if(await root.locator('[data-value="tokens"]').count())throw new Error('invalid input still computes');states.push({invalid_width:value})}
 await shot('image-invalid-input')
 await root.getByRole('button',{name:'336×336',exact:true}).click();const field=root.locator('[data-control="width"]');await field.focus();await field.press('ArrowDown');await check(refs[6]);states.push({case:'keyboard-arrow',reference:refs[6]});const focus=await field.evaluate(el=>getComputedStyle(el).outlineWidth);if(parseFloat(focus)<2)throw new Error('focus invisible')
 await page.setViewportSize({width:390,height:844});await shot('image-390-top');await shot('image-390-results',root.locator('.branch-metrics'))
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'));await shot('image-320-dark',root.locator('.grid-figure'))
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 const report={passed:true,states,numeric_values:values,keyboard_adjustment:true,focus,screenshots:shots};page.__mmAudit.image=report;return report
}
'''.replace('REFS',json.dumps(images,ensure_ascii=False))
(D/'browser-image.js').write_text(image,encoding='utf8')
(R/'output/playwright/minimax01-formal/v1').mkdir(parents=True,exist_ok=True)
print('browser scripts:8scalar states plus reset,8valid image states and3invalid states')
