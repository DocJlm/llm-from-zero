async page=>{
  const {base,folder,expected}=__CONFIG__
  const ctx=await page.context().browser().newContext({viewport:{width:320,height:1400},hasTouch:true,reducedMotion:'reduce',locale:'zh-CN'})
  const errors=[],screens=[],widths=[320,1280],shapes=[],edge=[],totals=[]
  const check=(x,info)=>{if(!x)throw Error(JSON.stringify(info))}
  let pairings=0,labCases=0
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
      check(Math.abs(observed.font-font)<.1,row)
      shapes.push(row)
    }
    const photo=async (loc,name)=>{
      const file=name+'.png'
      await loc.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
      await loc.screenshot({path:folder+'/'+file,animations:'disabled'})
      screens.push(file)
    }
    const root=await go('papers/phi-textbooks','.pairing')
    const total=async()=>Number((await root.locator('.answer strong').textContent()).match(/\d+/)[0])
    for(const width of [320,390,768,1280]) for(const font of [17,22]){
      await shape(root,width,'phi',font,[390,768].includes(width))
      if(width===320&&font===22||width===390&&font===17||width===1280&&font===17)await photo(root,'pair-'+width)
    }
    for(const width of widths){
      await p.setViewportSize({width,height:1400})
      const max=root.getByRole('button',{name:'最多翻转'}),min=root.getByRole('button',{name:'最少翻转'})
      if(width===320)await max.tap()
      else await max.click()
      check(await total()===86,'max')
      const first=root.getByRole('slider',{name:'有近邻组两次都对的题数'})
      await first.press('ArrowRight')
      check(await total()===84,'key')
      await min.click()
      check(await total()===10,'min')
      await first.press('ArrowLeft')
      check(await total()===12,'key')
      edge.push([width,86,84,10,12])
      await min.click()
    }
    for(const [i,r] of expected.phi.entries()){
      await root.locator('select').selectOption({index:i})
      check(await total()===r.range[0],['reset',i,await total(),r.range])
      const counts=await root.evaluate(async(el,params)=>{
        const groups=[...el.querySelectorAll('.group')]
        const handles=groups.map(g=>g.querySelector('input'))
        const fire=(h,x)=>{h.value=String(x);h.dispatchEvent(new Event('input',{bubbles:true}))}
        const bounds=handles.map(h=>[Number(h.min),Number(h.max)])
        const values=new Set()
        let count=0
        for(let x=bounds[0][0];x<=bounds[0][1];x++){
          fire(handles[0],x)
          for(let y=bounds[1][0];y<=bounds[1][1];y++){
            fire(handles[1],y)
            await Promise.resolve()
            let changed=0
            for(const [j,g] of groups.entries()){
              const [b,lost,gained,neither]=[...g.querySelectorAll('dd')].map(v=>Number(v.textContent))
              const st=params.groups[j]
              if(b!==[x,y][j]||b+lost!==st.original||b+gained!==st.retrained||
                b+lost+gained+neither!==st.n||Math.min(b,lost,gained,neither)<0)throw Error('pair table')
              changed+=lost+gained
            }
            if(parseInt(el.querySelector('.answer strong').textContent)!==changed)throw Error('total')
            values.add(changed)
            count++
          }
        }
        return {bounds,count,range:[Math.min(...values),Math.max(...values)],distinct:values.size}
      },r)
      check(counts.count===r.pairs&&counts.distinct===r.distinct&&String(counts.range)===String(r.range),counts)
      totals.push(counts)
      pairings+=counts.count
    }
    await root.getByRole('button',{name:'最多翻转'}).click()
    await root.locator('select').selectOption({index:0})
    check(await total()===10,'switch from a non-default overlap')
    const link=p.locator('main a[href$="/labs/catalog-neighbors#which-cards"]')
    await link.click()
    await p.locator('main #which-cards').waitFor()
    check(p.url().endsWith('/labs/catalog-neighbors#which-cards'),p.url())
    await p.locator('main a[href$="/papers/phi-textbooks#paired-passes"]').click()
    await p.locator('main #paired-passes').waitFor()
    check(p.url().endsWith('/papers/phi-textbooks#paired-passes'),p.url())
    for(const [key,slug,selector] of [
      ['cards','catalog-neighbors','.neighbors-lab'],['mixture','label-mixture','.mixture-lab'],['prune','label-channel-pruning','.prune-lab']]){
      const target=await go('labs/'+slug,selector)
      await target.evaluate(el=>el.querySelectorAll('details').forEach(t=>t.open=true))
      for(const width of widths){
        await shape(target,width,key,17,width===1280)
        const count=await target.evaluate(async (el,{key,cases})=>{
          const controls=[...el.querySelectorAll('select')]
          const clean=s=>s.replace(/\s+/g,'')
          const read=s=>clean(el.querySelector(s).textContent)
          const compare=(x,y)=>{if(JSON.stringify(x)!==JSON.stringify(y))throw Error(JSON.stringify([key,x,y]))}
          const change=(i,val)=>{
            const sel=controls[i]
            sel.value=String(val)
            if(sel.value!==String(val))throw Error('missing option '+val)
            sel.dispatchEvent(new Event('change',{bubbles:true}))
          }
          let n=0
          for(const row of cases){
            row[0].forEach((val,j)=>change(j,val))
            if(key==='prune'){
              const checkbox=el.querySelector('input[type=checkbox]')
              if(checkbox.checked!==row[1])checkbox.click()
            }
            await Promise.resolve()
            if(key==='cards'){
              compare([...el.querySelectorAll('.neighbor-answer p')].map(p=>clean(p.textContent).split('→').pop()),row[1])
              compare([...el.querySelectorAll('tbody td')].map(t=>t.textContent.trim()),row[2])
              compare(read('.neighbor-removed').split('：').pop(),row[3])
              compare(read('.neighbor-near').split('：').pop(),row[4])
              compare([...el.querySelectorAll('.neighbor-list small')].length,9)
            }
            if(key==='mixture'){
              compare(read('.mixture-rank'),row[1])
              compare([...el.querySelectorAll('.mixture-loss td')].map(t=>t.textContent.trim()),row[2])
              compare([...el.querySelectorAll('.mixture-probs p')].map(t=>clean(t.textContent).split('：')[1]),row[3])
            }
            if(key==='prune'){
              compare(read('.prune-selection'),row[2])
              compare([...el.querySelectorAll('.prune-loss dd')].map(t=>t.textContent.trim()),row[3])
              compare([...el.querySelectorAll('.prune-prob td')].map(t=>t.textContent.trim()),row[4])
              compare([...el.querySelectorAll('.prune-up li,.prune-down li')].map(t=>clean(t.textContent)),row[5])
            }
            n++
          }
          return n
        },{key,cases:expected[key]})
        check(count===expected[key].length,key)
        labCases+=count
        if(width===320)await photo(target,'pair-'+key)
      }
    }
    return {errors,pairings,labCases,widths,edge,totals,screens,shapes}
  } finally { await ctx.close() }
}
