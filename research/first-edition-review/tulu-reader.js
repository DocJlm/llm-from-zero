async page => {
  const {base,work,release}=__CONFIG__
  const model='models/tulu-post-training', paper='papers/tulu-3'
  const main=page.locator('main .vp-doc')
  const errors=[], checked=[], tableScroll=[]
  let code,requests=0
  if(release){
    await page.context().route(release.url,async route=>{
      requests++
      await route.fulfill({path:release.path,contentType:'application/zip',
        headers:{'Content-Disposition':'attachment; filename="finetuning-experiments.zip"'}})
    })
  }
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text())) errors.push(m.text())})
  const assert=(v,message)=>{if(!v)throw Error(message)}
  async function find(q,target){
    await page.goto(base)
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box=page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill(q)
    await box.locator('a.result').filter({hasText:q}).first().click()
    await page.waitForURL(base+target)
    await main.locator('#'+target.split('#')[1]).waitFor()
  }
  async function layout(width){
    for(const size of [16,19,22]){
      const view=await page.evaluate(s=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',s+'px')
        return [document.documentElement.scrollWidth,getComputedStyle(document.querySelector('main .vp-doc p')).fontSize]
      },size)
      assert(view[0]===width && view[1]===size+'px','viewport '+view)
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
  }
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await find('哪个文件能接着写回执',model+'#which-head-writes')
    await layout(width)
    assert((await main.locator('tbody').innerText()).includes('[128264, 4096]'),'head shapes')
    await main.getByRole('link',{name:'原论文带读',exact:true}).click()
    await page.waitForURL(base+paper+'#four-scores')
    await layout(width)
    const summary=main.locator('summary').filter({hasText:'改用宽松规则'})
    await summary.focus()
    await summary.press('Enter')
    assert(await summary.evaluate(s=>s.parentElement.open),'keyboard expansion')
    const explanation=await summary.evaluate(s=>s.parentElement.innerText)
    assert(explanation.includes('两条各自得到真') && explanation.includes('乙仍通过'),'scoring explanation')
    await main.locator('#four-scores').scrollIntoViewIfNeeded()
    const table=main.locator('table')
    const distance=await table.evaluate(t=>t.scrollWidth-t.clientWidth)
    if(distance>0){
      await table.focus()
      for(let i=0;i<Math.ceil(distance/20)+2;i++)await table.press('ArrowRight')
      await page.waitForFunction(()=>{const t=document.querySelector('main .vp-doc table');return t.scrollLeft+1>=t.scrollWidth-t.clientWidth})
      const right=await table.evaluate(t=>t.querySelector('tbody tr:last-child td:last-child').getBoundingClientRect().right-t.getBoundingClientRect().right)
      assert(right<=1,'last table cell out of reach')
      await table.screenshot({path:work+'/answers-right-'+width+'.png'})
      await table.evaluate(t=>{t.scrollLeft=0})
    }
    tableScroll.push({width,distance})
    await table.screenshot({path:work+'/answers-'+width+'.png'})
    const block=main.locator('pre code').filter({hasText:'delta = [p - q'})
    const shown=await block.innerText()
    assert(!code || shown===code,'code changed with viewport')
    code=shown
    if(width===390){
      const link=main.getByRole('link',{name:'第十编 CPU 实验包',exact:true})
      if(release)assert(await link.getAttribute('href')===release.url,'wrong attachment destination')
      // A staged release link opens a new tab. Catch the browser event on either owner.
      const context=page.context()
      let receive
      const download=new Promise(resolve=>{receive=resolve})
      const attach=tab=>tab.once('download',receive)
      context.on('page',attach)
      for(const tab of context.pages())attach(tab)
      let timer
      let file
      try{
        const until=new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('download timeout; intercepted '+requests)),30000)})
        await link.click()
        file=await Promise.race([download,until])
      }finally{
        clearTimeout(timer)
        context.off('page',attach)
        for(const tab of context.pages())tab.off('download',receive)
      }
      assert(!await file.failure() && file.suggestedFilename()==='finetuning-experiments.zip','download failed')
      await file.saveAs(work+'/finetuning-experiments.zip')
    }
    await main.getByRole('link',{name:'回到 Tülu 的阶段与输出头'}).click()
    await page.waitForURL(base+model+'#which-head-writes')
    await find('两个回答要各除一次',paper+'#two-response-lengths')
    checked.push(width)
  }
  assert(requests===(release?1:0) && !errors.length,'network or page error '+JSON.stringify(errors))
  return {code,checked,requests,errors,tableScroll}
}
