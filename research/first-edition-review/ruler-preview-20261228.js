async page=>{
  const {base,folder,rows}=__CONFIG__
  const ctx=await page.context().browser().newContext({viewport:{width:320,height:1280},hasTouch:true,reducedMotion:'reduce',locale:'zh-CN'})
  const check=(x,info)=>{if(!x)throw Error(JSON.stringify(info))}
  const errors=[],cases=[],sizes=[],screens=[]
  try{
    const p=await ctx.newPage()
    p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,140)+' '+m.location().url.split('/').at(-1))})
    p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
    p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('external')})
    await p.goto(base+'#length-weights',{waitUntil:'networkidle'})
    const box=p.locator('main .ruler-averages')
    await box.waitFor()
    await p.evaluate(()=>document.fonts.ready)
    check(!await p.locator('.katex-error').count(),'formula')
    const buttons=box.locator('button')
    const inputs=box.locator('input')
    const read=async(width,w)=>{
      const actual=await box.evaluate(el=>({
        values:[...el.querySelectorAll('input')].map(x=>Number(x.value)),
        readings:[...el.querySelectorAll('.numbers b')].map(x=>x.innerText),
        marked:[...el.querySelectorAll('[aria-pressed=true]')].map(x=>x.innerText),
        label:el.querySelector('[role=status]').innerText
      }))
      const n=w.reduce((a,b)=>a+b,0)
      const expected=n?rows.map(r=>Math.floor(.5+w.reduce((s,a,i)=>s+a*r.values[i],0)/n)/10):[]
      const hits=expected.filter((x,i)=>x*10===rows[i].printed).length
      check(JSON.stringify(actual.values)===JSON.stringify(w),actual)
      check(expected.length===actual.readings.length&&expected.every((x,i)=>x.toFixed(1)===actual.readings[i]),[actual,w])
      check(n?actual.label.includes(hits+' / 4'):actual.label.includes('无法计算'),actual)
      cases.push({width,...actual})
    }
    const choose=async (i,width)=>{
      const b=buttons.nth(i)
      await b.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center'}))
      if(width===320)await b.tap()
      else {
        await b.focus()
        await b.press('Enter')
        check(await b.evaluate(el=>el===document.activeElement),'focus')
      }
      check(await b.getAttribute('aria-pressed')==='true',i)
    }
    for(const width of [320,390,768,1280])for(const font of [17,22]){
      await p.setViewportSize({width,height:1280})
      await p.evaluate(async f=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',f+'px')
        document.documentElement.classList.toggle('dark',f===22)
        await document.fonts.ready
        await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))
      },font)
      await choose(2,width)
      const metrics=await box.evaluate(el=>{
        const w=el.getBoundingClientRect()
        return {left:w.left,right:w.right,font:parseFloat(getComputedStyle(el).fontSize),
          spill:document.documentElement.scrollWidth-innerWidth,
          inside:[el,...el.querySelectorAll('div,span,li,label,button')].filter(x=>x.clientWidth&&x.scrollWidth>x.clientWidth+1).map(x=>[x.tagName,x.className,x.clientWidth,x.scrollWidth]),
          controls:[...el.querySelectorAll('input,button')].map(x=>[x.tagName,x.getBoundingClientRect().height])}
      })
      check(metrics.left>=0&&metrics.right<=width+1&&metrics.spill<=1&&!metrics.inside.length&&
        Math.abs(metrics.font-font)<.1&&metrics.controls.length===7&&metrics.controls.every(x=>x[1]>=44),[width,font,metrics])
      sizes.push({width,font,...metrics})
      if(width===320&&font===22||width===1280&&font===17){
        const name='ruler-'+width+'.png'
        await box.screenshot({path:folder+'/'+name,animations:'disabled'})
        screens.push(name)
      }
    }
    for(const width of [320,1280]){
      await p.setViewportSize({width,height:1280})
      for(const [i,w] of [[10,10,10,10],[13,12,8,7],[17,10,4,9]].entries()){
        await choose(i,width)
        await read(width,w)
      }
      await inputs.first().press('ArrowRight')
      await read(width,[18,10,4,9])
      for(let i=0;i<4;i++)await inputs.nth(i).press('Home')
      await read(width,[0,0,0,0])
      for(let i=0;i<4;i++){
        await inputs.nth(i).press('End')
        await read(width,[0,0,0,0].map((n,j)=>i===j?24:0))
        await inputs.nth(i).press('Home')
      }
      const range=inputs.first()
      await range.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center'}))
      const r=await range.boundingBox()
      await p.mouse.move(r.x+6,r.y+r.height/2)
      await p.mouse.down()
      await p.mouse.move(r.x+r.width*.65,r.y+r.height/2,{steps:8})
      await p.mouse.up()
      const first=Number(await range.inputValue())
      check(first>1&&first<24,[width,first])
      await read(width,[first,0,0,0])
      await choose(0,width)
      await read(width,[10,10,10,10])
    }
    return {errors,sizes,cases,screens}
  }finally{await ctx.close()}
}
