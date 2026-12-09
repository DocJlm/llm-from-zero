async page=>{
  const {url,width,theme,out,work,rows,pairs,code}=__CONFIG__
  const errors=[],states=[],shots=[],layouts=[]
  const need=(ok,msg)=>{if(!ok)throw Error(width+' '+msg)}
  const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width,height:900})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(url)
  const main=page.locator('main')
  const lab=main.locator('.sum-codes')
  const buttons=lab.getByRole('button')
  const q=main.locator('.check-question').filter({hasText:'回绕这次答对了'})
  const shot=async (target,key)=>{
    const file=key+'-'+width+'.png'
    await page.setViewportSize({width,height:1800})
    await target.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await target.screenshot({path:out+'/'+file,animations:'disabled'})
    shots.push(file)
    await page.setViewportSize({width,height:900})
  }
  await lab.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  const bits=lab.getByRole('combobox')
  const reverse=lab.getByRole('checkbox',{name:'倒序'})
  const inspect=async(row,i)=>{
    const actual=await lab.evaluate(el=>({
      selected:[...el.querySelectorAll('button')].map(b=>b.getAttribute('aria-pressed')==='true'),
      bits:Number(el.querySelector('select').value),reverse:el.querySelector('input').checked,
      codes:[...el.querySelectorAll('samp')].map(t=>t.textContent.split(' ').map(Number)),
      range:el.querySelector('.range').textContent.trim(),
      rows:[...el.querySelectorAll('li')].map(li=>({
        step:li.querySelector('.step b').textContent,
        term:li.querySelector('.step span').textContent,
        values:[...li.querySelectorAll('dd')].map(dd=>Number(dd.textContent)),
        changed:[...li.querySelectorAll('dd')].map(dd=>dd.classList.contains('changed')),
        outside:li.classList.contains('outside')&&!!li.querySelector('strong')
      })),
      msg:el.querySelector('[role=status]').textContent.replace(/\s+/g,''),
      dark:document.documentElement.classList.contains('dark')
    }))
    need(actual.dark===(theme==='dark')&&eq(actual.selected,[0,1,2].map(k=>k===row.k)),'selection')
    need(actual.bits===row.bits&&actual.reverse===row.reverse&&eq(actual.codes,pairs[row.k]),'inputs '+i)
    need(actual.range==='能保存的整数范围为 '+row.low+' 到 '+row.high,'range')
    need(actual.rows.length===5,'length')
    for(const [j,r] of actual.rows.entries()){
      const s=row.steps[j]
      need(r.step==='第 '+(j+1)+' 步'&&r.term==='第 '+s.term+' 项乘积 '+s.product,'order '+JSON.stringify(r))
      need(eq(r.values,[s.exact,s.wrap,s.clip])&&r.outside===s.outside&&
        eq(r.changed,[false,s.wrap!==s.exact,s.clip!==s.exact]),'sums '+JSON.stringify(r))
    }
    const [e,w,c]=row.scaled.map(t=>{const [a,b=1]=t.split('/').map(Number);return a/b})
    const prefix=row.first?'第'+row.first+'步首次越界。':'五步都在范围内。'
    need(actual.msg===prefix+'乘回尺度后，精确值为'+e+'，回绕为'+w+'，饱和为'+c+'。','conclusion '+actual.msg)
    states.push({i,...actual})
  }
  for(const [i,row] of rows.entries()){
    if(i&&i%8===0)await buttons.nth(row.k).press(row.k===1?'Enter':'Space')
    if(i%2===0)await bits.selectOption({label:String(row.bits)})
    if(i)await reverse.press('Space')
    await inspect(row,i)
    if(i===1||i===20)await shot(lab,i===1?'cancel':'maximum')
  }
  await q.locator('summary').press('Enter')
  need((await q.innerText()).includes('8 位回绕留下 −106'),'answer')
  need((await main.locator('.language-python pre code').filter({hasText:'unpacked_valid_codes'}).innerText()).trim()===code.trim(),'listing')
  await buttons.first().click()
  await bits.selectOption({label:'8'})
  for(let size=16;size<=22;size++){
    const view=await lab.evaluate((el,size)=>{
      document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
      const boxes=[el,...el.querySelectorAll('.codes,li,dl,dd,dt,.step,button,label,.range,[role=status]')]
      return {size,font:getComputedStyle(document.querySelector('main p')).fontSize,doc:document.documentElement.scrollWidth,
        overflow:boxes.filter(n=>n.scrollWidth>n.clientWidth+1).map(n=>n.className),
        height:Math.min(...[...el.querySelectorAll('label,select,button')].map(n=>n.getBoundingClientRect().height))}
    },size)
    need(view.font===size+'px'&&!view.overflow.length&&view.doc===width&&view.height>=44,'layout '+JSON.stringify(view))
    layouts.push(view)
  }
  const linked=[]
  for(const anchor of ['partial-overflow','integer-bound','integer-replay']){
    await main.locator('a[href="#'+anchor+'"]:not(.header-anchor)').first().click()
    await page.waitForURL(url+'#'+anchor)
    linked.push(page.url())
  }
  const links=main.getByRole('link',{name:'第十三编推理实验包',exact:true})
  need(await links.count()===2&&await links.first().getAttribute('href')===await links.last().getAttribute('href'),'package')
  const [download]=await Promise.all([page.waitForEvent('download'),links.last().click()])
  await download.saveAs(work+'/inference-experiments.zip')
  return {width,theme,states,shots,layouts,errors,linked,download:download.suggestedFilename(),browser:await page.evaluate(()=>navigator.userAgent)}
}
