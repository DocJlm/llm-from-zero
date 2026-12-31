async page => {
  const {base,first,second,folder,expected}=__CONFIG__
  const cases=[],errors=[]
  const ok=(v,msg)=>{if(!v)throw Error(JSON.stringify(msg).slice(0,300))}
  for (const width of [320,390,768,1280]) for(const font of [17,22]){
    const mobile=width<768
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:1000},hasTouch:mobile,colorScheme:font===22?'dark':'light',
      reducedMotion:'reduce',locale:'zh-CN'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(12000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,120)))
      p.on('response',res=>{if(res.status()>=400)errors.push([res.status(),res.url().split('/').at(-1)])})
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,132))})
      p.on('request',r=>{if(/^https?:/.test(r.url())&&(!r.url().startsWith(base)||r.method()!=='GET'))errors.push('external')})
      const press=async (control,key='Enter')=>{
        await control.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center'}))
        if(mobile)await control.tap()
        else await control.press(key)
      }
      const zoom=()=>p.evaluate(async n=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',n+'px')
        await document.fonts.ready
      },font)
      ok((await p.goto(base+first,{waitUntil:'networkidle'})).ok(),width)
      await zoom()
      const card=p.locator('main .score-counts')
      const size=card.locator('input')
      const preset=n=>card.getByRole('button',{name:n+' 题',exact:true})
      const answer=async (name,word)=>{
        const q=p.locator('main summary').filter({hasText:name})
        await press(q)
        ok((await q.locator('..').innerText()).includes(word),word)
      }
      let worst=0,minTarget=100
      async function measure(){
        const [max,min]=await card.evaluate(el=>{
          const all=[el,...el.querySelectorAll('input,button,.sheet,.kv,.choices,.tools,.verdict')]
          return [Math.max(document.documentElement.scrollWidth-innerWidth,...all.map(v=>v.scrollWidth-v.clientWidth)),
            Math.min(...[...el.querySelectorAll('button,input')].map(v=>v.getBoundingClientRect().height))]
        })
        worst=Math.max(worst,max)
        minTarget=Math.min(min,minTarget)
      }
      const content=()=>card.getByRole('status').innerText()
      ok(await size.inputValue()==='256'&&(await content()).includes('63.28%')&&(await content()).includes('69.53%'),width)
      await measure()
      await press(preset(284))
      ok(await card.locator('.exact').count()===2&&(await content()).includes('180 题'),width)
      await press(preset(1319))
      ok((await content()).includes('915 题'),width)
      for(const value of ['','0','-1','1.1','1320','abc']){
        await size.fill(value)
        ok(await size.getAttribute('aria-invalid')==='true'&&await card.locator('.sheet').count()===0,[value,width])
      }
      await size.fill('71')
      ok(await card.locator('.exact').count()===1 && (await content()).includes('其中一个'),width)
      await press(card.locator('.reveal'))
      const options=card.locator('.options button')
      ok((await options.allTextContents()).join(',')===expected.map(r=>r[0]).join(','),width)
      for (const [i,[n,a,b]] of expected.entries()){
        await press(options.nth(i))
        ok(await size.inputValue()===String(n)&&await options.nth(i).getAttribute('aria-pressed')==='true',n)
        const labels=await card.locator('.exact span:first-child').allTextContents()
        ok(labels.join('|')==='答对 '+a+' 题|答对 '+b+' 题',[n,labels])
        await measure()
      }
      const layout=await card.evaluate(el=>[el.clientWidth,el.clientHeight,parseFloat(getComputedStyle(el).fontSize)])
      ok(worst<=1&&minTarget>=44&&layout[2]===font,[width,font,worst,minTarget,layout])
      const aligned=await card.evaluate(el=>{
        const rows=selector=>new Set([...el.querySelectorAll(selector)].map(v=>v.offsetTop)).size
        return [rows('.presets button'),rows('.options button')]
      })
      ok(aligned[0]===1&&aligned[1]===(width<768?3:1),[width,font,aligned])
      const image=width+'-'+font+'.png'
      const taller=layout[1]+240>1000
      if(taller)await p.setViewportSize({width,height:layout[1]+240})
      await card.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center'}))
      await card.screenshot({path:folder+'/'+image,animations:'disabled'})
      if(taller)await p.setViewportSize({width,height:1000})
      await press(card.getByRole('button',{name:'重置',exact:true}))
      ok(await size.inputValue()==='256'&&await options.count()===0&&!await card.locator('.hit').count(),width)
      await answer('为什么两个数都对得上','63.375%')
      await answer('从 50% 到 100%','2/3')
      const equations=p.locator('main .equation-pairs')
      const change=equations.getByRole('button',{name:'切换真假算式'})
      const old=await equations.getByRole('status').innerText()
      await press(change)
      ok(old!==await equations.getByRole('status').innerText(),width)
      await press(change)
      ok(old===await equations.getByRole('status').innerText(),width)
      const link=p.locator('main a').filter({hasText:'换一个长度分母'})
      await press(link)
      await p.waitForURL(url=>decodeURI(url.href)===base+second)
      await p.locator('main .group-weights').waitFor()
      const linked=await p.evaluate(()=>!!document.getElementById(decodeURIComponent(location.hash.slice(1))))
      cases.push({width,font,layout,aligned,worst,minTarget,count:expected.length,linked,image})
    }finally{await ctx.close()}
  }
  return {cases,errors}
}
