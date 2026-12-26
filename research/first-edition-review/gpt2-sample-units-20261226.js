async page=>{
  const {base,target,term,out}=__CONFIG__,errors=[],results=[]
  const must=(a,k)=>{ if(!a)throw Error(JSON.stringify(k)) }
  for(const width of [320,390,1440]){
    const browser=page.context().browser()
    const context=await browser.newContext({viewport:{width,height:960},colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    try{
      const p=await context.newPage()
      p.on('pageerror',e=>errors.push(e.message.slice(0,120)))
      p.on('console',e=>{if(e.type()==='error'||/hydration.*mismatch/i.test(e.text()))errors.push(e.text().slice(0,120))})
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(0,140)])})
      await p.goto(base+'zh-cn/resources/',{waitUntil:'domcontentloaded'})
      const settings=p.getByRole('button',{name:'阅读设置',exact:true})
      await settings.waitFor()
      await p.getByRole('button',{name:'搜索教程',exact:true}).click()
      const search=p.locator('.VPLocalSearchBox')
      await search.locator('input[type=search]').fill(term)
      const url=new URL(target,base).href
      await p.waitForFunction(link=>document.querySelector('.VPLocalSearchBox a.result')?.href===link,url,{timeout:25000})
      await search.locator('a.result').first().click()
      await p.waitForURL(url)
      const main=p.locator('main'),section=main.locator('#sample-unit')
      await section.waitFor()
      await p.waitForFunction(()=>{
        const a=document.querySelector('#sample-unit')?.getBoundingClientRect()
        return a?.top>=12&&a.top<innerHeight-15
      })
      const question=main.locator('details').filter({hasText:'494 大于 488'})
      const summary=question.locator('summary')
      const table=main.locator('table').filter({hasText:'不同的续写正文'})
      must(await table.count()===1,'no table')
      const rows=await table.locator('tbody tr').evaluateAll(items=>items.map(row=>Array.from(row.cells,x=>x.textContent.trim())))
      must(JSON.stringify(rows)===JSON.stringify([['默认','488'],['温度 0.7','492'],['前 40 个','494']]),rows)
      must((await main.innerText()).includes('500 条续写、125 个不同的开头'),'shared sample counts')
      must(await main.locator('.katex-error').count()===0,'math')
      const math=await main.locator('annotation').allTextContents()
      must(math.some(m=>m.includes('500-3')&&m.includes('=488')),'formula')
      for(const size of [17,22]){
        if(size===22){
          await settings.click()
          await p.getByRole('slider',{name:/字号/}).press('End')
          await settings.click()
        }
        await p.waitForFunction(n=>getComputedStyle(document.querySelector('.vp-doc p')).fontSize===n+'px',size)
        await p.evaluate(()=>document.fonts.ready.then(()=>true))
        await summary.press('Enter')
        must(await question.evaluate(e=>e.open),'closed answer')
        must((await question.innerText()).includes('0 个'),'missing answer')
        await table.evaluate(t=>t.scrollIntoView({block:'center',behavior:'instant'}))
        await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true)))))
        const data=await table.evaluate(t=>{
          const bounds=t.getBoundingClientRect()
          const top=Math.round(document.querySelector('#sample-unit').getBoundingClientRect().height)
          const numerics=Array.from(t.querySelectorAll('tbody tr td:not(:first-child)'),e=>{
            const range=document.createRange()
            range.selectNodeContents(e)
            return new Set([...range.getClientRects()].map(r=>Math.round(r.top))).size
          })
          const all=[t,...t.querySelectorAll('th,td')]
          const excess=Math.max(...all.map(x=>x.scrollWidth-x.clientWidth))
          const visible=all.slice(1).every(cell=>{
            const r=cell.getBoundingClientRect()
            return r.left>=-1&&r.right<=innerWidth+1&&r.top>=0&&r.bottom<=innerHeight&&
              cell.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))
          })
          return {width:Math.round(bounds.width),height:Math.ceil(bounds.height),top,
                  visible,excess,numerics,page:document.documentElement.scrollWidth-document.documentElement.clientWidth}
        })
        must(data.page<=1&&data.excess<=1&&data.visible&&data.numerics.length===3&&Math.max(...data.numerics)===1,[width,size,data])
        const file='counts-'+width+'-'+size+'.png'
        await table.scrollIntoViewIfNeeded()
        await table.screenshot({path:out+'/'+file,animations:'disabled'})
        await summary.press('Space')
        must(!await question.evaluate(e=>e.open),'answer left open')
        results.push({width,size,data,file})
      }
    }finally{await context.close()}
  }
  return {results,errors}
}
