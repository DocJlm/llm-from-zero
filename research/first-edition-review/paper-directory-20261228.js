async page=>{
  const {base,groups,primary,folder}=__CONFIG__
  const ctx=await page.context().browser().newContext({viewport:{width:320,height:1100},hasTouch:true,locale:'zh-CN',reducedMotion:'reduce'})
  const errors=[],cards=[],headings=[],pictures=[],pages=[],questions=[]
  const check=(pass,detail)=>{if(!pass)throw Error(JSON.stringify(detail))}
  try{
    const p=await ctx.newPage()
    p.setDefaultTimeout(12000)
    p.on('pageerror',e=>errors.push(e.message.slice(0,135)))
    p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().replace(base,'')])})
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,130))})
    p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('external')})
    const index=base+'zh-cn/papers/'
    const go=async (url,width)=>{
      const res=await p.goto(url,{waitUntil:'domcontentloaded'})
      check(res.ok(),url)
      await p.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
      await p.evaluate(async w=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',(w===320?22:17)+'px')
        document.documentElement.classList.toggle('dark',w===320)
        await document.fonts.ready
        await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))
      },width)
    }
    const center=el=>el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
    const use=async(el,width)=>{
      await center(el)
      if(width===320)await el.tap()
      else await el.press('Enter')
    }
    const spill=()=>p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
    const photo=async (el,file)=>{
      await center(el)
      await el.screenshot({path:folder+'/'+file,animations:'disabled'})
      pictures.push(file)
    }
    for(const width of [320,1280]){
      await p.setViewportSize({width,height:1100})
      const dir=p.locator('main .content-directory')
      for(const [slug,item] of Object.entries(primary)){
        await go(index,width)
        const input=dir.locator('#filter-paper')
        check(await dir.locator('a.directory-chapter').count()===152,'count')
        const request='arXiv:'+item.url.split('/').at(-1)
        await input.fill(request)
        const link=dir.locator('a.directory-chapter')
        const original=dir.locator('.directory-group small a')
        const n=await link.count()
        check(n===1&&await original.count()===1,[slug,n])
        check(await original.getAttribute('href')===item.url&&await original.innerText()===item.title,item)
        check(await link.evaluate(e=>e.href)===index+slug,slug)
        if(slug==='seedance-audio-video')await photo(dir.locator('.directory-group'),'directory-'+width+'.png')
        await use(link,width)
        await p.waitForURL(index+slug)
        const h=p.locator('main h1').first()
        await h.waitFor()
        cards.push({width,slug,request,title:await h.innerText()})
      }
      for(const [slug,ids] of Object.entries(groups)){
        await go(index+slug,width)
        const main=p.locator('main .vp-doc')
        check(!await main.locator('.katex-error').count(),slug)
        const pageSpill=await spill()
        check(pageSpill<=1,[width,slug,pageSpill])
        const images=main.locator('img')
        for(const id of ids){
          const head=main.locator('#'+id)
          await center(head)
          const pos=await head.evaluate(h=>{
            const chunks=[]
            for(let s=h.nextElementSibling;s && !/^H[123]$/.test(s.tagName);s=s.nextElementSibling){
              for(const n of [s,...s.querySelectorAll('.katex-display')]){
                if(n.clientWidth<1||n.scrollWidth<=n.clientWidth+1)continue
                n.scrollLeft=n.scrollWidth
                chunks.push([n.tagName,n.className,n.clientWidth,n.scrollWidth,n.scrollLeft])
                n.scrollLeft=0
              }
            }
            return {heading:h.innerText,top:h.getBoundingClientRect().top,chunks}
          })
          check(pos.top>=0&&pos.top<1100&&pos.chunks.every(c=>c[4]>0),[slug,id,width,pos])
          headings.push({width,slug,id,...pos})
          if(['max-then-average','context-union'].includes(id)){
            await photo(main.locator('#'+id+' ~ table').first(),id+'-'+width+'.png')
          }
        }
        const items=main.locator('details:not(section details) > summary')
        check(await items.count()===6,[width,slug,await items.count()])
        for(let i=0;i<6;i++){
          const s=items.nth(i)
          const state=()=>s.evaluate(el=>{
            const d=el.parentElement.cloneNode(true)
            d.querySelector('summary').remove()
            return {open:d.open,letters:d.textContent.trim().length,spill:document.documentElement.scrollWidth-innerWidth}
          })
          await use(s,width)
          const a=await state()
          check(a.open&&a.letters>0&&a.spill<=1,[slug,i,a])
          await use(s,width)
          check(!(await state()).open,[slug,i,'closing'])
          questions.push([width,slug,i,a.letters])
        }
        pages.push({width,slug,pageSpill,images:await images.count()})
      }
    }
    return {errors,cards,headings,pictures,pages,questions}
  }finally{await ctx.close()}
}
