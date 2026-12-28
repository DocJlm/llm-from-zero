async page=>{
  const {base,folder,expected}=__CONFIG__
  const ctx=await page.context().browser().newContext({viewport:{width:320,height:1400},hasTouch:true,reducedMotion:'reduce',locale:'zh-CN'})
  const errors=[],screens=[],widths=[320,1280],shapes=[],groups=[],repos=[],proof=[],panels=[],headings=[]
  const check=(x,info)=>{if(!x)throw Error(JSON.stringify(info))}

  try{
    const p=await ctx.newPage()
    p.setDefaultTimeout(15000)
    p.on('pageerror',err=>errors.push(err.message.slice(0,150)))
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,180))})
    p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
    p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('external')})
    const go=async (slug,selector)=>{
      await p.goto(base+'zh-cn/'+slug,{waitUntil:'networkidle'})
      const target=p.locator('main '+selector)
      await target.waitFor()
      await p.evaluate(()=>document.fonts.ready)
      check(!await p.locator('main .katex-error').count(),slug)
      return target
    }
    const shape=async (locator,width,id,font=17,dark=false)=>{
      await p.setViewportSize({width,height:1400})
      await p.evaluate(([font,dark])=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',font+'px')
        document.documentElement.classList.toggle('dark',dark)
      },[font,dark])
      await p.evaluate(async()=>{await document.fonts.ready;await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))})
      const observed=await locator.evaluate(el=>{
        const focus=[...el.querySelectorAll('button,select,input[type=range]')]
        const boxes=[...el.querySelectorAll('label,div,dt,dd,button,select,input[type=range],table,td,summary')]
        return {left:el.getBoundingClientRect().left,right:el.getBoundingClientRect().right,
          overflow:document.documentElement.scrollWidth-innerWidth,font:parseFloat(getComputedStyle(el).fontSize),
          controls:focus.map(n=>[n.tagName,n.getBoundingClientRect().height]),
          scroll:boxes.filter(n=>n.clientWidth&&n.scrollWidth>n.clientWidth+1).map(n=>[n.tagName,n.className,n.clientWidth,n.scrollWidth])}
      })
      const row={width,id,font,dark,observed}
      check(observed.left>=0&&observed.right<=width+1&&observed.overflow<=1&&!observed.scroll.length,row)
      check(Math.abs(observed.font-font)<.1&&observed.controls.every(([,h])=>h>=44),row)
      shapes.push(row)
    }
    const photo=async (loc,name)=>{
      const file=name+'.png'
      await loc.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
      await loc.screenshot({path:folder+'/'+file,animations:'disabled'})
      screens.push(file)
    }
    const activate=async (ctl,width)=>{
      await ctl.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
      if(width===320)await ctl.tap()
      else {
        await ctl.focus()
        await ctl.press('Enter')
        check(await ctl.evaluate(el=>document.activeElement===el),'lost focus')
      }
    }
    const sizeTest=async(loc,id,shot)=>{
      for(const width of [320,390,768,1280])for(const font of [17,22]){
        await shape(loc,width,id,font,[320,768].includes(width))
        if(width===320&&font===22||width===1280&&font===17)await photo(shot,id+'-'+width)
      }
    }
    const repo=await go('papers/devstral-agents','.repair-weights')
    const choose=repo.locator('select')
    const summary=repo.locator('summary')
    await activate(summary,320)
    check(await repo.locator('details').evaluate(el=>el.open),'repo details')
    const fraction=x=>{const [a,b=1]=x.split('/').map(Number);return a/b}
    check(await choose.locator('option').count()===13,'choices')
    const checkRepo=async key=>{
      const expectedRow=expected.repos[key]
      const observed=await repo.evaluate(el=>({
        rates:[...el.querySelectorAll('dd')].map(e=>e.textContent.trim()),
        leads:[...el.querySelectorAll('.metric span')].map(e=>e.textContent),
        n:el.querySelector('.totals').textContent,items:[...el.querySelectorAll('li strong')].map(e=>e.textContent)
      }))
      const values=[...expectedRow.byIssue,...expectedRow.byRepo].map(fraction)
      check(JSON.stringify(observed.rates)===JSON.stringify(values.map(x=>(100*x).toFixed(3)+'%')),[observed,key,values])
      check(observed.n.includes(expectedRow.n+' 道题')&&observed.items.length===(key==='all'?12:11)&&!observed.items.includes(key),[key,observed])
      for(let i=0;i<2;i++){
        const diff=100*(values[2*i]-values[2*i+1])
        check(observed.leads[i]===(diff>0?'大版':'小版')+'领先 '+Math.abs(diff).toFixed(3)+' 个百分点',[key,observed,diff])
      }
      return observed.rates
    }
    for(const width of widths){
      await p.setViewportSize({width,height:1400})
      for(const key of Object.keys(expected.repos)){
        await choose.selectOption(key==='all'?'':key)
        repos.push([width,key,await checkRepo(key)])
      }
      await activate(repo.locator('button').first(),width)
      await checkRepo('mwaskom/seaborn')
      await activate(repo.locator('button').last(),width)
      await checkRepo('all')
    }
    await activate(repo.locator('button').first(),1280)
    await sizeTest(repo,'repos',repo.locator('.pair'))
    await activate(summary,1280)
    check(!await repo.locator('details').evaluate(el=>el.open),'closing repo')
    const gallery=await go('labs/gallery-labels','.gallery-lab')
    const controls=gallery.locator('select')
    const cards=gallery.locator('.gallery-groups')
    await activate(cards.locator('summary'),1280)
    const score=([a,b])=>a+' / '+b+(b?' ≈ '+(a/b).toFixed(3):'（未定义）')
    const checkGallery=async values=>{
      const observed=await cards.locator('.cabinets span, .merged').allTextContents()
      check(observed.length===3&&values.every((x,i)=>observed[i].includes(score(x))),[observed,values])
      check((await gallery.locator('.gallery-results').innerText()).includes(score(values[2])),values)
      return observed
    }
    for(const width of widths){
      await p.setViewportSize({width,height:1400})
      for(const [q,t,b,values] of expected.groups){
        await controls.nth(0).selectOption(q)
        await controls.nth(1).selectOption(String(t))
        await controls.nth(2).selectOption({index:Number(b)})
        groups.push([width,q,t,b,await checkGallery(values)])
      }
      for(const [i,t] of [0.25,0.5].entries()){
        await activate(cards.locator('button').nth(i),width)
        await checkGallery(expected.groups.find(row=>row[0]==='made'&&row[1]===t&&row[2])[3])
      }
    }
    await sizeTest(gallery,'cabinets',cards)
    await activate(cards.locator('summary'),1280)
    check(!await cards.evaluate(el=>el.open),'closing cabinets')
    const phi=await go('papers/phi-textbooks','.pairing')
    await sizeTest(phi,'pairing',phi.locator('.choices'))
    const ticket=await go('labs/proof-contract','.proof-lab')
    const verdict={accepted:'通过核验',rejected:'核验拒绝',compile_error:'编译失败'}
    for(const width of widths){
      await p.setViewportSize({width,height:1400})
      for(const row of expected.proof){
        await ticket.locator('select').selectOption(row.candidate)
        if(row.candidate==='Counterexample')await ticket.locator('input').setChecked(row.allow_negation)
        const text=await ticket.locator('output').innerText()
        const message=row.verifier_exit===null?'核验器未运行':'核验退出码 '+row.verifier_exit
        check(text.includes(verdict[row.verdict])&&text.includes(message)&&text.includes('编译退出码 '+row.compile_exit),[text,row])
        const log=ticket.locator('details').last()
        await activate(log.locator('summary'),width)
        check((await log.locator('code').innerText()).includes(row.confirmed_output_fragment),row)
        await activate(log.locator('summary'),width)
        proof.push([width,row.candidate,row.allow_negation,row.verdict])
      }
    }
    for(const [slug,id] of Object.entries(expected.anchors)){
      const h=await go(slug,'#'+id)
      headings.push([slug,id,(await h.innerText()).trim()])
      if(['labs/graph-paths','papers/phi-speech-inputs'].includes(slug))continue
      const questions=p.locator(slug==='papers/maxproof'?'main .vp-doc details:not(section details) > summary':'main .vp-doc details.check-question > summary')
      const n=await questions.count()
      check(n===(slug==='papers/maxproof'?6:3),[slug,n])
      for(let i=0;i<n;i++){
        const summary=questions.nth(i)
        const measure=()=>summary.evaluate(el=>{
          const d=el.parentElement
          const body=d.cloneNode(true)
          body.querySelector('summary').remove()
          return [d.open,body.textContent.trim().length,document.documentElement.scrollWidth-innerWidth]
        })
        await activate(summary,1280)
        const [opened,len,spill]=await measure()
        check(opened&&len>0&&spill<=1,[slug,i,opened,len,spill])
        await activate(summary,1280)
        check(!(await measure())[0],[slug,i])
        panels.push([slug,i,len])
      }
    }
    return {shapes,errors,groups,repos,proof,panels,headings,screens}
  } finally { await ctx.close() }
}
