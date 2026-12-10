async page => {
  const {base,work,production} = __CONFIG__
  const cases = [], errors = []
  page.on('pageerror', e => errors.push(e.message))
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:900})
    await page.goto(base+'zh-cn/')
    const footer=page.locator('.VPFooter').getByRole('link',{name:'CC BY-NC-SA 4.0 与第三方许可'})
    await footer.click()
    const heading=page.getByRole('heading',{name:'网站来源与许可'})
    await heading.waitFor()
    await page.waitForURL(base+'zh-cn/resources/#site-credits')
    const paths=[
      ['Inter 字体许可全文','Inter-OFL.txt','2016 The Inter Project Authors'],
      ['KaTeX 字体许可与保留名称','KaTeX-fonts-OFL.txt','with Reserved Font Name KaTeX_Size3.']
    ]
    const deps=page.getByRole('link',{name:'查看这次构建的依赖声明'})
    if(production)paths.push(['查看这次构建的依赖声明','dependencies.txt','## minisearch - '],
      ['fastdom 的原始许可声明','fastdom-MIT.txt','Copyright (c) 2016 Wilson Page'])
    else if(await deps.count())throw Error('development links to a build-only asset')
    const credits=page.locator('main .vp-doc')
    await heading.scrollIntoViewIfNeeded()
    const layout=await heading.evaluate(el=>[document.documentElement.scrollWidth,el.getBoundingClientRect().width])
    if(layout[0]!==width || !layout[1])throw Error('layout '+layout)
    await heading.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-150,behavior:'instant'}))
    await page.screenshot({path:work+'/credits-'+width+'.png'})
    for(const [label,file,marker] of paths){
      const a=credits.getByRole('link',{name:label,exact:true})
      if(new URL(await a.getAttribute('href'),page.url()).href!==base+'notices/'+file)throw Error(label)
      await a.click()
      await page.waitForURL(base+'notices/'+file)
      const raw=await page.locator('body').innerText()
      if(!raw.includes(marker))throw Error('plain text '+label)
      await page.goBack()
      await heading.waitFor()
    }
    cases.push({width,files:paths.map(p=>p[1])})
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {cases,errors}
}
