async page => {
  const base = 'http://127.0.0.1:4266/llm-from-zero/zh-cn/'
  const slugs = ['models/devstral','papers/devstral-agents','labs/repair-submissions']
  const layouts = [], bookmarks = [], links = [], searches = [], screenshots = [], errors = [], warnings = []
  const check = (ok, label) => { if (!ok) throw new Error(label) }
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', msg => {
    if (msg.type() === 'error') errors.push(msg.text())
    if (msg.type() === 'warning') warnings.push(msg.text())
  })
  const ready = async () => {
    await page.locator('.reading-toolbar').waitFor()
    await page.waitForFunction(() => Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
  }
  for (const slug of slugs) {
    await page.goto(base + slug)
    await ready()
    await page.getByRole('button',{name:'阅读设置',exact:true}).click()
    await page.locator('#reading-preferences input[min="16"]').press('End')
    await page.keyboard.press('Escape')
    const fav = page.getByRole('button',{name:'收藏本篇',exact:true})
    if (await fav.count()) await fav.click()
    const exercises = page.locator('.vp-doc details.check-question')
    check(await exercises.count() === 3,'exercise count')
    for (const exercise of await exercises.all()) {
      await exercise.locator('summary').click()
      check(await exercise.getAttribute('open') !== null,'expand exercise')
      await exercise.locator('summary').click()
    }
    const widths=slug.startsWith('labs/') ? [320,390,768,1024,1200,1365] : [320,390,768,1365]
    for (const width of widths) {
      await page.setViewportSize({width,height:900})
      for (const dark of [false,true]) {
        await page.evaluate(dark => document.documentElement.classList.toggle('dark',dark),dark)
        await page.waitForTimeout(120)
        const result = await page.evaluate(() => ({
          viewport:innerWidth,pageWidth:document.documentElement.scrollWidth,
          font:getComputedStyle(document.documentElement).getPropertyValue('--ev-doc-font-size').trim(),
          badFormula:document.querySelectorAll('.katex-error').length,
          optionWidths:[...document.querySelectorAll('.repair-choices select')].map(select=>{
            const full=select.cloneNode(true)
            full.style.cssText='position:absolute;visibility:hidden;width:max-content;max-width:none;min-width:0'
            select.parentNode.appendChild(full)
            const naturalWidth=full.getBoundingClientRect().width
            full.remove()
            return {label:select.parentNode.firstChild.textContent.trim(),available:select.getBoundingClientRect().width,naturalWidth}
          }),
          widgetOverflow:[...document.querySelectorAll('.repair-lab,.repair-choices')].some(n=>n.scrollWidth>n.clientWidth+1)
        }))
        check(result.font==='22px' && result.pageWidth===width && !result.badFormula && !result.widgetOverflow && result.optionWidths.every(x=>x.available+1>=x.naturalWidth),JSON.stringify({slug,width,dark,result}))
        layouts.push({slug,width,dark,...result})
        if ((width===390 && dark) || (width===1365 && !dark)) {
          const target=page.locator(slug.startsWith('labs')?'.repair-lab':'.vp-doc h2').first()
          await target.evaluate(n=>scrollTo({top:n.getBoundingClientRect().top+scrollY-95,behavior:'instant'}))
          await page.waitForTimeout(550)
          const path='.references/repair-pages-v1/'+slug.replace('/','-')+'-'+width+'.png'
          await page.screenshot({path,animations:'disabled'})
          screenshots.push(path)
        }
      }
    }
    await page.locator('.vp-doc h2').last().evaluate(n=>scrollTo({top:n.getBoundingClientRect().top+scrollY,behavior:'instant'}))
    await page.waitForTimeout(850)
    const y=await page.evaluate(()=>JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))?.scrollY)
    check(y>0,'saved scroll')
    await page.reload()
    await ready()
    await page.getByRole('button',{name:'已收藏',exact:true}).waitFor()
    await page.waitForFunction(y=>Math.abs(scrollY-y)<6,y,{timeout:8000})
    bookmarks.push({slug,y})
  }

  const downloadPromise=page.waitForEvent('download')
  await page.getByRole('link',{name:'下载补丁交付 CPU 实验包'}).click()
  const download=await downloadPromise
  await download.saveAs('.references/repair-pages-v1/browser.zip')
  check(await download.failure()===null,'download failed')
  for (const [from,to] of [
    ['course/14-evaluation-reliability/scoring-text-and-code','papers/devstral-agents'],
    ['course/15-applications/agent-control-loop','models/devstral'],
    ['course/15-applications/agent-control-loop','labs/repair-submissions'],
    ['models/codestral','models/devstral'],['models/devstral','papers/devstral-agents'],
    ['papers/devstral-agents','labs/repair-submissions'],['labs/repair-submissions','models/devstral']
  ]) {
    await page.goto(base+from)
    await ready()
    await page.locator('.vp-doc a[href="/llm-from-zero/zh-cn/'+to+'"]').first().click()
    await page.waitForURL(base+to)
    links.push({from,to})
  }
  await page.getByRole('button',{name:'搜索教程',exact:true}).click()
  for(const [q,slug] of [['Devstral 怎样在一个代码库里修错','models/devstral'],['234 道题是怎样修好的','papers/devstral-agents'],['该交哪份补丁','labs/repair-submissions']]){
    await page.getByRole('searchbox').fill(q)
    await page.waitForFunction(s=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes('/'+s)),slug)
    searches.push(q)
  }
  await page.keyboard.press('Escape')
  check(!errors.length,'browser errors '+JSON.stringify(errors))
  return {layouts,bookmarks,links,searches,screenshots,errors,warnings,download:download.suggestedFilename()}
}
