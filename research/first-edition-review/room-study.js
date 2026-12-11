async page=>{
  const config=__CONFIG__
  const {base,work}=config
  const pages=["labs/controlled-comparisons","labs/failure-evidence","labs/research-records"]
  const targets=[[["两段和四段各答对一题，能把两题直接抵消吗？","Q03"],["为什么增加两段后，主对比为正，答对的题却没有变多？","−6/12"],["把每张表的权重设成相同，Q01 和 Q12 谁更重？","1/18"]],[["为什么 7/6 没有违反正确率最多为 1 的限制？","两个差"],["Q05-11 的半截回答写过 481，可以补给它一分吗？","达到上限"],["把 X1 的七次触顶都改作答对，主对比会移动多少？","四个系数"]],[["记录里有 72 条响应，为什么整轮仍标成未通过？","54"],["两份评分一样，能写成两位审阅人投了相同的票吗？","同一个函数"],["四个线程跑了约七十秒，能登记 280 个 CPU 核秒吗？","线程数"]]]
  const probes=[["两格都答对一题","labs/controlled-comparisons#room-switch"],["把十一处触顶当作未知","labs/failure-evidence#room-limits"],["七十秒里已经算过哪些时间","labs/research-records#room-time"]]
  const errors=[],questions=[],links=[],hits=[],downloads=[],layouts=[],states=[]
  const main=page.locator("main .vp-doc")
  const check=(ok,m)=>{if(!ok)throw Error(JSON.stringify(m))}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  async function visit(slug){
    await page.goto(base+slug)
    await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__))
  }
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    for(const [i,slug] of pages.entries()){
      await visit(slug)
      const anchors=main.locator('a[href$=".zip"]')
      const hrefs=await anchors.evaluateAll(nodes=>nodes.map(n=>[n.innerText.trim(),new URL(n.href).pathname]))
      check(hrefs.length===(i===0?3:4) && hrefs.at(-1)[1].endsWith('/room-study/room-study.zip'),[slug,hrefs])
      check(new Set(hrefs.map(item=>item[1])).size===3,[slug,hrefs])
      if(i>0)check(hrefs[2][1]===hrefs[i-1][1],[slug,hrefs])
      const section=main.locator('.room-study')
      const select=section.locator('select')
      const inspect=async (loc,expected)=>{
        const got=(await loc.innerText()).replace(/\s+/g,' ')
        for(const value of expected)check(got.includes(value),[got,value])
      }
      const record=[]
      if(i===0){
        for(const [question,k,code,first,full,snippet] of [
          [0,3,'11',1,0,'314'],[0,2,'01',0,0,'1 2'],[2,2,'01',1,0,'260'],[2,3,'11',0,0,'1 2 6'],
          [4,3,'11',0,0,'481'],[10,3,'11',0,0,'539'],[11,4,'X0',1,1,'156'],[11,5,'X1',0,0,'539'],
          [3,1,'10',0,0,'384'],[3,0,'00',1,1,'512'],[0,3,'11',1,0,'314']]){
          await select.selectOption(String(question))
          await section.locator('button').nth(k).press("Enter")
          await inspect(section.locator('button[aria-pressed="true"]'),[code])
          await inspect(section.locator('.score'),['首行 '+first+' 分','整份 '+full+' 分'])
          await inspect(section.locator('.raw'),[snippet])
          if(question===4)await inspect(section,['达到上限'])
          if(k>=4)await inspect(section.locator('.source'),['Z校区'])
          record.push([question+1,code,first,full])
        }
      }else if(i===1){
        for(const [a,b] of [[3,0],[0,8],[1,4]]){
          await select.nth(0).selectOption(String(a))
          await select.nth(1).selectOption(String(b))
          await inspect(section.locator('.formula strong'),['= '+(6+b-a)+'/12'])
          check((await section.locator('.ticks .on').count())===6+b-a,[a,b])
          record.push([a,b,6+b-a])
        }
        await section.locator('button').press("Space")
        await inspect(section.locator('.formula strong'),['= 6/12'])
      }else{
        for(const [phase,exp] of [['development',['12.552','0.818','11.621','0.113']],['confirmation',['70.473','0.824','69.300','0.350']]]){
          await select.selectOption(phase)
          await inspect(section,exp)
          record.push(phase)
        }
      }
      const fit=await section.evaluate(el=>{
        const result=[]
        for(const n of [16,19,22]){
          const root=document.documentElement
          root.style.setProperty('--ev-doc-font-size',n+'px')
          for(const x of [el,...el.querySelectorAll('label,button,.raw,.formula,.source,.line')]){
            if(x.scrollWidth>x.clientWidth+1) result.push([n,x.tagName,x.scrollWidth,x.clientWidth])
          }
          root.style.removeProperty('--ev-doc-font-size')
        }
        return result
      })
      check(!fit.length,[slug,width,fit])
      states.push([slug,width,record])
      await page.setViewportSize({width,height:1800})
      await section.evaluate(e=>window.scrollBy({top:e.getBoundingClientRect().top-130,behavior:'instant'}))
      await section.screenshot({path:work+'/'+i+'-'+width+'.png'})
      await page.setViewportSize({width,height:900})
      links.push([slug,width,hrefs])
      if(width===390){
        for(const [j,[label,href]] of hrefs.entries()){
          if(downloads.includes(href.split('/').pop()))continue
          const [file]=await Promise.all([page.waitForEvent("download"),anchors.nth(j).click()])
          const name=href.split('/').pop()
          check(!await file.failure()&&file.suggestedFilename()===name,[label,href])
          await file.saveAs(work+'/'+name)
          downloads.push(name)
        }
      }
      const cards=main.locator('details.check-question')
      check((await cards.count())===targets[i].length,slug)
      for(const [j,[title,answer]] of targets[i].entries()){
        const box=cards.nth(j),button=box.locator('summary')
        check((await button.innerText()).trim().includes(title),[slug,title])
        await button.press('Enter')
        const visible=await box.evaluate(e=>[e.open,e.innerText])
        check(visible[0]&&visible[1].includes(answer),[title,answer,visible[1]])
        const bad=await box.evaluate((e,width)=>{
          const out=[]
          const root=document.documentElement
          for(const size of [16,19,22]){
            root.style.setProperty('--ev-doc-font-size',size+'px')
            if(root.scrollWidth!==width||e.scrollWidth>e.clientWidth+1)out.push([size,root.scrollWidth,e.scrollWidth,e.clientWidth])
          }
          root.style.removeProperty('--ev-doc-font-size')
          return out
        },width)
        check(!bad.length,[slug,width,title,bad])
        layouts.push([slug,width,j])
        await button.press("Space")
        check(!await box.evaluate(e=>e.open),title)
        questions.push([width,title])
      }
    }
    for(const [query,destination] of probes){
      await visit('')
      await page.getByRole('button',{name:'搜索教程'}).click()
      const search=page.locator('.VPLocalSearchBox')
      await search.locator('input[type=search]').fill(query)
      const result=search.locator('a.result').first()
      await result.focus()
      await result.press('Enter')
      await page.waitForURL(base+destination)
      await main.locator('#'+destination.split('#')[1]).waitFor()
      hits.push([width,query,destination])
    }
  }
  check(!errors.length,errors)
  return {errors,questions,links,hits,downloads,layouts,states}
}
