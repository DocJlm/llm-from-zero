async page=>{
  const {base,slugs}=__CONFIG__
  const visits=[],errors=[],states=[],links=[]
  const check=(ok,msg)=>{if(!ok)throw Error(JSON.stringify(msg).slice(0,420))}
  for (const width of [320,1280]){
    const touch=width===320
    const ctx=await page.context().browser().newContext({viewport:{width,height:touch?780:920},
      hasTouch:touch,reducedMotion:'reduce',locale:'zh-CN'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(8000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
      p.on('response',r=>{if (r.status()>=400)errors.push([r.status(),r.url().slice(base.length)])})
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,140))})
      const press=async el=>{
        await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        if(touch)await el.tap()
        else await el.press('Enter')
      }
      const hit=(box,name)=>press(box.getByRole('button',{name,exact:true}))
      const main=p.locator('main')
      for(const [key,slug] of Object.entries(slugs)){
        const id=Number(key)
        check((await p.goto(base+slug,{waitUntil:'networkidle'})).ok(),slug)
        await p.evaluate(()=>document.fonts.ready)
        const selectors={201:'两次都读成功',202:'逐个找解释器',203:'第三次也填',204:'怎样用一个名字',205:'对照三次结果',206:'只想看值得',207:'参考解答',208:'断网还能',209:'对照原文件',210:'两个页面都留下'}
        if (selectors[id]){
          const control=main.locator('summary').filter({hasText:selectors[id]}).first()
          await press(control)
          check(await control.evaluate(n=>n.parentElement.open),id)
        }
        if(id===209)await press(main.locator('summary').filter({hasText:'依次应该得到'}))
        for(const px of [17,22]){
          await p.evaluate(n=>{document.documentElement.style.setProperty('--ev-doc-font-size',n+'px')
            document.documentElement.classList.toggle('dark',n===22)},px)
          if (id===203){
            const box=main.locator('.reverse-records')
            await hit(box,'把零分放在最前')
            await hit(box,'停在 0 之前')
            for(let n=0;n<3;n++)await hit(box,'下一步')
            const values=await box.locator('.numbers b').allTextContents()
            check(values.join('|')==='3 / 4|24',values)
            states.push([width,px,id,...values])
          }
          if (id===208){
            const box=main.locator('.git-versions')
            await hit(box,'回到难题')
            await hit(box,'提交暂存内容')
            const version=await box.locator('.copies b').allTextContents()
            check(version.join(' ')==='12 12 10',version)
            states.push([width,px,id,...version])
          }
          if(id===210){
            const box=main.locator('.cell-lab')
            for(const [path,value] of [['ABBC','8.5'],['ACBC','8.0']]){
              await hit(box,path)
              const counters=await box.locator('.cell-count').allTextContents()
              const score=await box.locator('.cell-row').last().locator('.cell-output b').innerText()
              check(counters.join('')==='[1][3][4]'&&score===value,[path,counters,score])
              states.push([width,px,id,path,score])
            }
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const response=await ctx.request.get(url)
          check(response.ok(),url)
          links.push([width,id,url.slice(base.length),(await response.body()).length])
        }
      }
      for(const [a,b,anchor] of [[202,201,'two-notes'],[210,209,'audit-directory'],[4,209,'audit-directory'],[210,202,'把项目需要的包放在自己的环境里']]){
        await p.goto(base+slugs[a],{waitUntil:'networkidle'})
        const selector=main.locator('a').filter({hasText:a===202?'两份笔记的练习':a===4?'命令行与配置':b===209?'共用包':'创建虚拟环境'}).first()
        await press(selector)
        await p.locator('main [id="'+anchor+'"]').waitFor()
        check(decodeURIComponent(p.url())===base+slugs[b]+'#'+anchor,[p.url(),a,b])
        links.push([width,a,b,anchor])
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,links,states}
}
