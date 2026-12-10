async page => {
  const root = 'http://127.0.0.1:4267/llm-from-zero/zh-cn'
  const runs = [], errors = []
  const requireValue = (ok, what) => { if (!ok) throw new Error(what) }
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', msg => {
    if (msg.type()==='error' || /hydration.*mismatch/i.test(msg.text())) errors.push(msg.text())
  })
  const cases = [
    ['MAMBA-TRANSFORMER Synergy',['hunyuan-turbos']],
    ['arXiv:2604.14148v1',['seedance','seedance-audio-video','seedance-evaluation']],
    ['arXiv: 2604.14148v1',['seedance','seedance-audio-video','seedance-evaluation']],
    ['2604.14148v2',[]],
    ['2023.acl-long.792',['llm-blender']],
    ['hy3 正式发布',['hunyuan-hy3']],
  ]
  for (const [width,theme] of [[320,'dark'],[390,'light'],[1280,'light']]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
    await page.goto(root+'/papers/', {waitUntil:'networkidle'})
    const directory=page.locator('.content-directory')
    const filter=directory.getByRole('searchbox',{name:'筛选本目录'})
    const state=directory.getByRole('status')
    const rows=directory.locator('.directory-group li')
    await filter.waitFor()
    const collect=() => rows.evaluateAll(items => items.map(li=>{
      const chapter=li.querySelector('.directory-chapter')
      const original=li.querySelector('small a')
      return {chapter:new URL(chapter.href).pathname.split('/').at(-1),title:original.textContent.trim(),
        href:original.href, target:original.target, rel:original.rel}
    }))
    requireValue((await rows.count()) === 131,'full directory')
    const full=await collect()
    requireValue(full.every(r=>r.target==='_blank' && r.rel.includes('noopener') && r.rel.includes('noreferrer')),'source link')
    const results=[]
    for (const [query,expected] of cases) {
      await filter.fill(query)
      await page.waitForFunction(count=>document.querySelector('.content-directory [role=status]').textContent.trim()===count+' 篇',expected.length).catch(async error=>{
        throw new Error(width+'px '+query+' returned '+await state.textContent()+'; '+error.message)
      })
      const actual=await collect()
      requireValue(JSON.stringify(actual.map(r=>r.chapter).sort())===JSON.stringify([...expected].sort()),query)
      if (!expected.length) requireValue(await directory.locator('.directory-empty').isVisible(),'empty state')
      if (query.includes('Synergy')) {
        await filter.focus()
        await filter.press('Tab')
        requireValue(await page.locator(':focus').getAttribute('class')==='directory-chapter','chapter keyboard')
        await page.keyboard.press('Tab')
        requireValue(await page.locator(':focus').getAttribute('href')===actual[0].href,'original keyboard')
        await page.keyboard.press('Shift+Tab')
        await page.keyboard.press('Enter')
        await page.waitForURL('**/papers/hunyuan-turbos')
        await page.goBack({waitUntil:'networkidle'})
        await filter.waitFor()
      }
      results.push({query,rows:actual})
    }
    await filter.fill('')
    await page.waitForFunction(()=>document.querySelector('.content-directory [role=status]').textContent.trim()==='131 篇')
    const sizes=[]
    for (const fontSize of [16,19,22]) {
      const measured=await directory.evaluate((el, value)=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',value+'px')
        const links=[...el.querySelectorAll('small a')]
        const bounds=links.flatMap(link=>Array.from(link.getClientRects()))
        return {documentWidth:document.documentElement.scrollWidth,
          overflow:bounds.some(b=>b.left < -1 || b.right > innerWidth+1)}
      },fontSize)
      requireValue(measured.documentWidth===width && !measured.overflow,'overflow '+width+' '+fontSize)
      sizes.push({fontSize,...measured})
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
    runs.push({width,theme,total:full.length,results,sizes,entries:width===320?full:undefined})
  }
  requireValue(errors.length===0,JSON.stringify(errors))
  return {runs,errors}
}
