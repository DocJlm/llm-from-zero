async page => {
  const layout=page.locator('[data-glm-mode="layout"]'),flow=page.locator('[data-glm-mode="flow"]'),screens=[]
  let layoutChecks=0,flowChecks=0
  const cases={reverse:{inputs:['小雨','把','空','放进','空','开始','箱子','里','开始','红球'],targets:['箱子','里','结束','红球','结束'],p1:[4,4,4,2,2],p2:[1,2,3,1,2]},forward:{inputs:['小雨','把','空','放进','空','开始','红球','开始','箱子','里'],targets:['红球','结束','箱子','里','结束'],p1:[2,2,4,4,4],p2:[1,2,1,2,3]}}
  function equal(a,b,label){if(JSON.stringify(a)!==JSON.stringify(b))throw new Error(label+': '+JSON.stringify(a))}
  async function settle(){await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'))}
  async function shot(locator,name){await locator.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-105));await settle();const file='output/playwright/glm-formal/'+name+'-v2.png';await page.screenshot({path:file});screens.push(file);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow')}
  await page.setViewportSize({width:1365,height:1000});await page.evaluate(()=>document.fonts.ready)
  const desktopWidths=await page.locator('.glm-scroll').evaluateAll(els=>els.map(el=>({client:el.clientWidth,scroll:el.scrollWidth})));if(desktopWidths.some(x=>x.scroll>x.client+1))throw new Error('desktop tables unnecessarily scroll')
  for(const [order,expected] of Object.entries(cases)){
    await layout.getByRole('combobox',{name:'片段生成顺序',exact:true}).selectOption(order)
    const rows=await layout.locator('tbody tr').evaluateAll(rows=>rows.map(tr=>[...tr.cells].map(td=>td.textContent.trim())))
    equal(rows,expected.inputs.map((word,i)=>[`${i} · ${i<5?'A':'B'}`,word,i<5?'忽略':expected.targets[i-5],String(i<5?i:expected.p1[i-5]),String(i<5?0:expected.p2[i-5]),String(Number(i>=5))]),'layout arrays')
    for(let i=0;i<10;i++){
      await layout.getByRole('combobox',{name:'检查哪个输入位置',exact:true}).selectOption(String(i))
      const indices=Array.from({length:Math.max(5,i+1)},(_,j)=>j)
      equal(await layout.locator('[data-value="visible"]').textContent(),'可读取 '+indices.join('、'),'visible')
      equal(await layout.locator('[data-value="target"]').textContent(),i<5?'属于A：只提供上下文，不计算目标损失。':'此处预测：'+expected.targets[i-5],'target')
      layoutChecks++
    }
  }
  await layout.getByRole('button',{name:'复位本例'}).click();await shot(layout,'layout-desktop');await shot(layout.locator('table'),'layout-desktop-table')
  for(const order of ['reverse','forward'])for(const mask of ['correct','wrong'])for(const layers of ['1','2']){
    await flow.getByRole('combobox',{name:'片段生成顺序',exact:true}).selectOption(order)
    await flow.getByRole('combobox',{name:'可见关系',exact:true}).selectOption(mask)
    await flow.getByRole('combobox',{name:'传播层数',exact:true}).selectOption(layers)
    equal(await flow.locator('[data-value="signal"]').textContent(),mask==='wrong'&&layers==='2'?'1/12':'0','signal')
    const matrix=await flow.locator('tbody tr').evaluateAll(rows=>rows.map(tr=>[...tr.querySelectorAll('td')].map(td=>td.textContent.trim())))
    equal(matrix,Array.from({length:10},(_,i)=>Array.from({length:10},(_,j)=>(mask==='wrong'&&i<5)||j<5||j<=i?'●':'×')),'matrix')
    equal(await flow.locator('[data-value="edges"]').textContent(),`共${mask==='wrong'?90:65}条可见边。位置5直接能读0、1、2、3、4、5，其中始终没有6。`,'edges')
    const route=await flow.locator('[data-value="path"]').textContent()
    equal(route,mask==='wrong'&&layers==='2'?`一条信息路径：6（${cases[order].inputs[6]}） → 0（小雨） → 5（开始）`:'在当前层数内，未来位置6没有通往位置5的路径。','signal route')
    flowChecks++
  }
  await shot(flow,'flow-desktop-wrong');await shot(flow.locator('table'),'flow-desktop-matrix')
  const answers=page.getByText('展开完整解答',{exact:true});equal(await answers.count(),6,'answers')
  for(let i=0;i<6;i++){await answers.nth(i).click();equal(await answers.nth(i).evaluate(el=>el.parentElement.open),true,'answer open')}
  for(let i=0;i<6;i++)await answers.nth(i).click()
  await page.setViewportSize({width:390,height:844});await settle()
  await shot(layout,'layout-390-light');await shot(layout.locator('table'),'layout-390-table');await shot(flow,'flow-390-light');await shot(flow.locator('.glm-result'),'flow-390-result')
  await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'));await page.setViewportSize({width:320,height:780});await settle()
  await shot(flow.locator('table'),'flow-320-dark-matrix')
  const scroll=flow.getByRole('region',{name:'可见关系矩阵，可横向滚动',exact:true});await scroll.focus();await scroll.press('ArrowRight')
  await page.waitForFunction(()=>document.querySelector('[data-glm-mode="flow"] .glm-scroll').scrollLeft>0)
  const scrollLeft=await scroll.evaluate(el=>el.scrollLeft)
  await shot(layout.locator('table'),'layout-320-dark-table')
  await flow.getByRole('button',{name:'复位本例'}).click();await layout.getByRole('button',{name:'复位本例'}).click()
  await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});await settle()
  return {passed:true,desktop_table_widths:desktopWidths,layout_checks:layoutChecks,flow_checks:flowChecks,matrix_cells_per_state:100,answers:6,math_nodes:await page.locator('.vp-doc .katex').count(),keyboard_horizontal_scroll:scrollLeft,screenshots:screens}
}
