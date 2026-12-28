async page => {
  const {base,folder}=__CONFIG__
  const ctx=await page.context().browser().newContext({hasTouch:true,locale:'zh-CN',reducedMotion:'reduce'})
  const pages=[],counts=[],weights=[],errors=[],screens=[]
  const check=(ok,detail)=>{if(!ok)throw Error(JSON.stringify(detail))}
  try {
    const p=await ctx.newPage()
    p.setDefaultTimeout(8500)
    p.on('pageerror',e=>errors.push(e.message.slice(0,120)))
    p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().replace(base,'')])})
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,120))})
    p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('external')})
    const index=base+'zh-cn/models/'
    for(const width of [320,390,768,1280]) {
      const touch=width<500, font=width===320||width===768?22:17
      await p.setViewportSize({width,height:1160})
      const use=async el=>{
        await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        if(touch)await el.tap()
        else await el.press('Enter')
      }
      for(const [query,slug,id] of [
        ['GLM-5.4','glm53','loop-softmax'],
        ['Hy4.1 Flash','hunyuan-hy4','flash-budget'],
        ['Glimmer 1.5','meta-muse','glimmer-storage']
      ]) {
        await p.goto(index,{waitUntil:'domcontentloaded'})
        await p.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
        await p.evaluate(f=>{
          document.documentElement.style.setProperty('--ev-doc-font-size',f+'px')
          document.documentElement.classList.toggle('dark', f===22)
        },font)
        const dir=p.locator('main .content-directory')
        await dir.locator('input[type=search]').fill(query)
        const card=dir.locator('.directory-chapter')
        check(await card.count()===1 && await card.evaluate(e=>e.href)===index+slug,query)
        await use(card)
        await p.waitForURL(index+slug)
        const heading=p.locator('main #'+id)
        await heading.waitFor()
        await p.evaluate(()=>document.fonts.ready)
        const spill=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
        check(spill<=1&&await p.locator('.katex-error').count()===0,[width,slug,spill])
        pages.push({width,font,slug,query,spill})
        if(slug==='meta-muse'){
          const test=p.locator('main summary').filter({hasText:'多出 INT4'})
          await use(test)
          check(await test.evaluate(e=>e.parentElement.open),slug)
          check(await p.locator('main').getByText('1,381,193,304',{exact:false}).count()===1,'difference')
          continue
        }
        const box=p.locator('main .entry-lab')
        await box.waitFor()
        const layout=await box.evaluate(e=>({
          spill:[e,...e.querySelectorAll('div,button,input,span')].filter(n=>n.clientWidth&&n.scrollWidth>n.clientWidth+1).map(n=>[n.tagName,n.className]),
          controls:[...e.querySelectorAll('button,input')].map(n=>n.getBoundingClientRect().height)
        }))
        check(!layout.spill.length&&layout.controls.every(h=>h>=44),[width,slug,layout])
        const text=()=>box.locator('[aria-live]').innerText()
        if(slug==='glm53') {
          for(const [k,v] of [[8,'9.167'],[1,'8.000'],[2,'8.333'],[4,'8.750']]) {
            const button=box.getByRole('button',{name:k+' 倍',exact:true})
            await use(button)
            check(await button.getAttribute('aria-pressed')==='true'&&(await text()).includes(v),[k,await text()])
            check(await box.locator('.entry-row').count()===5,slug)
            weights.push([width,k,v])
          }
          if(width===320){
            const link=p.locator('main a[href$="hunyuan-hy4#flash-budget"]')
            await use(link)
            await p.waitForURL(index+'hunyuan-hy4#flash-budget')
            await p.locator('#flash-budget').waitFor()
            await p.goBack()
            await heading.waitFor()
            await use(box.getByRole('button',{name:'4 倍',exact:true}))
          }
        } else {
          const slider=box.getByRole('slider')
          const next=box.getByRole('button',{name:'读一个'})
          const prev=box.getByRole('button',{name:'退一个'})
          if(touch)for(let i=0;i<4;i++)await use(prev)
          else await slider.press('Home')
          check(await prev.isDisabled(),'min')
          for(const [i,live] of [2045,2046,2047,2048,2045,2046,2047,2048,2045].entries()){
            if(i>0) {
              if(touch)await use(next)
              else await slider.press('ArrowRight')
            }
            const count=2045+i
            check(Number(await slider.inputValue())===count&&(await text()).includes('= '+live)
              &&await box.locator('.filled').count()===(count%4||4),[count,await text()])
            counts.push([width,count,live])
          }
          check(await next.isDisabled(),'max')
          await use(prev)
          check((await text()).includes('= 2048'),'back')
        }
        if(width===320||width===1280){
          const name=slug+'-'+width+'.png'
          await box.screenshot({path:folder+'/'+name,animations:'disabled'})
          screens.push(name)
        }
      }
    }
    return {pages,weights,counts,screens,errors}
  }finally{await ctx.close()}
}
