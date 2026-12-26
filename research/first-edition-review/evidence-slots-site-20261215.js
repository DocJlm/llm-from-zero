async page => {
  const {base,work,targets,zipHref,lesson} = __CONFIG__
  const need=(ok,info)=>{if(!ok)throw Error(JSON.stringify(info))}
  const errors=[],runs=[],icons=[]
  const main=page.locator('main')
  const box=page.getByRole('region',{name:'先截取还是先去重',exact:true})
  const icon=new URL('/favicon.ico',base).href
  page.on('console',m=>{
    if (m.type()!=='error' && !/hydration.*mismatch/i.test(m.text()))return
    if (m.location().url===icon && m.text().includes('404')) icons.push(404)
    else errors.push([m.location().url,m.text().slice(0,150)])
  })
  page.on('response',r=>{if(r.status()>=400 && r.url()!==icon)errors.push([r.status(),r.url()])})
  page.on('pageerror',e=>errors.push(e.message.slice(0,150)))
  async function arrive(expected){
    await page.waitForURL(expected,{timeout:20000})
    const anchor=decodeURIComponent(new URL(expected).hash.slice(1))
    await page.waitForFunction(id=>{
      const top=document.getElementById(id)?.getBoundingClientRect().top
      return top>=20 && top<innerHeight-25
    },anchor,{timeout:20000})
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    return Math.round(await page.evaluate(id=>document.getElementById(id).getBoundingClientRect().top,anchor))
  }
  async function choose(target){
    await page.getByRole('button',{name:'搜索教程',exact:true}).click()
    const panel=page.locator('.VPLocalSearchBox')
    await panel.locator('input[type=search]').fill(target.query)
    const expected=new URL(target.top[0],base).href
    await page.waitForFunction(u=>document.querySelector('.VPLocalSearchBox a.result')?.href===u,
      expected,{timeout:20000})
    await panel.locator('a.result').first().click()
    return [target.query,await arrive(expected)]
  }
  for(const width of [320,1440]){
    await page.setViewportSize({width,height:1060})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    await page.goto('about:blank')
    const response=await page.goto(base+'zh-cn/resources/',{waitUntil:'domcontentloaded'})
    need(response.ok(),response.status())
    await page.getByRole('button',{name:'阅读设置',exact:true}).waitFor()
    const trace={width,dark:await page.evaluate(()=>document.documentElement.classList.contains('dark')),
      positions:[],states:[],shots:[]}
    for (const query of targets.slice(3)) trace.positions.push(await choose(query))
    trace.positions.push(await choose(targets[0]))
    const detail=main.locator('details').filter({hasText:'对照限定讲次后取回的三条'})
    await detail.locator('summary').click()
    const text=await detail.innerText()
    need(text.includes('第 10、1、4 页') && text.includes('Figure.delaxes'),text.slice(0,95))
    trace.positions.push(await choose(targets[1]))
    const links=await main.locator('a').evaluateAll(items=>items.map(a=>a.href))
    need(links.includes(new URL(zipHref,base).href),links.filter(s=>s.endsWith('.zip')))
    const pdf=links.filter(s=>decodeURI(s).endsWith('/第三回：布局格式定方圆.pdf'))
    need(pdf.length===1 && pdf[0].includes(lesson),pdf)
    need(!await main.locator('.katex-error').count(),'math')
    trace.pdf=pdf[0]
    trace.positions.push(await choose(targets[2]))
    const heading=main.locator('#third-result')
    const byTitle=targets[2].query==='只换第三名'
    need(await heading.count()===(byTitle?1:0),'heading count')
    const title='只换第三名，能多找到一份依据吗？'
    need((await main.innerText()).split(title).length===2,'one visible title')
    if (byTitle){
      need((await heading.innerText()).includes(title),'heading text')
      const landing='slots-'+width+'-landing.png'
      await page.screenshot({path:work+'/'+landing,animations:'disabled'})
      trace.shots.push(landing)
    }
    const original=box.getByRole('button',{name:'D · 无关记录',exact:true})
    const changed=box.getByRole('button',{name:'B · 另一份依据',exact:true})
    await original.waitFor()
    const settings=page.getByRole('button',{name:'阅读设置',exact:true})
    for (const size of [17,22]){
      if(size===22){
        await settings.click()
        const scale=page.getByRole('slider',{name:/字号/})
        await scale.press('End')
        await settings.click()
      }
      await page.waitForFunction(px=>getComputedStyle(document.querySelector('main .slots')).fontSize===px+'px',size)
      for(const choice of ['D','B','D']){
        const button=choice==='D'?original:changed
        if(trace.states.length)await button.press('Enter')
        need(await button.getAttribute('aria-pressed')==='true',choice)
        const values=await box.locator('.row b').allTextContents()
        const labels=await box.locator('.cards').evaluateAll(groups=>groups.map(el=>[...el.children].map(n=>n.textContent)))
        need(values.join('|')==='找回 2/3|找回 1/2|找回 '+(choice==='B'?'2/2':'1/2'),values)
        need(JSON.stringify(labels)===JSON.stringify([['A','A 的副本'],['A','空位'],['A',choice]]),labels)
        const layout=await box.evaluate(el=>{
          el.scrollIntoView({block:'center',behavior:'instant'})
          return {width:el.clientWidth,excess:document.documentElement.scrollWidth-document.documentElement.clientWidth,
            spill:Math.max(...[el,...el.querySelectorAll('*')].filter(n=>n.clientWidth).map(n=>n.scrollWidth-n.clientWidth))}
        })
        need(layout.spill<=1 && layout.excess<=1,layout)
        trace.states.push({size,choice,values,labels,layout})
        if(choice==='B'){
          const shot='slots-'+width+'-'+size+'.png'
          await box.screenshot({path:work+'/'+shot,animations:'disabled'})
          trace.shots.push(shot)
        }
      }
    }
    await settings.click()
    await page.getByRole('button',{name:'恢复默认',exact:true}).click()
    await page.keyboard.press('Escape')
    runs.push(trace)
  }
  return {runs,errors,icons}
}
