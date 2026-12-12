async page=>{
  const {root,shot}=__CONFIG__
  const context=await page.context().browser().newContext({
    isMobile:true,hasTouch:true,viewport:{width:360,height:850},locale:'zh-CN',
    deviceScaleFactor:2,colorScheme:'dark',reducedMotion:'reduce'
  })
  try{
    const p=await context.newPage()
    const errors=[]
    p.on('pageerror',e=>errors.push(e.message))
    p.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
    await p.goto(root+'labs/gpt-early#mod7-paired')
    const box=p.locator('main .mod7-pairs')
    await box.waitFor()
    await p.waitForTimeout(800)
    const act=name=>box.getByRole('button',{name,exact:true}).tap()
    const observe=()=>box.evaluate(el=>{
      const table=el.querySelector('table'), target=el.querySelector('.paired-total')
      return {index:el.querySelector('select').value,inverted:el.querySelector('input').checked,
        score:target?.innerText??null,
        seed37:table?[...table.querySelectorAll('tbody tr')[2].children].map(node=>node.innerText):null,
        colors:[...el.querySelectorAll('.side,.hit')].slice(0,3).map(n=>getComputedStyle(n).color),
        textSize:getComputedStyle(el).fontSize,
        dark:document.documentElement.classList.contains('dark'),coarse:matchMedia('(pointer:coarse)').matches,
        overflow:[document.documentElement,el,table,...el.querySelectorAll('.side,.controls')].filter(Boolean)
          .map(e=>e.scrollWidth-e.clientWidth)}
    })
    await act('第 13 组')
    await act('应该不同')
    const trace=[await observe()]
    await box.locator('.direction label').tap()
    trace.push(await observe())
    await act('第 5 组')
    trace.push(await observe())
    await act('应该相同')
    trace.push(await observe())
    const pref=p.getByRole('button',{name:'阅读设置',exact:true})
    await pref.tap()
    await p.locator('#reading-preferences input').first().press('End')
    await pref.tap()
    await p.waitForTimeout(450)
    trace.push(await observe())
    await box.screenshot({path:shot,animations:'disabled'})
    return {trace,errors}
  }finally{await context.close()}
}
