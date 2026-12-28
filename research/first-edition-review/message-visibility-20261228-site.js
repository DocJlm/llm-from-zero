async page=>{
  const {base,folder,runs}=__CONFIG__
  const check=(ok,info)=>{if(!ok)throw Error(JSON.stringify(info))}
  const cases=[],errors=[],screens=[]
  for (const width of [320,1280]){
    const touch=width===320
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:1000},hasTouch:touch,locale:'zh-CN',reducedMotion:'reduce'
    })
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(12000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,160)))
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(p.url().split('/').at(-1)+' '+m.text().slice(0,350))})
      p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
      p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('external')})
      const activate=async e=>{
        await e.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center'}))
        if(touch)await e.tap()
        else await e.press('Enter')
      }
      const go=async path=>{
        const r=await p.goto(base+path,{waitUntil:'networkidle'})
        check(r.ok(),r.status())
        await p.evaluate(()=>document.fonts.ready)
        check(!await p.locator('main .katex-error').count(),'bad formula')
      }
      const size=async value=>p.evaluate(v=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',v+'px')
        document.documentElement.classList.toggle('dark',v===22)
      },value)
      await go('service')
      const summary=p.locator('main summary').filter({hasText:'模型一定在这台电脑上吗'})
      await activate(summary)
      const article=summary.locator('..')
      check((await article.innerText()).includes('127.0.0.1:18000'),width)
      for (const px of [17,22]){
        await size(px)
        check(await article.evaluate(el=>el.scrollWidth<=el.clientWidth+1),'service '+width)
      }
      await go('memory#screen-and-messages')
      const panel=p.getByRole('region',{name:'对照屏幕与本轮消息'})
      await panel.waitFor()
      await p.locator('main .teaching-diagram .diagram-scroll svg').first().waitFor()
      const hide=panel.getByRole('button',{name:'隐藏旧对话'})
      const note=panel.getByRole('button',{name:'撤回笔记'})
      const choice=panel.getByRole('combobox')
      const disclosure=panel.locator('summary')
      const snap=async name=>{
        const height=Math.max(1000,Math.ceil((await panel.boundingBox()).height)+340)
        await p.setViewportSize({width,height})
        await panel.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
        const rect=await panel.boundingBox()
        check(rect.y>=120&&rect.y+rect.height<height,[name,rect])
        await panel.screenshot({path:folder+'/'+name+'.png',animations:'disabled'})
        await p.setViewportSize({width,height:1000})
        screens.push(name)
      }
      await size(17)
      await snap('open-'+width)
      await activate(disclosure)
      const current=async(run,hidden,px)=>{
        const v=await panel.evaluate(async el=>{
          const get=s=>el.querySelector(s)
          const array=get('.payload').textContent
          const bytes=new TextEncoder().encode(array)
          const digest=await crypto.subtle.digest('SHA-256',bytes)
          const hex=Array.from(new Uint8Array(digest),v=>v.toString(16).padStart(2,'0')).join('')
          return {
            hex,bytes:bytes.byteLength,n:JSON.parse(array).length,
            shown:get('.digest').textContent.trim(),label:get('.tally').innerText,
            dims:[el.scrollWidth-el.clientWidth,document.documentElement.scrollWidth-innerWidth,
              get('.payload').scrollWidth-get('.payload').clientWidth],
            font:parseFloat(getComputedStyle(el).fontSize),
            hidden:get('.screen').classList.contains('blank'),
            hist:get('.screen').innerText.includes('请先核对资料再保存'),
            note:get('dl').innerText.includes('M01 已撤回'),
            receipt:get('dl').innerText.includes('尚无已接受的回执')
          }
        })
        check(v.dims.every(x=>x<=1)&&v.hex===v.shown&&v.shown===run.sha256&&v.bytes===run.bytes&&v.n===run.count,v)
        check(v.hidden===hidden&&v.hist!==hidden&&v.note===(run.note==='revoked')&&v.receipt,v)
        check(v.label.includes(run.bytes+' 字节')&&v.label.includes(run.count+' 条'),v)
        cases.push({width,px,font:v.font,mode:run.mode,note:run.note,hidden,sha256:v.hex,bytes:v.bytes,overflow:Math.max(...v.dims)})
      }
      for (const px of [17,22]){
        await size(px)
        for(const run of runs){
          if(touch)await choice.selectOption(run.mode)
          else{
            await choice.press('Home')
            for(let i=0;i<['full_history','lossy_summary','structured_state'].indexOf(run.mode);i++)await choice.press('ArrowDown')
          }
          check(await choice.inputValue()===run.mode,run.mode)
          if((await note.getAttribute('aria-pressed')==='true')!==(run.note==='revoked'))await activate(note)
          await current(run,false,px)
          await activate(hide)
          await current(run,true,px)
          if(px===22&&run.note==='revoked'&&run.mode==='lossy_summary'){
            await activate(disclosure)
            await snap('summary-'+width)
            await activate(disclosure)
          }
          await activate(hide)
        }
      }
    }finally{await ctx.close()}
  }
  return {errors,cases,screens}
}
