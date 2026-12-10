async page => {
  const root='http://127.0.0.1:4267/llm-from-zero/zh-cn/'
  const checks=[
    ['还能复算第二条预测吗','course/03-math-ml/multiclass-softmax-cross-entropy','reopen-prediction','足够接着做下一步吗'],
    ['究竟有几个模型规模','course/09-modern-architectures/scaling-laws','one-size-many-points','换个规模还能一样吗']
  ]
  const errors=[], runs=[]
  const need=(ok,n)=>{ if(!ok) throw new Error(n) }
  page.on('pageerror',e=>errors.push(e.message))
  for (const [width,theme] of [[320,'dark'],[390,'light'],[1280,'light']]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
    const visits=[]
    for(const [query,slug,id,question] of checks) {
      await page.goto(root,{waitUntil:'networkidle'})
      await page.getByRole('button',{name:'搜索教程'}).click()
      const box=page.locator('.VPLocalSearchBox')
      await box.locator('input[type=search]').fill(query)
      const target=root+slug+'#'+id
      await page.waitForFunction(s=>document.querySelector('.VPLocalSearchBox a.result')?.href===s,target)
      await box.locator('a.result').first().click()
      await page.waitForURL(target)
      await box.waitFor({state:'detached'})
      const heading=page.locator('main #'+id)
      await heading.waitFor()
      const details=page.locator('main details').filter({has:page.locator('summary').filter({hasText:question})})
      const summary=details.locator('summary')
      await summary.focus()
      await summary.press('Enter')
      need(await details.getAttribute('open')!==null,'open')
      if(id==='reopen-prediction') {
        const code=await heading.locator('xpath=following::pre[1]').innerText()
        need(code.includes('np.testing.assert_allclose') && code.includes('logits = x @ weights + bias'),'forward code')
        need((await page.locator('main').innerText()).includes('v2 数学 0.98859'),'saved prediction')
      } else {
        const body=await page.locator('main').innerText()
        need(['3,556','61,830,912','1,456,537,600','1,738'].every(x=>body.includes(x)),'trace')
        need((await details.innerText()).includes('同一预算下损失项'),'budget question')
      }
      const measures=[]
      for(const size of [16,19,22]) {
        const value=await heading.evaluate((h,n)=>{
          document.documentElement.style.setProperty('--ev-doc-font-size',n+'px')
          const blocks=[]
          for(let el=h.nextElementSibling;el&&el.tagName!=='H2';el=el.nextElementSibling) blocks.push(el)
          const math=blocks.flatMap(el=>[...el.querySelectorAll('.katex')])
          const overflow=math.filter(el=>{ const r=el.getBoundingClientRect();return r.width>0 && r.right>innerWidth+1 })
          return {extent:document.documentElement.scrollWidth,font:getComputedStyle(blocks[0]).fontSize,
                  overflows:overflow.map(el=>el.querySelector('annotation')?.textContent)}
        },size)
        need(value.extent===width&&value.font===size+'px'&&!value.overflows.length,JSON.stringify({id,width,size,value}))
        measures.push(value)
      }
      await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
      await summary.press('Space')
      need(await details.getAttribute('open')===null,'closed')
      if(id==='one-size-many-points') {
        const old=root+'course/09-modern-architectures/architecture-budgets#count-output-head'
        await page.getByRole('link',{name:'上一节对第一档模型的逐项计数'}).click()
        await page.waitForURL(old)
        await page.locator('main #count-output-head').waitFor()
        await page.goBack()
        await heading.waitFor()
      }
      await page.reload({waitUntil:'networkidle'})
      await heading.waitFor()
      need(page.url()===target,'restore '+id)
      visits.push({id,measures,returned:page.url().slice(root.length)})
    }
    runs.push({width,theme,visits})
  }
  need(!errors.length,JSON.stringify(errors))
  return {runs,errors}
}
