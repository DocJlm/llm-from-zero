async page => {
  const {url, folder}=__CONFIG__
  const visits=[],errors=[],icons=[]
  const assert=(ok,data)=>{ if(!ok)throw Error(JSON.stringify(data)) }
  for (const [width,scheme] of [[320,'dark'],[320,'light'],[1280,'dark'],[1280,'light']]){
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:1050},colorScheme:scheme,reducedMotion:'reduce'
    })
    try {
      const p=await ctx.newPage()
      p.setDefaultTimeout(46000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,150)))
      p.on('console',m=>{
        if(m.type()!=='error'&&!/hydration.*mismatch/i.test(m.text()))return
        if(m.location().url.endsWith('/favicon.ico')&&m.text().includes('404'))icons.push(width)
        else errors.push(m.text().slice(0,150))
      })
      await p.goto(url)
      const card=p.getByRole('region',{name:'对照三个 35B-A3B 检查点'})
      await card.waitFor()
      if (width===320) {
        const prefs=p.getByRole('button',{name:'阅读设置',exact:true})
        await prefs.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await prefs.click()
        await p.waitForFunction(()=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize==='22px')
      }
      await p.evaluate(()=>document.fonts.ready.then(()=>true))
      const button=name=>card.getByRole('button',{name,exact:true})
      const modes=[]
      for (const name of ['全部张量','只看查找表','扣除查找表']){
        await button(name).press('Enter')
        await p.waitForTimeout(400)
        const rec=await card.evaluate(el=>{
          const rgb=c=>c.match(/\d+/g).slice(0,3).map(Number)
          const lum=c=>rgb(c).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
                         .reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0)
          const ratio=(x,y)=>+((Math.max(lum(x),lum(y))+.05)/(Math.min(lum(x),lum(y))+.05)).toFixed(2)
          const active=el.querySelector('.modes [aria-pressed=true]')
          const which=node=>getComputedStyle(el.querySelector(node))
          const foreground=getComputedStyle(active)
          const page=getComputedStyle(document.body).backgroundColor
          const text=which('.result b').color
          return {name:active.innerText,focus:document.activeElement===active,outline:foreground.outlineStyle,
            base:foreground.color,accent:text,bg:foreground.backgroundColor,page,
            contrast:[ratio(foreground.color,foreground.backgroundColor),ratio(text,page),ratio(which('summary').color,page)],
            bars:[which('.ordinary').backgroundColor,which('.lookup').backgroundColor],
            spill:Math.max(el.scrollWidth-el.clientWidth,document.documentElement.scrollWidth-innerWidth)}
        })
        assert(rec.name===name && rec.focus && rec.outline!=='none' && rec.spill<=1,rec)
        assert(rec.base===rec.bars[0] && rec.accent===rec.bars[1] && Math.min(...rec.contrast)>=4.5,rec)
        assert(rec.base===(scheme==='dark'?'rgb(118, 201, 237)':'rgb(20, 102, 141)'),rec)
        modes.push(rec)
        if(name==='全部张量'){
          await p.setViewportSize({width,height:Math.ceil((await card.boundingBox()).height)+300})
          await card.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
          await p.waitForTimeout(350)
          await card.screenshot({path:folder+'/'+scheme+'-'+width+'.png',animations:'disabled'})
          await p.setViewportSize({width,height:1050})
        }
      }
      visits.push({width,scheme,modes})
    } finally {await ctx.close()}
  }
  return {visits,errors,icons}
}
