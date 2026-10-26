from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
report=json.loads((R/'labs/113-unified-multimodal/seed-vision-v1/reference-run/results.json').read_bytes())
def write(name,text):
    assert len(text)<30000,(name,len(text))
    with (D/name).open('x',encoding='utf-8',newline='\n') as f:f.write(text)
budgets=[]
for row in report['budgets']:
    p=row['params'];center=row['id'].endswith('/event_center');zero=row['id'].endswith('/zero')
    if ((p['seconds']==120 and p['eventStartMs']==280 and zero)
        or (p['frameTokens']==128 and p['overhead']==0 and p['seconds']==1 and center)
        or (p['frameTokens']==640 and p['overhead']==4 and p['seconds']==600 and p['eventStartMs']==280 and zero)):
        budgets.append(row)
assert len(budgets)==48
budget_template=r'''async page => {
 const cases=__CASES__,assert=(v,m)=>{if(!v)throw Error(m)},rows=[];
 await page.goto('http://127.0.0.1:4225/llm-from-zero/zh-cn/papers/seed-vl');await page.locator('[data-vision-budget]').waitFor();
 const setRange=async(selector,value)=>{const e=page.locator(selector);if(Number(await e.inputValue())===value)return;await e.focus();await e.press('Home');for(let i=0;i<value/10;i++)await e.press('ArrowRight')};
 for(const row of cases){const p=row.params,e=row.result;
  for(const [selector,value] of [['fps',p.fps],['tokens',p.frameTokens],['seconds',p.seconds],['overhead',p.overhead]])await page.locator('[data-vision-'+selector+']').selectOption(String(value));
  await setRange('[data-vision-event]',p.eventStartMs);await page.locator('[data-vision-phase]').focus();await page.locator('[data-vision-phase]').press('Home');
  if(row.id.endsWith('/event_center'))await page.locator('[data-vision-align]').click();
  const actual=await page.locator('[data-vision-budget]').evaluate(root=>({requested:Number(root.querySelector('[data-vision-requested]').textContent),maximum:Number(root.querySelector('[data-vision-maximum]').textContent),kept:Number(root.querySelector('[data-vision-kept]').textContent),phase:Number(root.querySelector('[data-vision-phase]').value),hit:root.querySelector('[data-vision-hit]').textContent,cost:root.querySelector('[data-vision-cost]').textContent,samples:[...root.querySelectorAll('[data-sample-ms]')].map(x=>({timeMs:Number(x.dataset.sampleMs),hit:x.dataset.hit==='true'}))}));
  assert(actual.requested===e.requestedFrames&&actual.maximum===e.maximumFrames&&actual.kept===e.keptFrames,row.id+' counters');assert(actual.phase===p.phaseMs,row.id+' phase');
  assert(JSON.stringify(actual.samples)===JSON.stringify(e.firstSecond),row.id+' sample timeline');assert(actual.cost.includes(String(e.tokensNeeded))&&actual.cost.includes(String(e.tokensUsed)),row.id+' cost');
  assert(actual.hit===(e.hitTimesMs.length?'采样命中事件':'采样没有命中事件'),row.id+' hit');rows.push({id:row.id,actual});
 }
 await page.locator('[data-vision-reset]').click();assert(await page.locator('[data-vision-fps]').inputValue()==='2','reset fps');assert(await page.locator('[data-vision-phase]').inputValue()==='0','reset phase');
 return {passed:true,cases:cases.length,range_keyboard_and_align_button:true,reset:true,rows};
}'''
for i in range(2):write(f'browser-budget-{i}.js',budget_template.replace('__CASES__',json.dumps(budgets[i*24:(i+1)*24],ensure_ascii=False,separators=(',',':'))))
flow_cases=[]
for row in report['schedules']:
    r=row['result'];flow_cases.append({'id':row['id'],'params':row['params'],'updates':r['updates'],'guided':r['guidedUpdates'],
      'forwards':r['twoConditionForwards'],'rows':[[p['numerator'],p['denominator'],p['guided']] for p in r['rows']]})
flow_template=r'''async page => {
 const cases=__CASES__,assert=(v,m)=>{if(!v)throw Error(m)},rows=[];
 await page.goto('http://127.0.0.1:4225/llm-from-zero/zh-cn/papers/bagel');await page.locator('[data-bagel-mechanism]').waitFor();
 for(const row of cases){for(const [s,v] of [['points',row.params.points],['shift',row.params.shift],['lower',row.params.lowerPercent]])await page.locator('[data-bagel-'+s+']').selectOption(String(v));
  const actual=await page.locator('[data-bagel-mechanism]').evaluate(root=>({updates:Number(root.querySelector('[data-bagel-updates]').textContent),guided:Number(root.querySelector('[data-bagel-guided]').textContent),forwards:Number(root.querySelector('[data-bagel-forwards]').textContent),dots:[...root.querySelectorAll('[data-time-index]')].map(x=>({index:Number(x.dataset.timeIndex),guided:x.dataset.timeGuided==='true',cy:Number(x.getAttribute('cy'))}))}));
  assert(actual.updates===row.updates&&actual.guided===row.guided&&actual.forwards===row.forwards,row.id+' totals');assert(actual.dots.length===row.rows.length,row.id+' point count');
  for(let i=0;i<row.rows.length;i++){const [n,d,g]=row.rows[i];assert(actual.dots[i].index===i&&actual.dots[i].guided===g,row.id+' flags');assert(Math.abs(actual.dots[i].cy-(30+(1-n/d)*130))<1e-7,row.id+' plotted time')}
  rows.push({id:row.id,updates:actual.updates,guided:actual.guided,forwards:actual.forwards,points:actual.dots.length});
 }
 await page.locator('[data-bagel-reset]').click();assert(await page.locator('[data-bagel-points]').inputValue()==='50','reset');
 return {passed:true,cases:cases.length,rows,reset:true};
}'''
for i in range(2):write(f'browser-flow-{i}.js',flow_template.replace('__CASES__',json.dumps(flow_cases[i*24:(i+1)*24],separators=(',',':'))))
mask_template=r'''async page => {
 const cases=__CASES__,assert=(v,m)=>{if(!v)throw Error(m)},rows=[];
 await page.goto('http://127.0.0.1:4225/llm-from-zero/zh-cn/papers/bagel');await page.locator('[data-bagel-mechanism]').waitFor();
 for(const row of cases){await page.locator('[data-bagel-mode]').selectOption(row.mode);await page.locator('[data-bagel-document]').setChecked(row.same_document);
  const cells=await page.locator('[data-mask-q]').evaluateAll(xs=>xs.map(x=>({q:Number(x.dataset.maskQ),k:Number(x.dataset.maskK),allowed:Number(x.dataset.maskAllowed)})));assert(cells.length===196,'cell count');
  for(const c of cells)assert(c.allowed===row.result[c.q][c.k],row.id+' matrix');
  for(const [q,k] of [[12,4],[3,5],[3,4],[9,3],[5,6],[0,13]]){await page.locator('[data-bagel-query]').selectOption(String(q));await page.locator('[data-bagel-key]').selectOption(String(k));
   const text=await page.locator('[data-bagel-edge]').innerText();assert(text===`${q} → ${k}：${row.result[q][k]?'允许':'禁止'}`,row.id+' selected edge');assert((await page.locator('[data-bagel-reason]').innerText()).length>12,'reason');
   const selected=page.locator(`rect.selected[data-mask-q="${q}"][data-mask-k="${k}"]`);assert(await selected.count()===1,'selected highlight')}
  rows.push({id:row.id,cells:cells.length,selected_edges:6});
 }
 await page.locator('[data-bagel-reset]').click();assert(await page.locator('[data-bagel-document]').isChecked(),'reset sample');assert(await page.locator('[data-bagel-mode]').inputValue()==='image','reset mode');
 return {passed:true,matrices:4,cells:784,selected_edges:24,rows,reset:true};
}'''
write('browser-mask.js',mask_template.replace('__CASES__',json.dumps(report['masks'],separators=(',',':'))))
with (D/'browser-case-plan.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump({'budget_browser_cases':48,'budget_all_oracle_cases':648,'flow_browser_cases':48,'mask_cells':784,'selected_edges':24,
               'scripts':[{'path':p.name,'characters':len(p.read_text('utf-8'))} for p in sorted(D.glob('browser-*.js'))]},f,indent=2);f.write('\n')
print('Prepared bounded browser scripts from saved Python reference; no browser run credit yet.')
