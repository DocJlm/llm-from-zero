async page => {
 const kind="mixing",refs=[{"p": 0.5, "depth": 1, "input": [1, -1], "output": [0.0, 0.0], "mean": 0.0, "energy": 0.0, "mode": "ideal", "inputKey": "difference"}, {"p": 0.75, "depth": 4, "input": [10, 0], "output": [5.3125, 4.6875], "mean": 5.0, "energy": 50.1953125, "mode": "ideal", "inputKey": "offset"}, {"p": 0.0, "depth": 1, "input": [1, -1], "output": [-1.0, 1.0], "mean": 0.0, "energy": 2.0, "mode": "ideal", "inputKey": "difference"}, {"steps": 1, "order": "column-row", "epsilon": 0.0, "matrix": [[0.3333333337913675, 0.6666666662086325], [0.9999999958776928, 4.12230721938699e-09]], "rowError": 0.0, "columnError": 0.3333333296690604, "norm": 1.0855388437131837, "mode": "finite"}, {"steps": 20, "order": "column-row", "epsilon": 0.0, "matrix": [[0.02439027004389315, 0.9756097299561068], [0.9999999175539525, 8.244604752539766e-08]], "rowError": 0.0, "columnError": 0.024390187597845614, "norm": 1.0051266244171133, "mode": "finite"}, {"steps": 100, "order": "column-row", "epsilon": 0.0, "matrix": [[0.00497526042031859, 0.9950247395796814], [0.9999995877807738, 4.122192262750692e-07]], "rowError": 0.0, "columnError": 0.004974848201092286, "norm": 1.0010333054238496, "mode": "finite"}, {"steps": 20, "order": "row-column", "epsilon": 0.0, "matrix": [[0.02439027004389315, 0.9999999175539525], [0.9756097299561068, 8.244604752539766e-08]], "rowError": 0.024390187597845614, "columnError": 0.0, "norm": 1.0051266244171133, "mode": "finite"}, {"steps": 20, "order": "row-column", "epsilon": 1e-06, "matrix": [[0.024402977843857778, 0.9999589151055205], [0.9755960465209874, 4.005928152170373e-05]], "rowError": 0.024363894197490854, "columnError": 1.0256129577834727e-06, "norm": 1.005108106714535, "mode": "finite"}, {"k": 10, "jacobian": [[3.0, -2.0], [-2.0, 3.0]], "norm": 5.0, "mode": "dynamic"}, {"k": 20, "jacobian": [[5.5, -4.5], [-4.5, 5.5]], "norm": 10.0, "mode": "dynamic"}, {"k": 0, "jacobian": [[0.5, 0.5], [0.5, 0.5]], "norm": 1.0, "mode": "dynamic"}],boundary={"true_terminal": [-0.128, -0.4], "time_truncation_with_bootstrap": [0.2608, 0.14]},shots=[],states=[]
 const root=page.locator(kind==='index'?'[data-index-pool]':kind==='credit'?'[data-action-credit]':'[data-mhc-mixing]')
 await root.waitFor({state:'visible'})
 let values=0
 async function number(key,expected){const actual=Number(await root.locator('[data-value="'+key+'"]').innerText());if(!Number.isFinite(actual)||Math.abs(actual-expected)>5.1e-7)throw new Error(kind+' '+key+': '+actual+' vs '+expected);values++}
 async function array(key,expected){const actual=JSON.parse(await root.locator('[data-value="'+key+'"]').innerText());if(JSON.stringify(actual)!==JSON.stringify(expected))throw new Error(key+' array mismatch');values+=actual.length}
 async function range(label,n,step){const el=root.getByLabel(label);await el.focus();await el.press('Home');for(let i=0;i<Math.round(n/step);i++)await el.press('ArrowRight')}
 async function shot(name,target=root){await page.mouse.move(1,1);await target.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-90));await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));const path='output/playwright/glm53-formal/final-v2/'+name+'.png';await page.screenshot({path});shots.push(path);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('horizontal page overflow '+name)}
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 for(let i=0;i<refs.length;i++){
  const r=refs[i]
  if(kind==='index'){
   const x=r.input;await range(/^已读有效位置/,x.visible-1,1)
   await root.getByLabel('查询方向').selectOption(String(x.query));await root.getByLabel('卡片权重').selectOption(String(x.weighted));await root.getByLabel('左侧padding').selectOption(String(x.leftPad))
   await number('visible',x.visible);await number('count',r.selected.length);await number('recall',r.recall);await number('mass',r.mass)
   await array('selected',r.selected);await array('tail',r.tail)
   for(const pool of r.visible_pools)await number('score-'+pool.id,pool.score)
  }else if(kind==='credit'){
   const x=r.input;await range(/^折扣 γ/,x.gamma,.1);await range(/^递推系数 λ/,x.lambda,.1)
   await root.getByLabel('插入观察节点数').selectOption(String(x.observations));await root.getByLabel('观察节点的示意V值').selectOption(String(x.observationValue));await root.getByLabel('末动作奖励').selectOption(String(x.reward))
   await root.getByRole('checkbox').setChecked(x.bootstrap!==0)
   await number('correct-first',r.correct[0]);await number('wrong-first',r.wrong[0]);await number('second',r.correct[1]);await number('correct-delta',r.correctDelta);await number('wrong-delta',r.wrongDelta);await number('error',r.error);await number('correct-discount',r.discount);await number('wrong-discount',r.wrongDiscount)
  }else{
   await root.locator('[data-mode="'+r.mode+'"]').click()
   if(r.mode==='ideal'){await range(/^保留本路的权重p/,r.p,.05);await root.getByLabel('连续混合次数').selectOption(String(r.depth));await root.getByLabel('输入两路').selectOption(r.inputKey)}
   else if(r.mode==='finite'){await root.getByLabel('归一化轮数').selectOption(String(r.steps));await root.getByLabel(/^顺序/).selectOption(r.order);await root.getByRole('checkbox').setChecked(r.epsilon!==0);await root.getByLabel('输入两路').selectOption('difference')}
   else await range(/^权重变化斜率k/,r.k,2)
   if(r.mode==='ideal'){await number('mean-out',r.mean);await number('energy-out',r.energy);await number('norm',1)}
   else if(r.mode==='finite'){for(let a=0;a<2;a++)for(let b=0;b<2;b++)await number('matrix-'+a+'-'+b,r.matrix[a][b]);await number('row-error',r.rowError);await number('column-error',r.columnError);await number('norm',r.norm)}
   else {await number('norm',1);await number('jacobian-norm',r.norm)}
   if(r.mode==='ideal'){const out=JSON.parse(await root.locator('[data-value="output"]').innerText());out.forEach((x,j)=>{if(Math.abs(x-r.output[j])>5.1e-7)throw new Error('mixing output')});values+=2}
  }
  const condition=await root.locator('[data-value="condition"]').innerText()
  const required=kind==='index'?(r.input.visible<4?'只保留尾部':r.input.visible<8?'不能利用':r.input.weighted?'改变卡片排序':'掩盖'):
   kind==='credit'?(Math.abs(r.error)<1e-10?'恰好相等':'不会被擦掉'):
   r.mode==='ideal'?'均值':r.mode==='finite'?'有限轮':'A(x)x'
  if(!condition.includes(required))throw new Error('wrong explanation for current state: '+condition)
  states.push({reference:r,condition})
  if(i===0||i===refs.length-1||(kind==='mixing'&&r.mode==='finite'&&r.steps===20&&r.order==='column-row'&&r.epsilon===0))await shot(kind+'-desktop-'+i)
 }

 if(kind==='credit'){
  await root.getByRole('button',{name:'查看时限截断例',exact:true}).click()
  await number('correct-first',boundary.time_truncation_with_bootstrap[0]);await number('second',boundary.time_truncation_with_bootstrap[1])
  states.push({reference:{case:'time-truncation-preset',gamma:.9,lambda:.8,bootstrap:.6},condition:await root.locator('[data-value="condition"]').innerText()})
  await shot('credit-truncation-preset')
  await root.getByRole('checkbox').uncheck()
  await number('correct-first',boundary.true_terminal[0]);await number('second',boundary.true_terminal[1])
  states.push({reference:{case:'true-terminal-preset',gamma:.9,lambda:.8,bootstrap:0},condition:await root.locator('[data-value="condition"]').innerText()})
  await root.getByRole('checkbox').check()
 }

 await page.setViewportSize({width:390,height:844});await shot(kind+'-390-top');await shot(kind+'-390-results',root.locator('.branch-metrics'))
 const region=root.locator('.branch-scroll');await region.focus();await region.press('ArrowRight');await region.press('ArrowRight');await region.press('ArrowRight')
 const scrolled=await region.evaluate(el=>({left:el.scrollLeft,width:el.scrollWidth,client:el.clientWidth}));if(scrolled.width>scrolled.client&&scrolled.left<=0)throw new Error('keyboard table scroll')
 await region.evaluate(el=>{el.scrollLeft=el.scrollWidth})
 await shot(kind+'-390-table-right',region)
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'));await shot(kind+'-320-dark',root.locator('.branch-metrics'))
 const reset=root.getByRole('button',{name:kind==='index'?'恢复8个位置、均匀池':kind==='credit'?'恢复论文带读手算例':'恢复理想平均例',exact:true});await reset.focus();await reset.press('Enter')
 const outline=await reset.evaluate(el=>({width:getComputedStyle(el).outlineWidth,style:getComputedStyle(el).outlineStyle}));if(parseFloat(outline.width)<2)throw new Error('keyboard focus invisible')
 if(kind==='index'){await number('visible',8);await number('count',4)}
 else if(kind==='credit'){await number('correct-first',.74);await number('wrong-first',1.446)}
 else {await number('energy-out',0);await number('mean-out',0)}
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 const report={passed:true,kind,states:states.length,numeric_values_checked:values,conditions:states,keyboard_reset:true,focus:outline,keyboard_horizontal_scroll:scrolled,screenshots:shots}
 page.__glm53Audit.interactions??=[];page.__glm53Audit.interactions.push(report)
 return report
}
