async page=>{
  const {base,folder}=__CONFIG__
  const ctx=await page.context().browser().newContext({viewport:{width:320,height:1350},hasTouch:true,locale:'zh-CN',reducedMotion:'reduce'})
  const errors=[],cases=[],sizes=[],pictures=[]
  const check=(pass,why)=>{if(!pass)throw Error(JSON.stringify(why))}
  try{
    const p=await ctx.newPage()
    p.on('pageerror',x=>errors.push(x.message.slice(0,150)))
    p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
    p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('external')})
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,130))})
    await p.goto(base+'#two-pools',{waitUntil:'networkidle'})
    const b=p.locator('main .glmv-lab')
    await b.waitFor()
    const saved=b.locator('.gv-sheets button'), fields=b.locator('select')
    const expected=b.locator('[data-value=expected]'), balanced=b.locator('[data-value=balanced]')
    const amount=b.locator('input')
    const use=async (button,width)=>{
      await button.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
      if(width===320||width===390)await button.tap()
      else await button.press('Enter')
    }
    const read=async()=>b.evaluate(el=>({
      settings:[...el.querySelectorAll('select,input')].map(n=>n.value),
      selected:[...el.querySelectorAll('[aria-pressed=true]')].map(n=>n.innerText),
      counts:[...el.querySelectorAll('[data-value=expected],[data-value=balanced]')].map(n=>n.innerText),
      histogram:[...el.querySelectorAll('.gv-bin span')].map(n=>n.innerText)
    }))
    for(const width of [320,390,768,1280])for(const font of [17,22]){
      await p.setViewportSize({width,height:1350})
      await p.evaluate(async f=>{
        document.documentElement.classList.toggle('dark',f===22)
        document.documentElement.style.setProperty('--ev-doc-font-size',f+'px')
        await document.fonts.ready
        await new Promise(res=>requestAnimationFrame(()=>requestAnimationFrame(res)))
      },font)
      await amount.fill('129')
      check(await b.getByRole('alert').isVisible()&&await expected.count()===0,'invalid')
      for(const [j,pValue,name,x,y] of [[0,.5,'甲卷',112,48],[1,.25,'乙卷难题',87,27],[2,.75,'乙卷易题',87,27]]){
        await use(saved.nth(j),width)
        const record=await read()
        check(record.settings.join(',')===pValue+',4,128'&&record.counts.join(',')===x+','+y&&record.selected.join()===name,record)
        check(record.histogram.length===5&&Math.abs(parseFloat(record.histogram[2])-y*100/128)<.0001,record)
        cases.push({width,font,...record})
      }
      check(await b.locator('[data-value=probability]').innerText()==='>99.9999%','rounded tail')
      check(cases.at(-1).histogram.join('|')===cases.at(-2).histogram.slice().reverse().join('|'),'reflected probabilities')
      const chart=async()=>{
        const geometry=await b.locator('.gv-histogram').evaluate(el=>{
          const rows=[...el.querySelectorAll('.gv-bin')]
          return {overflow:el.scrollWidth-el.clientWidth,data:rows.map(col=>{
            const track=col.querySelector('.gv-track')
            const r=track.getBoundingClientRect()
            const css=getComputedStyle(track)
            const w=r.width-parseFloat(css.borderLeftWidth)-parseFloat(css.borderRightWidth)
            const h=r.height-parseFloat(css.borderTopWidth)-parseFloat(css.borderBottomWidth)
            const bar=col.querySelector('i').getBoundingClientRect()
            return [parseFloat(col.querySelector('span').innerText),bar.width/w,bar.height/h]
          })}
        })
        check(geometry.overflow<=1&&geometry.data.every(([v,x,y])=>Math.abs(v/100-(width<=640?x:y))<.001),[width,font,geometry])
        return geometry
      }
      const bars=[await chart()]
      await fields.last().selectOption('8')
      bars.push(await chart())
      await fields.last().selectOption('4')
      const size=await b.evaluate(e=>{
        const t=document.querySelector('main #two-pools ~ table')
        const f=document.querySelector('main #two-pools ~ .katex-block .katex-display')
        return {page:document.documentElement.scrollWidth-innerWidth,table:t.scrollWidth-t.clientWidth,formula:f.scrollWidth-f.clientWidth,
          spill:[e,...e.querySelectorAll('button,.gv-sheets,.gv-controls,.gv-metrics,.gv-metrics div,.gv-metrics strong')].filter(n=>n.scrollWidth>n.clientWidth+1).map(n=>n.className),
          hits:[...e.querySelectorAll('button,select,input')].map(n=>n.getBoundingClientRect().height)}
      })
      check(Math.max(size.page,size.table,size.formula)<=1&&!size.spill.length&&size.hits.every(h=>h>=44),[width,font,size])
      sizes.push({width,font,bars,...size})
      if(width===320&&font===22||width===1280&&font===17){
        const file='sheets-'+width+'.png'
        await b.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push(file)
      }
      await fields.last().selectOption('1')
      const single=await read()
      check(single.counts.join(',')==='0,0'&&!single.selected.length,single)
      await use(b.getByRole('button',{name:'复位本例'}),width)
      const reset=await read()
      check(reset.settings.join(',')==='0.5,4,10'&&reset.counts.join(',')==='8.75,3.75'&&!reset.selected.length,reset)
    }
    return {errors,cases,sizes,pictures}
  }finally{await ctx.close()}
}
