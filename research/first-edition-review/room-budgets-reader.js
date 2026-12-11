async page => {
  const {root, folder, rows} = __CONFIG__
  const slug = 'labs/failure-evidence'
  const target = root + slug + '#paired-output-budgets'
  const errors = [], checks = []
  const assert = (ok, name) => { if (!ok) throw Error(JSON.stringify(name)) }
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', m => { if (m.type()==='error' || /hydration.*mismatch/i.test(m.text())) errors.push(m.text()) })
  for (const width of [320, 390, 1280]) {
    await page.setViewportSize({width, height:900})
    await page.emulateMedia({colorScheme:width===320?'dark':'light', reducedMotion:'reduce'})
    await page.goto(root+'course/17-independent-research/learning-from-failed-experiments')
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__)
    const link = page.locator('main .vp-doc a[href$="#paired-output-budgets"]')
    await link.click()
    await page.waitForURL(target)
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    const box=page.getByRole('region',{name:'核对两档上限的查号回答'})
    const select=box.getByRole('combobox',{name:'选择一道题'})
    await select.waitFor()
    assert(await select.inputValue()==='N02','initial question')
    const choiceCount=await select.locator('option').count()
    assert(choiceCount===rows.length && choiceCount===24,'question count')
    let layouts=0, inspected=0
    for(const row of rows) {
      await select.selectOption(row.id)
      assert(await box.locator('.question').innerText()===row.question,row.id)
      assert(JSON.stringify(await box.locator('.passages li').allTextContents())===JSON.stringify(row.rows),'source')
      const expected=await box.locator('.expected strong').allTextContents()
      assert(expected.join('/')===row.target+'/'+row.cite,'target')
      const answers=box.locator('.response')
      for (const [i,answer] of row.outputs.entries()){
        const shown=answers.nth(i)
        assert(await shown.locator('b').innerText()===('上限 '+answer.cap+' 词元'),row.id)
        const text=await shown.locator('.original').textContent()
        assert(text===answer.text,[row.id,answer.cap,text])
        const stop=await shown.locator('.stop').innerText()
        assert(stop===(answer.stop==='limit'?'达到上限':'正常结束')+' · 实际 '+answer.count+' 词元',[row.id,stop])
        assert(await shown.locator('.grade').innerText()==='首行 '+answer.first+' 分 · 整份 '+answer.full+' 分',row.id)
        inspected++
      }
      const status=await box.locator('.comparison').innerText()
      assert(status.includes(row.first_cap+' 档') && status.includes(row.identical?'完整输出的词元序列相同':row.outputs[0].count+' 个词元与短档逐个相同'),status)
      const layout=await box.evaluate((node,w)=>{
        const root=document.documentElement
        const checks=[]
        for(const font of [16,19,22]){
          root.style.setProperty('--ev-doc-font-size',font+'px')
          const panels=[...node.querySelectorAll('.response')].map(p=>p.getBoundingClientRect())
          const stacked=Math.abs(panels[0].x-panels[1].x)<1
          const overflow=Math.max(0,...[node,...node.querySelectorAll('.passages,.response,.original,.comparison,select')].map(e=>e.scrollWidth-e.clientWidth))
          checks.push({font, width:root.scrollWidth, overflow, stacked})
        }
        root.style.removeProperty('--ev-doc-font-size')
        return checks
      },width)
      assert(layout.every(s=>s.width===width && s.overflow<=1 && (width===1280 || s.stacked)),[row.id,layout])
      layouts+=layout.length
    }
    await select.selectOption('N02')
    await box.locator('.outputs').evaluate(n=>n.scrollIntoView({block:'center'}))
    await page.waitForTimeout(320)
    await page.screenshot({path:folder+'/responses-'+width+'.png'})
    await select.focus()
    await select.press('ArrowDown')
    assert(await select.inputValue()==='N03','keyboard selection')
    const solution=page.locator('main details').filter({hasText:'为什么只多用两个词元'})
    await solution.locator('summary').press('Enter')
    assert(await solution.getAttribute('open')!==null && (await solution.innerText()).includes('377 个'),'answer')
    await solution.locator('summary').press('Enter')
    let downloadPath=null
    if (width===390) {
      const awaited=page.waitForEvent('download',{timeout:25000})
      await page.locator('main .vp-doc a[href$="/room-budgets.zip"]').click()
      const download=await awaited
      assert(download.suggestedFilename()==='room-budgets.zip',download.url())
      await download.saveAs(folder+'/room-budgets.zip')
      downloadPath=new URL(download.url()).pathname
    }
    await page.getByRole('button',{name:'搜索教程'}).click()
    const dialog=page.locator('.VPLocalSearchBox')
    await dialog.locator('input[type=search]').fill('哪几题从截断变成答对')
    const first=dialog.locator('a.result').first()
    await first.waitFor()
    assert(await first.evaluate(n=>decodeURI(n.href))===target,'search target')
    await first.press('Enter')
    await page.waitForFunction(()=>document.activeElement?.id==='paired-output-budgets')
    checks.push({width, inspected, layouts, downloadPath, search:target.slice(root.length), keyboard:'N03'})
  }
  return {checks,errors}
}
