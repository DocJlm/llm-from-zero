async page=>{
  const {base,items,folder,width}=__CONFIG__
  const touch=width===320
  const px=touch?22:17
  const ctx=await page.context().browser().newContext({viewport:{width,height:880},
    hasTouch:touch,reducedMotion:'reduce',colorScheme:touch?'dark':'light',locale:'zh-CN'})
  const errors=[],visits=[]
  const check=(v,data)=>{if(!v)throw Error(JSON.stringify(data).slice(0,420))}
  try{
    const p=await ctx.newPage()
    p.setDefaultTimeout(14000)
    p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
    p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(base.length)])})
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,160))})
    p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('offsite')})
    for(const [n,slug,tags] of items){
      const res=await p.goto(base+'zh-cn/'+slug,{waitUntil:'load',timeout:40000})
      check(res.ok(),slug)
      const main=p.locator('main')
      await p.getByRole('button',{name:'收藏本篇',exact:true}).first().waitFor({state:'attached'})
      await p.evaluate(async px=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',px+'px')
        await document.fonts.ready
        await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))
      },px)
      const details=main.locator('details > summary').filter({visible:true}).last()
      const toggle=async el=>{
        await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        if(touch)await el.tap()
        else await el.press('Enter')
      }
      const initial=await details.evaluate(e=>e.parentElement.open)
      await toggle(details)
      check(await details.evaluate(e=>e.parentElement.open)!==initial,[n,'toggle',width])
      await p.locator('.reading-progress').first().waitFor({state:'attached'})
      const status=await main.evaluate((el,tags)=>{
        const css=document.documentElement
        const absent=tags.filter(key=>!el.querySelector('#'+CSS.escape(key)))
        const bad=el.querySelectorAll('.katex-error').length
        return [css.scrollWidth-innerWidth,el.querySelector('h1')?.textContent.trim().length||0,bad,
          el.querySelectorAll('.katex-html').length,el.querySelectorAll('a[href*=".zip"]').length,absent]
      },tags)
      check(status[0]<=1&&status[1]>0&&!status[2]&&!status[5].length,[n,width,status])
      if([1101,1209,1304,1405,1503,1609,1709].includes(n)){
        await p.screenshot({path:folder+'/lesson-'+n+'-'+width+'.png',animations:'disabled'})
      }
      await toggle(details)
      check(await details.evaluate(e=>e.parentElement.open)===initial,[n,'restore'])
      const folded=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
      check(folded<=1,[n,width,folded])
      visits.push([n,width,px,status[0],folded,status[3],status[4],tags.length])
    }
  }finally{await ctx.close()}
  return {visits,errors}
}
