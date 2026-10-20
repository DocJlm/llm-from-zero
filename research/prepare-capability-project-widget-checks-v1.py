from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/playwright/capability1708-formal'
data=json.loads((ROOT/'docs/.vitepress/theme/data/capability-project-examples.json').read_bytes())
def save(name,s):
    with (OUT/name).open('x',encoding='utf-8') as f:f.write(s)
outcomes=[]
for model in data['model_order']:
    for split in ['validation','confirmation']:
        n=data['models'][model]['cpu-new-'+split];o=data['models'][model]['cpu-old-'+split]
        outcomes.append({'model':model,'split':split,'newNll':f"{n['teacher_forced']['content_mean_nll']:.6f}",
            'oldNll':f"{o['teacher_forced']['content_mean_nll']:.6f}",'counts':list(n['generation']['counts'].values())})
pairs=[]
for model in data['model_order'][1:]:
    for split in ['train','validation','confirmation']:
        for task in ['copy','lookup']:
            pair=data['pairs'][model]['cpu-old-'+split][task]
            pairs.append({'model':model,'split':split,'task':task,'summary':pair['summary'],'ids':pair['ids']})
base="""async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)}, checks=[],shots=[]
 const capture=async(w,name)=>{const path='output/playwright/capability1708-formal/'+name+'.png';await w.screenshot({path,animations:'disabled'});shots.push(path)}
 try{
"""
end=""" return {passed:page.capabilityQA.errors.length===0&&page.capabilityQA.failedRequests.length===0&&page.capabilityQA.badResponses.length===0,checks,shots,diagnostics:page.capabilityQA}
 }catch(error){return {passed:false,error:String(error),checks,shots,diagnostics:page.capabilityQA}}
}"""
save('outcomes.js',base+"""
 const w=page.locator('[data-capability-mode="outcomes"]')
 const states=STATES
 for(const state of states){
  await w.getByRole('combobox',{name:'模型条件',exact:true}).selectOption(state.model)
  await w.getByRole('combobox',{name:'材料角色',exact:true}).selectOption(state.split)
  const actual=await w.locator('.cap-values strong').allTextContents()
  assert(actual[0]===state.newNll&&actual[1]===state.oldNll,'content NLL '+state.model+state.split)
  const counts=(await w.locator('.cap-outcomes strong').allTextContents()).map(Number)
  assert(JSON.stringify(counts)===JSON.stringify(state.counts),'outcome counts')
  const record=JSON.parse(await w.locator('.cap-record pre').textContent()).record
  assert(record.model===state.model&&record.split===state.split&&record.newResult.generation.counts.correct===0,'current record')
  checks.push({model:state.model,split:state.split,nll:actual,counts})
  if(state.split==='validation'&&['base','full-17081','lora-17081'].includes(state.model))await capture(w,'outcomes-'+state.model)
 }
 await w.getByRole('button',{name:'复位本例',exact:true}).click()
 const model=w.getByRole('combobox',{name:'模型条件',exact:true});await model.focus();await model.press('End')
 assert(await model.inputValue()==='lora-17083','native keyboard select')
 await w.getByRole('button',{name:'复位本例',exact:true}).click()
 assert(await model.inputValue()==='full-17081','reset')
""".replace('STATES',json.dumps(outcomes,ensure_ascii=False))+end)
save('retention.js',base+"""
 const w=page.locator('[data-capability-mode="retention"]'),states=STATES
 for(const state of states){
  await w.getByRole('combobox',{name:'模型条件',exact:true}).selectOption(state.model)
  await w.getByRole('combobox',{name:'材料角色',exact:true}).selectOption(state.split)
  await w.getByRole('combobox',{name:'旧任务',exact:true}).selectOption(state.task)
  for(const cell of ['kept','lost','gained','neither']){
   await w.locator('button[data-cell="'+cell+'"]').click()
   let record=JSON.parse(await w.locator('.cap-record pre').textContent()).record
   assert(record.cell===cell&&record.model===state.model&&record.split===state.split&&record.task===state.task,'selection')
   assert(JSON.stringify(record.pair)===JSON.stringify(state.summary),'pair summary')
   assert(JSON.stringify(record.ids)===JSON.stringify(state.ids[cell]),'same IDs')
   const list=w.getByRole('combobox',{name:'选择本类题目',exact:true})
   if(!state.ids[cell].length){
    assert(await list.isDisabled(),'empty disabled')
    assert(await w.locator('.cap-originals').count()===0&&await w.locator('.cap-empty').count()===1,'empty cannot borrow row')
   }else{
    assert(record.selected===state.ids[cell][0],'first row after change')
    const id=state.ids[cell].at(-1);await list.selectOption(id)
    record=JSON.parse(await w.locator('.cap-record pre').textContent()).record
    assert(record.before.id===id&&record.after.id===id&&record.question.id===id,'same row pair')
    assert((await w.locator('.cap-question h4').innerText()).includes(id),'visible question ID')
    const texts=await w.locator('.cap-originals article > pre').allTextContents()
    for(const [i,answer] of [record.before,record.after].entries())if(answer.text!==null)assert(texts[i]===answer.text,'unrepaired original text')
   }
   const retention=await w.locator('.cap-retention').innerText()
   assert(state.summary.base_correct?retention===(100*state.summary.retained_among_base_correct).toFixed(1)+'%':retention.includes('不适用'),'retention denominator')
   checks.push({model:state.model,split:state.split,task:state.task,cell,count:state.ids[cell].length})
  }
 }
 await w.getByRole('button',{name:'复位本例',exact:true}).click()
 for(const cell of ['kept','lost','gained','neither']){
  await w.locator('button[data-cell="'+cell+'"]').click();await capture(w,'retention-'+cell)
 }
 await w.getByRole('combobox',{name:'材料角色',exact:true}).selectOption('confirmation')
 await w.locator('button[data-cell="kept"]').click();await capture(w,'retention-zero-base-empty')
 await w.locator('button[data-cell="neither"]').click();await capture(w,'retention-zero-base-original')
 await w.getByRole('button',{name:'复位本例',exact:true}).click()
""".replace('STATES',json.dumps(pairs,ensure_ascii=False))+end)
save('mobile.js',base+"""
 const outcome=page.locator('[data-capability-mode="outcomes"]'),retention=page.locator('[data-capability-mode="retention"]')
 for(const [width,scheme] of [[390,'light'],[320,'dark']]){
  await page.setViewportSize({width,height:844})
  if(await page.evaluate(()=>document.documentElement.classList.contains('dark'))!==(scheme==='dark'))
   await page.getByRole('switch',{name:scheme==='dark'?'切换为深色':'切换为浅色',exact:true}).click()
  await outcome.getByRole('combobox',{name:'模型条件',exact:true}).selectOption('lora-17083')
  await outcome.getByRole('combobox',{name:'材料角色',exact:true}).selectOption('confirmation')
  await capture(outcome,'mobile-'+width+'-'+scheme+'-outcomes')
  await retention.getByRole('button',{name:'复位本例',exact:true}).click()
  await retention.locator('button[data-cell="lost"]').click()
  await capture(retention,'mobile-'+width+'-'+scheme+'-lost')
  await retention.locator('.cap-originals summary').first().click()
  assert(await retention.locator('.cap-originals details[open]').count()===1,'raw IDs details')
  await capture(retention,'mobile-'+width+'-'+scheme+'-raw')
  await retention.locator('.cap-originals summary').first().click()
  await retention.getByRole('combobox',{name:'材料角色',exact:true}).selectOption('validation')
  await retention.locator('button[data-cell="kept"]').click()
  await capture(retention,'mobile-'+width+'-'+scheme+'-empty')
  const layout=await page.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth,widgets:[...document.querySelectorAll('.cap-lab')].map(e=>({client:e.clientWidth,scroll:e.scrollWidth}))}))
  assert(layout.scroll<=width&&layout.widgets.every(x=>x.scroll<=x.client),'no page or widget overflow')
  checks.push({width,scheme,layout})
 }
 await page.setViewportSize({width:1440,height:1000})
 if(await page.evaluate(()=>document.documentElement.classList.contains('dark')))await page.getByRole('switch',{name:'切换为浅色',exact:true}).click()
 await outcome.getByRole('button',{name:'复位本例',exact:true}).click()
 await retention.getByRole('button',{name:'复位本例',exact:true}).click()
"""+end)
print('outcome14, retention144 and mobile scripts prepared from observed UI')
