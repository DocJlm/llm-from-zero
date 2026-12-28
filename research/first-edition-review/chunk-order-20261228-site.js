async page => {
  const {base,folder,rows}=__CONFIG__
  const ctx=await page.context().browser().newContext({hasTouch:true,locale:'zh-CN',reducedMotion:'reduce'})
  const errors=[],states=[],pages=[],screens=[]
  const check=(ok,detail)=>{if(!ok)throw Error(JSON.stringify(detail))}
  try {
    const p=await ctx.newPage()
    p.setDefaultTimeout(8000)
    p.on('pageerror',e=>errors.push(e.message.slice(0,120)))
    p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().replace(base,'')])})
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,120))})
    p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('external')})
    const root=base+'zh-cn/course/15-applications/'
    const index=root+'traceable-index#chunk-comparison'
    const lesson=root+'retrieval-answer-evaluation'
    for(const width of [320,390,768,1280]) {
      const touch=width<500, font=width===320||width===768?22:17
      const use=async el=>{
        await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        if(touch)await el.tap()
        else await el.press('Enter')
      }
      const follow=async(url,id)=>{
        await use(p.locator('main a[href$="#'+id+'"]:not(.header-anchor)').first())
        await p.waitForURL(url)
        await p.locator('main #'+id).waitFor()
      }
      await p.setViewportSize({width,height:1160})
      await p.goto(index,{waitUntil:'domcontentloaded'})
      await p.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
      await p.evaluate(f=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',f+'px')
        document.documentElement.classList.toggle('dark', f===22)
      },font)
      await follow(lesson+'#paired-hits','paired-hits')
      const box=p.locator('main .paired-hits')
      await box.waitFor()
      await p.evaluate(()=>document.fonts.ready)
      check(await p.locator('.katex-error').count()===0,'math')
      const slider=box.getByRole('slider')
      const layout=await box.evaluate(e=>({
        page:document.documentElement.scrollWidth-innerWidth,
        spill:[e,...e.querySelectorAll('button,input,div,span')].filter(n=>n.clientWidth&&n.scrollWidth>n.clientWidth+1).map(n=>[n.tagName,n.className]),
        controls:[...e.querySelectorAll('button,input')].map(n=>n.getBoundingClientRect().height)
      }))
      check(layout.page<=1&&!layout.spill.length&&layout.controls.length===7&&layout.controls.every(h=>h>=44),[width,layout])
      pages.push({width,font,layout})
      const snap=async (r,x)=>{
        const actual=await box.evaluate(el=>({
          n:Number(el.querySelector('input').value),
          dots:['both','method','length','neither'].map(k=>el.querySelectorAll('.dots .'+k).length),
          groups:[...el.querySelectorAll('.legend b')].map(b=>Number(b.textContent)),
          out:el.querySelector('[role=status]').textContent.replace(/\s+/g,' ')
        }))
        const expected=[x,r.method-x,r.length-x,110-r.method-r.length+x]
        check(actual.n===x&&expected.every((n,i)=>n===actual.dots[i]&&n===actual.groups[i]),[r,x,actual])
        check(actual.out.includes('= '+(r.length-r.method)+' 题')&&actual.out.includes('= '+(r.method+r.length-2*x)+' 题'),actual)
        states.push([width,r.k,x,...actual.dots])
      }
      for(const r of rows) {
        const button=box.getByRole('button',{name:'前 '+r.k+' 条',exact:true})
        await use(button)
        const [lo,hi]=r.both
        check(await button.getAttribute('aria-pressed')==='true'&&Number(await slider.getAttribute('min'))===lo&&
          Number(await slider.getAttribute('max'))===hi,r)
        await snap(r,hi)
        await use(box.getByRole('button',{name:'最少 '+lo+' 题'}))
        await snap(r,lo)
        if(touch) {
          const rect=await slider.boundingBox()
          await p.touchscreen.tap(rect.x+rect.width*.5,rect.y+rect.height*.5)
        } else {
          await slider.press('End')
          for(let t=0;t<(r.k===3?6:1);t++)await slider.press('ArrowLeft')
        }
        const n=Number(await slider.inputValue())
        check(n>lo&&n<hi&&(touch||r.k!==3||n===70),[n,r])
        await snap(r,n)
        if(r.k===3&&(width===320||width===1280)){
          const name='paired-'+width+'.png'
          await box.screenshot({path:folder+'/'+name,animations:'disabled'})
          screens.push(name)
        }
        await use(box.getByRole('button',{name:'最多 '+hi+' 题'}))
        check(Number(await slider.inputValue())===hi,r)
      }
      const question=p.locator('main summary').filter({hasText:'共同命中数调到 51'})
      await use(question)
      check(await question.evaluate(el=>el.parentElement.open),'answer')
      await follow(index,'chunk-comparison')
      await follow(lesson+'#fresh-index','fresh-index')
    }
    return {errors,states,pages,screens}
  }finally{await ctx.close()}
}
