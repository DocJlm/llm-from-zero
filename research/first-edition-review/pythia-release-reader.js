async page=>{
  const {base,work}=__CONFIG__
  const main=page.locator('main .vp-doc')
  const errors=[],widths=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  let code
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await page.goto(base)
    await page.getByRole('button',{name:'搜索教程'}).click()
    const search=page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill('两次实验真的从同一处出发吗')
    await search.locator('a.result').filter({hasText:'两次实验真的从同一处出发吗'}).first().click()
    await page.waitForURL(base+'models/pythia#seed-starting-weights')
    await main.locator('#seed-starting-weights').waitFor()
    const table=main.locator('table').filter({hasText:'只换初始化种子，三条'})
    const row=await table.locator('tr').filter({hasText:'只换初始化种子，三条'}).locator('td').allInnerTexts()
    if(row.slice(1).join('/')!=='三处均不同/三处均相同/三处均不同')throw Error('weight comparison '+row)
    if(await page.evaluate(()=>innerWidth!==document.documentElement.scrollWidth))throw Error('model overflow')
    const distance=await table.evaluate(el=>el.scrollWidth-el.clientWidth)
    if(distance>0){
      await table.focus()
      for(let i=0;i<Math.ceil(distance/15)+3;i++)await table.press('ArrowRight')
      await page.waitForFunction(()=>{const t=[...document.querySelectorAll('main table')].find(el=>el.textContent.includes('只换初始化种子，三条'));return t.scrollLeft+t.clientWidth+1>=t.scrollWidth})
    }
    await table.screenshot({path:work+'/table-'+width+'.png'})
    await main.getByRole('link',{name:'用评测报告辨认另一种混淆',exact:true}).click()
    await page.waitForURL(base+'papers/pythia#ten-seed-reports')
    await main.locator('#ten-seed-reports').waitFor()
    const scores=await main.locator('strong').filter({hasText:'2,648、2,610、2,638'}).innerText()
    if(scores.replace(/,/g,'')!=='2648、2610、2638、2245、1344、2579、2663、2621、2590、2444')throw Error('scores')
    await main.getByRole('link',{name:'用 Python 重算中位数',exact:true}).click()
    await page.waitForURL(base+'labs/checkpoint-observer#seed-median')
    await main.locator('#seed-median').waitFor()
    const seen=await main.locator('pre code').filter({hasText:'median(correct)'}).innerText()
    if(code && code!==seen)throw Error('code changed with viewport')
    code=seen
    const summary=main.locator('summary').filter({hasText:'两条轨迹都答对 2,610 题'})
    await summary.focus()
    await summary.press('Enter')
    if(!await summary.evaluate(el=>el.parentElement.open))throw Error('keyboard disclosure')
    const math=await summary.evaluate(el=>el.parentElement.querySelector('annotation')?.textContent)
    if(math!=='2610+2610-5153=67')throw Error('intersection math: '+math)
    await main.getByRole('link',{name:'报告归属与选择步骤',exact:true}).click()
    await page.waitForURL(base+'papers/pythia#ten-seed-reports')
    if(await page.evaluate(()=>innerWidth!==document.documentElement.scrollWidth))throw Error('paper overflow')
    widths.push({width,table_scroll:distance})
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {widths,code,errors}
}
