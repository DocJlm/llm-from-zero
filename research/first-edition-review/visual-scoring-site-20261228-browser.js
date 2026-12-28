async page=>{
  const {base,folder}=__CONFIG__
  const prefix=base+'zh-cn/'
  const context=await page.context().browser().newContext({
    viewport:{width:320,height:1350},hasTouch:true,reducedMotion:'reduce',locale:'zh-CN'
  })
  const errors=[],pictures=[],shapes=[],moves=[],links=[],history=[],regions=[],points=[],meter=[]
  let sliderSize
  const ensure=(ok,detail)=>{if(!ok)throw new Error(JSON.stringify(detail))}
  const clean=s=>s.replace(/\s+/g,'')
  try{
    const p=await context.newPage()
    p.setDefaultTimeout(17500)
    p.on('pageerror',e=>errors.push(e.message.slice(0,160)))
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,180))})
    p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
    p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('external')})
    const go=async path=>{
      await p.goto(prefix+path,{waitUntil:'networkidle'})
      await p.locator('main h1').first().waitFor()
      await p.evaluate(()=>document.fonts.ready)
      ensure(!await p.locator('main .katex-error').count(),path)
    }
    const photo=async(locator,name)=>{
      const file=name+'.png'
      await locator.evaluate(n=>n.scrollIntoView({block:'center',behavior:'instant'}))
      await locator.screenshot({path:folder+'/'+file,animations:'disabled'})
      pictures.push({file})
    }
    const shape=async (target,id,width,font,theme)=>{
      await p.setViewportSize({width,height:1350})
      await p.evaluate(([n,t])=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',n+'px')
        document.documentElement.classList.toggle('dark',t==='dark')
      },[font,theme])
      await p.evaluate(async()=>{await document.fonts.ready;await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))})
      const measurements=await target.evaluate(el=>{
        const controls=Array.from(el.querySelectorAll('button,select,input[type=range]'))
        const boxes=Array.from(el.querySelectorAll('label,output,figure,button,select,.chart,.formula,strong,b,figcaption,output span'))
        return {
          over:boxes.filter(n=>n.clientWidth>0&&n.scrollWidth>n.clientWidth+1).map(n=>[n.tagName,n.textContent.trim().slice(0,45)]),
          page:document.documentElement.scrollWidth-innerWidth,
          right:Math.round(el.getBoundingClientRect().right),left:Math.round(el.getBoundingClientRect().left),
          columns:el.querySelector('.tabs')?getComputedStyle(el.querySelector('.tabs')).gridTemplateColumns.split(' ').length:0,
          font:parseFloat(getComputedStyle(el).fontSize),height:Math.round(el.getBoundingClientRect().height),
          controls:controls.map(el=>[el.tagName,el.getBoundingClientRect().height])
        }
      })
      const row={id,width,requested:font,theme,...measurements}
      ensure(row.left>=0 && row.right<=width+1 && row.page<=1 && row.over.length===0,row)
      ensure(Math.abs(row.font-font)<.1 && row.controls.every(x=>x[1]>=43.9),row)
      shapes.push(row)
    }
    const sizes=async(card,id)=>{
      for(const width of [320,390,768,1280]){
        for(const font of [17,22]){
          const theme=(width===390||width===768)?'dark':'light'
          await shape(card,id,width,font,theme)
          if(width===320&&font===22||width===390&&font===17||width===1280&&font===17)
            await photo(card,id+'-'+width)
        }
      }
    }
    const follow=async(path,anchor)=>{
      const ends=path.split('/').at(-1)+'#'+anchor
      const a=p.locator('main a[href$="/'+ends+'"]')
      const resolved=await a.evaluateAll(list=>list.map(el=>el.href))
      ensure(resolved.length===1&&resolved[0]===prefix+path+'#'+anchor,{path,anchor,resolved})
      ensure(await a.count()===1,{path,anchor,count:await a.count()})
      if(await a.evaluate(e=>!!e.closest('details:not([open])')))await a.locator('xpath=ancestor::details[1]/summary').click()
      await a.click()
      await p.waitForURL(prefix+path+'#'+anchor)
      const h=p.locator('main #'+anchor)
      await h.waitFor()
      links.push([path,anchor,(await h.textContent()).trim().slice(0,70)])
    }
    await go('papers/pixtral#turn-weight')
    const weight=p.locator('main .turn-weight')
    await weight.waitFor()
    await sizes(weight,'weight')
    const turns=weight.locator('button')
    const box=weight.locator('input[type=checkbox]')
    const choose=weight.locator('select')
    const counts=[[20,7,2,1],[21,6,3,0],[24,5,0,0],[19,2,0,0],[8,3,0,0]]
    const readBars=async(c,k,use)=>{
      const count=counts[c].reduce((a,b)=>a+b,0)
      const den=[92,23,5,1][k]
      const a=use?0:1/121, b=((use?-1/92:1/count)+1/den)/9
      const observed=await weight.locator('.chart b').allTextContents()
      const expected=[a===0?'不变':'+'+a.toFixed(5),'+'+b.toFixed(5)]
      ensure(JSON.stringify(observed)===JSON.stringify(expected),{c,k,use,observed,expected})
      const marks=await weight.locator('.axis span').evaluateAll(nodes=>nodes.map(n=>parseFloat(n.style.width)))
      ensure(marks.length===2&&marks.every((w,i)=>Math.abs(w-[a,b][i]/.12*100)<.0002),{marks,a,b})
      ensure(await turns.nth(k).getAttribute('aria-pressed')==='true'&&await box.isChecked()===use,[c,k,use])
      const label=clean(await weight.locator('output').textContent())
      ensure(label.includes('共'+count+'条回答')&&label.includes('第'+(k+1)+'轮有'+den+'条'),label)
      moves.push([c,k+1,use,...observed])
    }
    await readBars(0,3,false)
    await box.focus()
    await p.keyboard.press('Space')
    await readBars(0,3,true)
    await choose.selectOption('2')
    await readBars(2,1,true)
    await p.setViewportSize({width:320,height:1350})
    await turns.nth(0).tap()
    ensure(await box.isDisabled()&&!await box.isChecked(),'transfer cleared')
    for(const [i,values] of counts.entries()){
      await choose.selectOption(String(i))
      for(const [k,n] of values.entries()){
        const t=turns.nth(k)
        ensure((await t.isDisabled())===!n && clean(await t.textContent()).endsWith(n?n+'条':'无回答'),[i,k,n])
        if(!n)continue
        await t.tap()
        await readBars(i,k,false)
        if(k){
          await box.check()
          await readBars(i,k,true)
          await box.uncheck()
        }
      }
    }
    await follow('labs/seat-map-packing','seat-history')
    const seat=p.locator('main .seat-lab')
    await seat.waitFor()
    const inputs=seat.locator('input')
    for(const order of ['AB','BA']){
      await seat.locator('select').nth(0).selectOption(order)
      for(const size of [31,32,33]){
        await seat.locator('select').nth(1).selectOption(String(size))
        for(const paint of [false,true]){
          await inputs.nth(0).setChecked(paint)
          for(const error of [false,true]){
            await inputs.nth(1).setChecked(error)
            const answer=clean(await seat.locator('output').textContent())
            const first=order==='AB'?2:(paint?0:1),correct=first+(order==='AB'&&paint?0:4)
            if(size===31)ensure(answer.includes('窗口不足')&&!answer.includes('第一轮回答'),answer)
            else ensure(answer.includes('第一轮回答'+(first+Number(error))+'，参考值'+first)&&
              answer.includes('用自己的历史得到'+(correct+Number(error))+'，用参考历史得到'+correct)&&
              answer.includes('混合两图平均'+(paint ? .25 : .5)),answer)
            history.push([order,size,paint,error,size<32?null:correct])
          }
        }
      }
    }
    await follow('papers/pixtral','turn-weight')
    await go('papers/glimmer-grounding#point-precision')
    const precision=p.locator('main .point-precision')
    await precision.waitFor()
    await p.setViewportSize({width:320,height:1350})
    await p.evaluate(()=>document.documentElement.style.setProperty('--ev-doc-font-size','17px'))
    sliderSize=await precision.evaluate(n=>{
      const label=n.querySelector('.settings label'),input=n.querySelector('input')
      return {width:label.clientWidth,scroll:label.scrollWidth,margin:getComputedStyle(input).margin,track:input.clientWidth}
    })
    await sizes(precision,'precision')
    const slider=precision.locator('input[type=range]')
    const digits=precision.locator('select')
    const round=async (percent,digit)=>{
      const state=await precision.evaluate(n=>({
        readout:[...n.querySelectorAll('output b')].map(b=>b.textContent.replace(/\s+/g,'')),
        verdict:n.querySelector('output strong').textContent.trim(),
        value:n.querySelector('input').value, aria:n.querySelector('input').getAttribute('aria-valuetext'),
        cross:n.querySelector('[transform^="translate("]').getAttribute('transform'),
        circle:['cx','cy'].map(k=>Number(n.querySelector('circle').getAttribute(k)))
      }))
      const grid=digit?10000:1000
      const pixels=[3840,2160]
      const hundredths=[48400+14*percent,26200+12*percent]
      const ticks=hundredths.map((x,i)=>Math.round(x*grid/(100*pixels[i])))
      const origin=hundredths.map(x=>x/100)
      const back=ticks.map((n,i)=>n*pixels[i]/grid)
      const saved=ticks.map(n=>(n*1000/grid).toFixed(digit))
      const ok=back[0]>=484&&back[1]>=262&&back[0]<=498&&back[1]<=274
      ensure(state.value===String(percent)&&state.aria===percent+'%',state)
      ensure(state.verdict.startsWith(ok?'命中':'未命中'),state)
      const pair=a=>'('+a.join(',')+')'
      ensure(state.readout.join(';')===[pair(origin),pair(saved),pair(back)].join(';'),{percent,digit,state,origin,saved,back})
      ensure(state.cross==='translate('+back.join(' ')+')'&&pair(state.circle)===pair(origin),state)
      return ok
    }
    await round(10,0)
    await slider.focus()
    await p.keyboard.press('ArrowRight')
    await round(11,0)
    await digits.selectOption('1')
    await precision.locator('button').tap()
    await round(10,0)
    for(const d of [0,1]){
      await digits.selectOption(String(d))
      for(let x=0;x<=50;x++){
        await slider.fill(String(x))
        points.push([d,x,await round(x,d)])
      }
    }
    await precision.locator('button').tap()
    await round(10,0)
    await follow('labs/crop-coordinates','crop-to-original')
    const crop=p.locator('main .crop-lab')
    const sel=crop.locator('select')
    for(const rule of ['half','closed']){
      await sel.nth(2).selectOption(rule)
      for(let i=0;i<4;i++){
        await sel.nth(0).selectOption(String(i))
        for(let j=0;j<4;j++){
          await sel.nth(1).selectOption(String(j))
          const buttons=crop.locator('.crop-steps button')
          const stages=await buttons.count()
          const summary=clean(await crop.locator('.crop-summary').textContent())
          ensure(summary.includes('有'+(rule==='half'?'4':'6')+'/16次命中')&&summary.includes('3/4张图'),summary)
          const verdict=clean(await crop.locator('.crop-answer').textContent())
          if(i===0&&j===3)ensure(verdict.includes('(630,180)')&&verdict.includes(rule==='half'?'未命中。':'，命中。'),verdict)
          for(let k=0;k<stages;k++){
            await buttons.nth(k).click()
            ensure(clean(await crop.locator('.crop-answer').textContent())===verdict,[i,j,k])
          }
          meter.push([rule,i,j,stages,verdict])
        }
      }
    }
    await follow('papers/glimmer-grounding','point-precision')
    await go('papers/mistral-ocr#two-votes')
    await follow('labs/document-blocks','combine-regions')
    const notice=p.locator('main .document-blocks')
    const controls=notice.locator('select')
    for(const i of [0,1]){
      await controls.nth(0).selectOption(String(i))
      for(const region of ['header','title','day','time','table']){
        await controls.nth(1).selectOption(region)
        const words=clean(await notice.locator('.transcription').textContent())
        const missing=['time','day'].includes(region)
        ensure(words.includes('没有收到词框')===missing,words)
        if(['time','table'].includes(region))ensure(words.includes(i?'20:00':'18:00'),words)
        if(region==='title'&&i===1)ensure(words.includes('GOLDHALL'),words)
        regions.push([i,region,words])
      }
    }
    for (const [id,marker] of Object.entries({reference:'均通过',missing_confidence:'10块缺少分数',
      swapped_roles:'0:header、0:title',wrong_page:'1:title',column_order:'0:day、0:time',
      lost_colspan:'0:table',wrong_time:'1:time',missing_title:'提交9/10块'})){
      await controls.nth(2).selectOption(id)
      const actual=clean(await notice.locator('.case-result').textContent())
      ensure(actual.includes(marker),[id,actual])
      regions.push([id,actual])
    }
    await follow('papers/mistral-ocr','two-votes')
    for(const [part,anchor] of [['10','box-order'],['15','answer-denominators']]){
      await go('papers/hunyuan-ocr'+part+'#'+anchor)
      ensure(await p.locator('main #'+anchor).count()===1,anchor)
      for(const width of [320,1280]){
        await p.setViewportSize({width,height:1350})
        const overflow=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
        ensure(overflow<=1,[width,overflow,part])
      }
    }
    for(const [source,other,anchor] of [['minimax-speech','bge-m3','query-weights'],['bge-m3','minimax-speech','weights']]){
      await go('papers/'+source)
      await follow('papers/'+other,anchor)
    }
    await go('models/smolvlm')
    await follow('labs/crop-coordinates','crop-to-original')
    await go('labs/crop-coordinates#沿着裁切顺序换算一次')
    ensure(await p.locator('main [id="沿着裁切顺序换算一次"]').count()===1,'legacy link')
    await go('course/10-finetuning/lora-low-rank-updates#packed-input-rank')
    const table=p.locator('main #packed-input-rank').locator('xpath=following-sibling::table[1]')
    const text=clean(await table.textContent())
    ensure(['131,072','65,536','120,832'].every(x=>text.includes(x)),text)
    ensure(clean(await p.locator('main').textContent()).includes('17,891,328'),'LoRA total')
  }finally{await context.close()}
  return {slider:sliderSize,errors,pictures,shapes,moves,history,points,meter,regions,links}
}
