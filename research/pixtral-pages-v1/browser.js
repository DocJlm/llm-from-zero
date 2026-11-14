async (page, {
  pages = ['models/pixtral','papers/pixtral','labs/seat-map-packing'],
  clipping = '.seat-inputs,.seat-maps,.seat-lab', widget = '.seat-lab',
  scratch = '.references/pixtral-pages-v1', downloadLabel = '下载座位图 CPU 实验包',
  firstCourse = 'course/16-multimodal/visual-sequences',
  secondCourse = 'course/16-multimodal/visual-evidence-evaluation',
  labCourse = 'course/16-multimodal/image-resolution-and-documents',
  terms = ['Pixtral 怎样把两张图','读图分数算了什么','座位图实验'],
  linkPairs
} = {}) => {
  const base = 'http://127.0.0.1:4267/llm-from-zero/zh-cn/'
  const errors = [], layouts = [], bookmarks = [], links = [], searches = [], screenshots = []
  const check = (ok,why) => { if (!ok) throw Error(why) }
  page.on('pageerror', e=>errors.push(e.message))
  page.on('console', msg=>{ if (['warning','error'].includes(msg.type())) errors.push(msg.text()) })
  const ready = () => page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
  for (const slug of pages) {
    await page.goto(base+slug)
    await ready()
    await page.getByRole('button',{name:'阅读设置',exact:true}).click()
    await page.locator('#reading-preferences input[min="16"]').press('End')
    await page.keyboard.press('Escape')
    const fav=page.getByRole('button',{name:'收藏本篇',exact:true})
    if (await fav.count()) await fav.click()
    const exercises = page.locator('.vp-doc details.check-question')
    check(await exercises.count()===3,slug+' exercise count')
    for (const d of await exercises.all()) {
      await d.locator('summary').press('Enter')
      check(await d.getAttribute('open')!==null,slug+' disclosure')
      await d.locator('summary').press('Enter')
    }
    for (const width of [320,390,768,1365]) {
      await page.setViewportSize({width,height:900})
      for (const dark of [false,true]) {
        await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark)
        await page.waitForTimeout(150)
        const layout=await page.evaluate(selector=>{
          const article=document.querySelector('.vp-doc')
          return {viewport:innerWidth, width:document.documentElement.scrollWidth,
            font:getComputedStyle(document.documentElement).getPropertyValue('--ev-doc-font-size').trim(),
            math:article.querySelectorAll('.katex-mathml math').length,
            visibleMath:article.querySelectorAll('.katex-html').length,
            errors:article.querySelectorAll('.katex-error').length,
            clipped:Array.from(article.querySelectorAll(selector)).some(e=>e.scrollWidth>e.clientWidth+1)}
        },clipping)
        check(layout.width===width && layout.font==='22px' && layout.math>0 && layout.math===layout.visibleMath && !layout.clipped && !layout.errors, JSON.stringify({slug,width,layout}))
        layouts.push({slug,width,dark,...layout})
        if ((width===390 && dark)||(width===1365 && !dark)) {
          const target=page.locator(slug.startsWith('labs/')?widget:'.vp-doc h2').first()
          await target.evaluate(n=>scrollTo({top:n.getBoundingClientRect().top+scrollY-90,behavior:'instant'}))
          await page.waitForTimeout(450)
          const path=scratch+'/'+slug.replace('/','-')+'-'+width+'.png'
          await page.screenshot({path,animations:'disabled'})
          screenshots.push(path)
        }
      }
    }
    await page.locator('.vp-doc h2').last().evaluate(n=>scrollTo({top:n.getBoundingClientRect().top+scrollY,behavior:'instant'}))
    await page.waitForTimeout(850)
    const y=await page.evaluate(()=>JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))?.scrollY)
    check(y>0,slug+' progress')
    await page.reload()
    await ready()
    await page.getByRole('button',{name:'已收藏',exact:true}).waitFor()
    await page.waitForFunction(y=>Math.abs(scrollY-y)<6,y,{timeout:8000})
    bookmarks.push({slug,y})
  }
  const d=page.waitForEvent('download')
  await page.getByRole('link',{name:downloadLabel}).click()
  const download=await d
  await download.saveAs(scratch+'/browser.zip')
  check(await download.failure()===null, 'download')
  for(const [from,to] of linkPairs ?? [
    [firstCourse,pages[0]],[secondCourse,pages[1]],
    [labCourse,pages[2]],[pages[0],pages[2]],[pages[1],pages[0]],[pages[2],pages[1]]]){
    await page.goto(base+from)
    await ready()
    await page.locator('.vp-doc a[href="/llm-from-zero/zh-cn/'+to+'"]').first().click()
    await page.waitForURL(base+to)
    links.push({from,to})
  }
  await page.getByRole('button',{name:'搜索教程',exact:true}).click()
  for(const [index,term] of terms.entries()){
    const slug=pages[index]
    await page.getByRole('searchbox').fill(term)
    await page.waitForFunction(s=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes('/'+s)),slug)
    searches.push(term)
  }
  await page.keyboard.press('Escape')
  check(!errors.length,JSON.stringify(errors))
  return {layouts,bookmarks,links,searches,screenshots,errors,download:download.suggestedFilename()}
}
