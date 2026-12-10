async page => {
  const root='http://127.0.0.1:4267/llm-from-zero/zh-cn/'
  const target=root+'course/09-modern-architectures/architecture-budgets#count-output-head'
  const errors=[],runs=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  const need=(v,n)=>{if(!v)throw new Error(n)}
  for(const [width,theme] of [[320,'dark'],[390,'light'],[1280,'light']]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
    await page.goto(root,{waitUntil:'networkidle'})
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box=page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill('填进预算表')
    const result=box.locator('a.result').filter({hasText:'填进预算表'}).first()
    await result.waitFor()
    need(await result.evaluate(a=>a.href)===target,'search')
    await result.click()
    await page.waitForURL(target)
    await box.waitFor({state:'detached'})
    const section=page.locator('main #count-output-head')
    const table=section.locator('xpath=following::table[1]')
    const amounts=table.locator('tbody tr td:last-child')
    await amounts.nth(5).waitFor()
    const values=(await amounts.allTextContents()).map(v=>Number(v.replaceAll(',','')))
    need(JSON.stringify(values)===JSON.stringify([19298688,49152,42531840,384,19298688,81178752]),'model shapes')
    const answer=page.locator('main details').filter({hasText:'为什么还能数到输出头'})
    const summary=answer.locator('summary')
    need(await answer.getAttribute('open')===null,'initial task')
    await summary.focus()
    await summary.press('Enter')
    need(await answer.getAttribute('open')!==null && (await answer.innerText()).includes('61,830,912'),'excluded embeddings')
    const widths=[]
    for(const size of [16,19,22]){
      const extent=await answer.evaluate((el,n)=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',n+'px')
        return {viewport:document.documentElement.scrollWidth,font:getComputedStyle(el.querySelector('p')).fontSize}
      },size)
      need(extent.viewport===width && extent.font===size+'px',JSON.stringify({width,size,...extent}))
      widths.push({size,...extent})
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
    await summary.press('Space')
    need(await answer.getAttribute('open')===null,'close task')
    await page.reload({waitUntil:'networkidle'})
    await section.waitFor()
    need(page.url()===target,'restore anchor')
    runs.push({width,theme,values,widths})
  }
  need(!errors.length,JSON.stringify(errors))
  return {runs,errors}
}
