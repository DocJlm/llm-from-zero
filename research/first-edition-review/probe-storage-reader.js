async page=>{
  const {base,work}=__CONFIG__
  const main=page.locator('main .vp-doc'), errors=[], widths=[]
  let code,commands
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  async function arrival(path){
    await page.waitForURL(base+path)
    await main.locator('#'+path.split('#')[1]).waitFor()
  }
  async function visit(path){
    await page.goto(base+path)
    await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__))
  }
  async function layout(width){
    for(const size of [16,19,22]){
      const ok=await page.evaluate(({width,size})=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
        return document.documentElement.scrollWidth===width && getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===size+'px'
      },{width,size})
      if(!ok)throw Error('viewport '+width+' '+size)
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
  }
  async function download(label,name){
    const [d]=await Promise.all([page.waitForEvent('download'),main.getByRole('link',{name:label,exact:true}).click()])
    if(await d.failure() || d.suggestedFilename()!==name)throw Error('download '+name)
    await d.saveAs(work+'/'+name)
  }
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await visit('course/14-evaluation-reliability/observing-and-intervening')
    await main.getByRole('link',{name:'表 1 的两张考卷',exact:true}).click()
    await arrival('papers/probe-controls#two-probes')
    await layout(width)
    const table=main.locator('table').filter({hasText:'一层隐藏层的 MLP'})
    const last=await table.locator('tbody tr td:last-child').allTextContents()
    if(last.join('/')!=='26.0 个百分点/4.5 个百分点')throw Error('selectivity '+last)
    const distance=await table.evaluate(t=>t.scrollWidth-t.clientWidth)
    if(distance>0){
      await table.focus()
      for(let i=0;i<Math.ceil(distance/15)+3;i++)await table.press('ArrowRight')
      await page.waitForFunction(()=>{
        const t=[...document.querySelectorAll('main table')].find(v=>v.textContent.includes('一层隐藏层的 MLP'))
        return t && t.scrollLeft+t.clientWidth+1>=t.scrollWidth
      })
    }
    await table.screenshot({path:work+'/table-'+width+'.png'})
    await visit('')
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box=page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill('查词表能答对多少')
    const hit=box.locator('a.result').filter({hasText:'查词表能答对多少'}).first()
    await hit.focus();await hit.press('Enter')
    await arrival('papers/probe-controls#seen-word-denominator')
    const snippet=await main.locator('pre code').filter({hasText:'rows = [(23059'}).innerText()
    if(code && code!==snippet)throw Error('printed Python differs')
    code=snippet
    if(width===390)await download('查词表复算包','probe-controls.zip')
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click()
    const para=main.locator('p').filter({hasText:'换到公开的 English Web Treebank'}).first()
    await para.evaluate(el=>{const b=el.getBoundingClientRect();window.scrollBy({top:b.top+b.height*.25-128,behavior:'instant'})})
    await page.waitForFunction(()=>{
      const saved=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')
      return saved?.position?.heading==='seen-word-denominator' && saved.position.tag==='P' &&
        Math.abs(saved.scrollY-window.scrollY)<2
    }).catch(async err=>{throw Error('saving paragraph at width '+width+' and scroll '+await page.evaluate(()=>scrollY)+' '+err)})
    const before=(await para.boundingBox()).y
    await page.goto(base+'reading',{waitUntil:'networkidle'})
    const library=page.locator('.reading-library')
    await library.locator('.saved-item').filter({hasText:'带读词性探针'}).waitFor()
    await library.locator('ol a').filter({hasText:'带读词性探针'}).click()
    await page.waitForFunction(y=>{
      const p=[...document.querySelectorAll('main p')].find(el=>el.textContent.includes('换到公开的 English Web Treebank'))
      return p && Math.abs(p.getBoundingClientRect().y-y)<16
    },before).catch(async err=>{throw Error('restoring paragraph at '+width+' from '+before+' to '+(await para.boundingBox()).y+' '+await page.evaluate(()=>[scrollY,localStorage.getItem('llm0-reading-bookmark:'+location.pathname)])+' '+err)})
    const after=(await para.boundingBox()).y
    await page.getByRole('button',{name:'已收藏',exact:true}).click()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).waitFor()
    await visit('course/12-training-systems/data-parallel-training')
    await main.getByRole('link',{name:'单次更新的张量与显存账单',exact:true}).click()
    await arrival('resources/memory-ledger#one-update-storage')
    await layout(width)
    const raw=await main.locator('pre code').filter({hasText:'--optimizer sgd --output sgd.json'}).innerText()
    if(commands && commands!==raw)throw Error('printed shell differs')
    commands=raw
    const measured=await main.locator('p').filter({hasText:'三个权重分别请求了'}).innerText()
    if(!['192、192、48','512','1,536','2 MiB'].every(x=>measured.includes(x)))throw Error('allocator accounting')
    if(width===390)await download('下载单次更新实验包','update-memory.zip')
    widths.push({width,table_scroll:distance,paragraph_top_before:before,paragraph_top_after:after})
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {code,commands,widths,errors}
}
