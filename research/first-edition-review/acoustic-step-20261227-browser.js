async page => {
  const {base,folder,pilot,book}=__CONFIG__
  const visits=[],pictures=[],errors=[]
  const ensure=(ok,note)=>{ if(!ok)throw Error(JSON.stringify(note)) }
  for(const [width,font] of [[320,22],[390,17],[768,22],[1280,17]]){
    const touch=width<500
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:940},colorScheme:font===22?'dark':'light',hasTouch:touch,reducedMotion:'reduce'
    })
    try {
      const p=await ctx.newPage()
      p.setDefaultTimeout(36000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,160)))
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,135))})
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().split('?')[0].slice(-98)])})
      let measuring=false
      const requests=[],states=[]
      p.on('request',r=>{if(measuring&&/^https?:/.test(r.url()))requests.push([r.method(),r.resourceType()])})
      const target='zh-cn/models/voxtral-tts#one-frame-eight-steps'
      const root=p.getByRole('region',{name:'一帧内的八次更新'})
      const press=el=>touch?el.tap():el.press('Enter')
      if (pilot) {
        await p.goto(base,{waitUntil:'networkidle'})
      } else {
        await p.goto(base+'zh-cn/papers/voxtral-tts',{waitUntil:'networkidle'})
        const link=p.locator('main a[href$="/models/voxtral-tts#one-frame-eight-steps"]').first()
        await press(link)
        await p.waitForURL('**/'+target)
        await p.waitForLoadState('networkidle')
      }
      await root.waitFor()
      await root.evaluate((el,val)=>el.style.setProperty('--ev-doc-font-size',val+'px'),font)
      const button=name=>root.getByRole('button',{name,exact:true})
      const slider=root.getByRole('slider',{name:'求解步数'})
      await root.scrollIntoViewIfNeeded()
      await p.evaluate(()=>document.fonts.ready)
      await p.waitForTimeout(420)
      await ctx.setOffline(true)
      measuring=true
      const observe=async (mode,n)=>{
        const change=[-11,11,0][mode]
        const row=await root.evaluate(el=>{
          const now=el.querySelector('.here').getBoundingClientRect()
          const box=el.querySelector('.plane').getBoundingClientRect()
          const labels=[...el.querySelectorAll('.tick,.grid-line span,.here')].map(e=>e.getBoundingClientRect())
          const overlap=labels.some((a,i)=>labels.slice(i+1).some(b=>Math.min(a.right,b.right)>Math.max(a.left,b.left)+.5&&Math.min(a.bottom,b.bottom)>Math.max(a.top,b.top)+.5))
          const options=[...el.querySelectorAll('button[aria-pressed=true]')]
          return {label:options.map(e=>e.innerText),n:Number(el.querySelector('input').value),
            text:el.querySelector('.readout strong').innerText,dx:(now.left+now.width/2-box.left)/box.width,
            dy:(now.top+now.height/2-box.top)/box.height,active:el.querySelectorAll('.here').length,
            count:el.querySelectorAll('.point').length,overlap,
            spill:Math.max(el.scrollWidth-el.clientWidth,document.documentElement.scrollWidth-innerWidth),
            font:getComputedStyle(el).fontSize,segment:el.querySelectorAll('.travel').length,
            hint:el.querySelector('[aria-live]').innerText}
        })
        const x=(32+n*change)/160
        ensure(row.label.length===1&&row.label[0]===['负速度','正速度','刚好抵消'][mode],row)
        ensure(row.n===n&&row.active===1&&row.count===9&&row.spill<=1&&!row.overlap,row)
        ensure(row.segment===Number(n>0)&&row.font===font+'px',row)
        ensure(Math.abs(row.dx-n/8)<.002&&Math.abs(row.dy-(.8-x)/1.2)<.002,row)
        ensure(row.text==='x = '+String(x).replace('-','−'),row)
        ensure(await button('上一步').isDisabled()===(n===0)&&await button('下一步').isDisabled()===(n===8),row)
        states.push({mode,n,x,spill:row.spill})
      }
      const shot=async name=>{
        const file=name+'-'+width+'.png'
        const height=Math.ceil((await root.boundingBox()).height)+280
        await p.setViewportSize({width,height:Math.max(940,height)})
        await root.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(360)
        await root.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({file,width})
        await p.setViewportSize({width,height:940})
        await p.waitForTimeout(300)
      }
      await observe(0,1)
      await shot('first')
      for(const [mode,label] of ['负速度','正速度','刚好抵消'].entries()){
        await press(button(label))
        await slider.press('Home')
        await observe(mode,0)
        for(let n=1;n<=8;n++){
          if(n===1||n===8)await press(button('下一步'))
          else await slider.press('ArrowRight')
          await observe(mode,n)
        }
        if(mode===0)await shot('last')
        await press(button('上一步'))
        await observe(mode,7)
      }
      await press(button('还原'))
      await observe(0,1)
      measuring=false
      ensure(!requests.length,requests)
      await ctx.setOffline(false)
      let zip,previous
      if(!pilot){
        await press(p.locator('main a[href$="/labs/codec-packing"]').last())
        await p.waitForURL('**/zh-cn/labs/codec-packing')
        await p.locator('main h1').waitFor()
        await p.goto(base+'zh-cn/resources/',{waitUntil:'networkidle'})
        const box=p.getByRole('region',{name:'核对下载文件'})
        await box.scrollIntoViewIfNeeded()
        await p.waitForTimeout(350)
        await ctx.setOffline(true)
        measuring=true
        await press(box.getByRole('button',{name:'粘贴摘要',exact:true}))
        previous=[]
        for(const old of book.retired){
          await box.locator('#zip-sha').fill(old)
          await press(box.getByRole('button',{name:'核对摘要',exact:true}))
          await box.locator('.identity.retired').waitFor()
          previous.push(await box.locator('.digest span').first().innerText())
          ensure(previous.at(-1)===old&&(await box.innerText()).includes(book.current),previous)
        }
        await press(box.getByRole('button',{name:'选择文件',exact:true}))
        await box.locator('input[type=file]').setInputFiles(book.file)
        await box.locator('.identity.current').waitFor()
        zip=await box.locator('.digest span').first().innerText()
        ensure(zip===book.current&&!requests.length,zip)
        measuring=false
        await ctx.setOffline(false)
      }
      visits.push({width,font,touch,requests,states,zip,previous,fromPaper:!pilot,toLab:!pilot})
    }finally{await ctx.close()}
  }
  return {visits,pictures,errors}
}
