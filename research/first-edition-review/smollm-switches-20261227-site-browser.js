async page => {
  const {base,folder,reference} = __CONFIG__
  const visits=[],errors=[],pictures=[]
  const check=(ok,note)=>{ if(!ok)throw Error(JSON.stringify(note)) }
  for(const [width,font] of [[320,22],[390,17],[768,22],[1280,17]]){
    const touch=width<500
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:940},colorScheme:font===22?'dark':'light',
      hasTouch:touch,reducedMotion:'reduce'
    })
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(34000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,130)))
      p.on('console',m=>{
        if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,160))
      })
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().split('?')[0].slice(-96)])})
      const info={width,font,touch,visits:[]}
      const root=base+'zh-cn/'
      const chat=root+'course/10-finetuning/chat-templates-and-labels#assistant-span'
      const model=root+'models/smollm#switches'
      const cache=root+'course/13-inference-deployment/kv-cache#four-plus-three'
      info.answers=[]
      info.states=[]
      const main=p.locator('main .vp-doc')
      const measure=async url=>{
        await p.waitForURL(url)
        const heading=main.locator('#'+url.split('#')[1])
        await heading.waitFor()
        await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',font)
        await p.evaluate(()=>document.fonts.ready.then(()=>true))
        await p.waitForTimeout(700)
        const m=await heading.evaluate(el=>({
          id:el.id,top:Math.round(el.getBoundingClientRect().top),
          spill:document.documentElement.scrollWidth-innerWidth,
          math:document.querySelectorAll('main .katex-error').length
        }))
        check(m.top>=0&&m.top<670&&m.spill<=1&&!m.math,[width,m])
        info.visits.push(m)
      }
      const press=async el=>touch?await el.tap():await el.press('Enter')
      const follow=async (name,url)=>{
        const link=main.getByRole('link',{name,exact:true})
        await link.waitFor()
        check(await link.evaluate(el=>el.href)===url,[name,url])
        await press(link)
        await measure(url)
      }
      const open=async url=>{
        await p.goto(url)
        await measure(url)
      }
      const answer=async (phrase,part)=>{
        const box=main.locator('details').filter({hasText:phrase})
        const target=box.locator('summary')
        check(await box.count()===1,[width,phrase])
        await press(target)
        await p.waitForTimeout(340)
        const result=await box.evaluate(el=>({open:el.open,answer:el.innerText,overflow:el.scrollWidth-el.clientWidth}))
        check(result.open&&result.answer.includes(part)&&result.overflow<=1,[result,part])
        info.answers.push({name:phrase,spill:result.overflow})
      }
      await p.goto(root+'course/10-finetuning/chat-templates-and-labels')
      const prefs=p.getByRole('button',{name:'阅读设置',exact:true})
      await prefs.waitFor()
      if(font===22){
        await prefs.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await prefs.click()
      }

      await open(chat)
      const section=p.getByRole('region',{name:'对比两版助手标签'})
      await section.waitFor()
      const buttons=section.locator('.tape button')
      const toggle=async name=>press(section.getByRole('button',{name,exact:true}))
      const remove=section.getByRole('checkbox')
      const freeze=async name=>{
        const file=name+'-'+width+'.png'
        const points=[]
        for (const anchor of [section.locator('button').first(),remove]){
          await anchor.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
          await p.waitForTimeout(220)
          const hit=await anchor.evaluate(el=>{
            const r=el.getBoundingClientRect()
            const x=r.left+r.width/2, y=r.top+r.height/2
            return {x,y,hit:el.contains(document.elementFromPoint(x,y)),height:innerHeight}
          })
          check(hit.hit && hit.height===940,[width,hit])
          points.push(hit)
        }
        // Frame the entire example below the sticky header. Restore the action viewport afterwards.
        const height=Math.max(940,Math.ceil((await section.boundingBox()).height)+190)
        if(height!==940)await p.setViewportSize({width,height})
        await p.waitForTimeout(350)
        await section.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(420)
        const obscured=await section.evaluate(el=>Array.from(el.querySelectorAll('button,input')).some(b=>{
          const r=b.getBoundingClientRect()
          return !b.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))
        }))
        check(!obscured,[width,'covered control'])
        await section.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({width,file,points,height})
        if(height!==940){
          await p.setViewportSize({width,height:940})
          await p.waitForTimeout(350)
        }
      }
      const inspect=async (thinking,later,drop)=>{
        const ref=reference.find(c=>c.thinking===thinking).records[later?'later':'early']
        const scored=ref.targets.filter(i=>!(drop&&ref.wronglyRemoved.includes(i)))
        const snapshot=await section.evaluate(el=>{
          const list=Array.from(el.querySelectorAll('.tape button'))
          const data=selector=>Array.from(el.querySelectorAll(selector),x=>x.innerText)
          return {
            totals:data('.readout b').map(Number),choice:data('.options [aria-pressed="true"]'),
            labels:list.map(b=>b.getAttribute('aria-label')),
            smallest:Math.min(...list.map(b=>b.getBoundingClientRect().height)),
            clipped:[el,...el.querySelectorAll('button,.detail,.tape,.options,label')].some(b=>b.scrollWidth>b.clientWidth+1),
            overflow:document.documentElement.scrollWidth-innerWidth,
            warning:data('.warning')
          }
        })
        check(!snapshot.clipped && snapshot.overflow<=1 && snapshot.smallest>=44,[width,snapshot])
        check(snapshot.totals.join()===[ref.ids.length,scored.length].join(),snapshot)
        check(snapshot.choice.join()===[later?'后版':'前版',thinking?'开启思考':'关闭思考'].join(),snapshot)
        check(snapshot.labels.length===ref.ids.length-17,snapshot)
        for (const [i,label] of snapshot.labels.entries()){
          const expected=scored.includes(i+17)?'计分':drop&&ref.wronglyRemoved.includes(i+17)?'误删':'跳过'
          check(label.startsWith('位置 '+(i+17)+'，') && label.endsWith('，'+expected),[label,expected])
        }
        check(snapshot.warning.length===+drop,snapshot)
        const position=ref.ids.length-2
        const selected=buttons.nth(position-17)
        await press(selected)
        check(await selected.getAttribute('aria-pressed')==='true','selection')
        const message=await section.locator('.detail').innerText()
        check(message.includes('128012') && message.includes(drop?'删掉了':'第 '+(position-1)+' 格'),message)
        info.states.push({thinking,later,drop,targets:scored,overflow:snapshot.overflow,min:snapshot.smallest})
      }
      await inspect(false,true,false)
      await freeze('after')
      await press(buttons.first())
      check((await section.locator('.detail').innerText()).includes('跳过'),'first')
      for (const thinking of [false,true]){
        if(thinking) await toggle('开启思考')
        for (const later of [true,false]){
          if(thinking||!later) await toggle(later?'后版':'前版')
          if(thinking||!later) await inspect(thinking,later,false)
          if(touch) await remove.tap()
          else await remove.press('Space')
          await inspect(thinking,later,true)
          if(!thinking&&!later) await freeze('removed')
          if(touch) await remove.tap()
          else await remove.press('Space')
        }
      }
      await toggle('关闭思考')
      for(let j=0;j<10;j++){
        await press(buttons.nth(j))
        const text=await section.locator('.detail').innerText()
        const ref=reference[0].records.early
        check(text.includes('编号是 '+ref.ids[17+j]+'。')&&text.includes('第 '+(j+16)+' 格的输出'),[j,text])
      }
      await answer('哪一个最容易被误删','128012')
      await follow('模型专题',model)
      await follow('四个输入、三个输出的对照',cache)
      await answer('能再减掉 384 字节吗','384 字节')
      await follow('模型配置中的两个开关',model)
      await follow('SmolLM3 的两版聊天模板',chat)
      visits.push(info)
    }finally{await ctx.close()}
  }
  return {visits,errors,pictures}
}
