async page=>{
  const {url,width,theme,out,work,rows,code}=__CONFIG__
  const errors=[],states=[],shots=[],layouts=[]
  const need=(ok,msg)=>{if(!ok)throw Error(width+' '+msg)}
  const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width,height:900})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(url)
  const main=page.locator('main')
  const lab=main.locator('.field-evidence')
  const buttons=lab.getByRole('button')
  const q=main.locator('.check-question').filter({hasText:'保留所有小数位'})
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
  const inspect=async k=>{
    const expected=rows[k]
    const state=await lab.evaluate(el=>({
      values:[...el.querySelectorAll('samp')].map(n=>n.textContent),
      labels:[...el.querySelectorAll('strong')].map(n=>n.textContent),
      selected:[...el.querySelectorAll('button')].map(n=>n.getAttribute('aria-pressed')),
      message:el.querySelector('p').textContent,
      different:!!el.querySelector('.different'),
      dark:document.documentElement.classList.contains('dark')
    }))
    need(state.dark===(theme==='dark')&&eq(state.selected,rows.map((_,i)=>String(i===k))),'selection')
    need(eq(state.values,[expected.token,expected.usual,expected.exact]),'numbers '+JSON.stringify(state))
    need(eq(state.labels,[expected.passed,expected.equal].map(v=>v?'等于 4':'不等于 4')),'judgments')
    need(state.different===(expected.passed!==expected.equal),'highlight')
    need(state.message.includes(expected.passed?'等待人工复核':'内容被拒绝'),'status')
    states.push({k,...state})
  }
  await inspect(0)
  await buttons.nth(1).press('Space')
  await inspect(1)
  await buttons.nth(2).click()
  await inspect(2)
  await buttons.nth(3).press('Enter')
  await inspect(3)
  await shot(lab,'rounded')
  await buttons.nth(4).click()
  await inspect(4)
  await shot(lab,'next')
  await buttons.nth(5).click()
  await inspect(5)
  await q.locator('summary').press('Enter')
  const answer=await q.innerText()
  need(['5−0.25×4=6','只有一个空格','明天的天气'].every(t=>answer.includes(t)),'answer')
  const block=main.locator('.language-python pre code')
  need((await block.innerText()).trim()===code.trim(),'listing')
  for(let size=16;size<=22;size++){
    const view=await lab.evaluate((el,size)=>{
      document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
      const q=document.querySelector('main details.check-question[open]')
      const boxes=[el,q,...el.querySelectorAll('.raw,samp,dl,dd,button,.choices,p')]
      return {size,font:getComputedStyle(document.querySelector('main p')).fontSize,doc:document.documentElement.scrollWidth,
        overflow:boxes.filter(n=>n.scrollWidth>n.clientWidth+1).map(n=>n.className),
        height:Math.min(...[...el.querySelectorAll('button')].map(n=>n.getBoundingClientRect().height))}
    },size)
    need(view.font===size+'px'&&!view.overflow.length&&view.doc===width&&view.height>=44,'layout '+JSON.stringify(view))
    layouts.push(view)
  }
  await main.getByRole('link',{name:'小数末位的对照',exact:true}).click()
  await page.waitForURL(url+'#decimal-example')
  await main.getByRole('link',{name:'从同一份原文读两次',exact:true}).first().click()
  await page.waitForURL(url+'#decimal-replay')
  const linked=page.url()
  const links=main.getByRole('link',{name:'应用与检索实验包',exact:true})
  need(await links.count()===2&&await links.first().getAttribute('href')===await links.last().getAttribute('href'),'package')
  const [download]=await Promise.all([page.waitForEvent('download'),links.last().click()])
  await download.saveAs(work+'/application-retrieval.zip')
  await buttons.nth(0).click()
  await inspect(0)
  return {width,theme,states,shots,layouts,errors,linked,download:download.suggestedFilename(),browser:await page.evaluate(()=>navigator.userAgent)}
}
