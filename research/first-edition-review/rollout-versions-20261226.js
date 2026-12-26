async page=>{
  const {base,folder,lesson,old,anchor}=__CFG__
  const ok=(x,note)=>{if(!x)throw Error(JSON.stringify(note))}
  const visits=[],pictures=[],errors=[]
  for(const [width,size] of [[320,22],[390,17],[768,22],[1280,17]]){
    const dark=width===320||width===768
    const ctx=await page.context().browser().newContext({viewport:{width,height:940},reducedMotion:'reduce',colorScheme:dark?'dark':'light'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(18000)
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push([m.text().slice(0,170),m.location()?.url?.slice(-100)])})
      p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(-120)])})
      await p.goto(base+lesson+'#'+old)
      await p.locator('main #'+old).waitFor()
      await p.evaluate(()=>document.fonts.ready.then(()=>true))
      await p.waitForTimeout(550)
      const yOld=(await p.locator('main #'+old).boundingBox()).y
      ok(yOld>=45&&yOld<420,{width,yOld})
      if(size===22){
        const settings=p.getByRole('button',{name:'阅读设置',exact:true})
        await settings.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await settings.click()
      }
      await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',size)
      const summary=p.locator('main details summary').filter({hasText:'乙一定先交卷'})
      await summary.press('Enter')
      ok(await summary.evaluate(e=>e.parentElement.open&&e.parentElement.innerText.includes('await asyncio.gather')),'example')
      await summary.press('Space')
      ok(await summary.evaluate(e=>!e.parentElement.open),'example closed')
      const lessonLink=p.getByRole('link',{name:'下面的五批时间线',exact:true})
      await lessonLink.press('Enter')
      await p.waitForURL(base+lesson+'#'+anchor)
      await p.waitForTimeout(550)
      const yNew=(await p.locator('main #'+anchor).boundingBox()).y
      ok(yNew>=45&&yNew<420,{width,yNew})
      const panel=p.getByRole('region',{name:'五批回答的时间与版本'})
      await panel.waitFor()
      const button=name=>panel.getByRole('button',{name,exact:true})
      const select=async name=>{
        const control=button(name)
        if(await control.getAttribute('aria-pressed')!=='true'){
          if(width===320||width===768)await control.press('Space')
          else await control.click()
        }
        ok(await control.getAttribute('aria-pressed')==='true',name)
      }
      const inspect=()=>panel.evaluate(el=>{
        const flat=e=>e.innerText.replace(/\s+/g,'')
        const box=el.getBoundingClientRect()
        const rows=Array.from(el.querySelectorAll('.batch'),row=>{
          const col=row.querySelector('.rail'),bar=col.getBoundingClientRect()
          const seg=Array.from(col.children,x=>[x.className,Math.round(parseFloat(x.style.left)*1000),Math.round(parseFloat(x.style.width)*1000)])
          return [flat(row.querySelector('.readout')),flat(row.querySelector('.timing')),seg,Math.round(bar.width)]
        })
        const overflow=Math.max(document.documentElement.scrollWidth-innerWidth,...Array.from(el.querySelectorAll('div,button'),x=>x.scrollWidth-x.clientWidth),-box.left,box.right-innerWidth)
        return {status:flat(el.querySelector('[role="status"]')),rows,overflow,active:el.querySelectorAll('[aria-pressed="true"]').length,
          dark:document.documentElement.classList.contains('dark')}
      })
      const original=await inspect()
      ok(original.status==='五批共用112秒保留8卡896GPU秒最大版本差1版'&&original.dark===dark,original)
      let cases=0,overflow=0
      for(const overlap of [false,true]){
        await select(overlap?'边更新边生成':'更新后再生成')
        for(const interval of [1,2,3]){
          await select(interval===1?'每批':'每 '+interval+' 批')
          for(const seconds of [12,20,28]){
            await select(seconds+' 秒')
            const view=await inspect()
            ok(view.rows.length===5&&view.active===3&&view.overflow<=1,{width,interval,seconds,overlap,view})
            overflow=Math.max(overflow,view.overflow)
            const step=overlap?Math.max(seconds,20):20+seconds
            const finish=20+seconds+step*4
            const cards=overlap?8:4
            let gap=0
            for(let i=0;i<5;i++){
              const begin=i*(overlap?20:step)
              const snapshot=(i-i%interval)*(overlap?20:step)
              const sampled=17+Math.max(0,Math.floor((snapshot-20-seconds)/step)+1)
              const current=17+i
              gap=Math.max(gap,current-sampled)
              const train=20+i*step
              const wait=train-begin-20
              const [text,timing,segments,w]=view.rows[i]
              ok(text==='第'+(i+1)+'批'+(i%interval?'沿用':'取')+'第'+sampled+'版更新前第'+current+'版差'+(current-sampled)+'版',text)
              ok(timing==='生成和评分'+begin+'–'+(begin+20)+'秒'+(wait?'排队'+wait+'秒':'')+'更新'+train+'–'+(train+seconds)+'秒',timing)
              const want=[['produce',begin,20],...(wait?[['queued',begin+20,wait]]:[]),['train',train,seconds]]
              ok(segments.length===want.length&&w>=190&&segments.every(([kind,x,dx],k)=>
                kind===want[k][0]&&Math.abs(x-1e5*want[k][1]/finish)<2&&Math.abs(dx-1e5*want[k][2]/finish)<2),{w,segments,want})
            }
            ok(view.status==='五批共用'+finish+'秒保留'+cards+'卡'+(finish*cards)+'GPU秒最大版本差'+gap+'版',view.status)
            cases++
          }
        }
      }
      await button('重置').press('Enter')
      ok(JSON.stringify(await inspect())===JSON.stringify(original),'reset')
      if(width===320||width===1280)await select('28 秒')
      const height=Math.ceil((await panel.boundingBox()).height)+320
      const file='batch-'+width+'.png'
      await p.setViewportSize({width,height})
      await panel.evaluate(e=>e.scrollIntoView({behavior:'instant',block:'center'}))
      await p.waitForTimeout(300)
      await panel.screenshot({path:folder+'/'+file,animations:'disabled'})
      pictures.push({file,width,height})
      await p.setViewportSize({width,height:940})
      await p.getByRole('link',{name:'六项校对任务的排队实验',exact:true}).press('Enter')
      await p.waitForURL(base+'labs/tool-queues#queue-demo')
      await p.locator('main #queue-demo').waitFor()
      await p.getByRole('link',{name:'五批回答的时间线',exact:true}).press('Enter')
      await p.waitForURL(base+lesson+'#'+anchor)
      await panel.waitFor()
      await p.waitForTimeout(500)
      const yBack=(await p.locator('main #'+anchor).boundingBox()).y
      ok(yBack>=45&&yBack<420,{width,yBack})
      visits.push({width,size,dark,yOld,yNew,yBack,cases,overflow})
    }finally{await ctx.close()}
  }
  return {visits,pictures,errors}
}
