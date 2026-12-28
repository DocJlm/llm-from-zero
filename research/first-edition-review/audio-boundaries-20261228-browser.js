async page=>{
  const {base,folder}=__CONFIG__
  const context=await page.context().browser().newContext({viewport:{width:390,height:1150},hasTouch:true,acceptDownloads:true,reducedMotion:'reduce',locale:'zh-CN'})
  const errors=[],saved=[],chime=[],people=[],frames=[]
  const same=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(JSON.stringify([a,b]))}
  try{
    const p=await context.newPage()
    p.setDefaultTimeout(11000)
    p.on('pageerror',e=>errors.push(e.message.slice(0,150)))
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,150))})
    p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('external')})
    p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
    const open=async (slug,cls)=>{
      await p.goto(base+'zh-cn/labs/'+slug,{waitUntil:'networkidle'})
      const el=p.locator('main .'+cls)
      await el.waitFor()
      same(await p.locator('main .katex-error').count(),0)
      return el
    }
    const numbers=async el=>(await el.textContent()).match(/\d+/g).map(Number)
    const codec=await open('codec-packing','codec-lab')
    const menus=codec.locator('select')
    for(const mode of ['rank','fields']){
      await menus.nth(1).selectOption(mode)
      for(const n of [0,1,2,7,8,13,25,125]){
        await menus.nth(0).selectOption(String(n))
        same(await menus.nth(2).isDisabled(),n===0)
        for(const value of n?[0.01,0.02,0.2,-0.02,-0.2]:[null]){
          if(n)await menus.nth(2).selectOption(String(value))
          // Pace the UI requests. An unpaced loop stopped receiving download events.
          if(saved.length)await p.waitForTimeout(1200)
          const [download]=await Promise.all([p.waitForEvent('download'),codec.getByRole('button',{name:'保存这组编号'}).click()])
            .catch(e=>{throw Error(JSON.stringify({n,mode,value,count:saved.length,error:e.message}))})
          const name=download.suggestedFilename()
          same(name,'codec-'+mode+'-'+n+'.bin')
          const file='saved-'+saved.length+'.bin'
          await download.saveAs(folder+'/'+file)
          await download.delete()
          const payload=await numbers(codec.locator('.codec-result p').nth(1))
          const prefix=await codec.locator('.codec-result code').textContent()
          const first=n?(await numbers(codec.locator('.codec-result p').nth(0)))[0]:null
          saved.push({mode,n,value,file,name,payload,prefix,first})
        }
      }
    }
    const bell=await open('chime-blocks','chime-lab')
    const a=bell.locator('select')
    for(let i=0;i<8;i++){
      await a.first().selectOption({index:i})
      const key=await a.first().inputValue()
      for(const mode of ['chat','transcribe']){
        await a.last().selectOption(mode)
        const wav=await bell.locator('audio').evaluateAll(nodes=>nodes.map(n=>n.src.split('/').pop()))
        const requests=await bell.locator('.chime-result p').evaluateAll(nodes=>nodes.slice(1).map(n=>n.textContent.match(/\d+/g).map(Number)))
        chime.push({key,mode,wav,requests})
      }
    }
    const sp=await open('speaker-assignment','speaker-lab')
    const s=sp.locator('select')
    for(let i=0;i<8;i++){
      await s.first().selectOption({index:i})
      const key=await s.first().inputValue()
      const options=await s.last().locator('option').count()
      for(let j=0;j<options;j++){
        await s.last().selectOption({index:j})
        const cells=await sp.locator('.costs td.picked').allTextContents()
        people.push({key,j,cells:cells.map(Number),result:await numbers(sp.locator('.speaker-result'))})
      }
    }
    const phi=await open('audio-frame-ledger','frame-ledger')
    for(const k of ['a','b']){
      await phi.locator('select').first().selectOption(k)
      await phi.getByRole('button',{name:'查看最后一组'}).click()
      frames.push({k,samples:await numbers(phi.locator('.frame-samples')),
        totals:await numbers(phi.locator('.frame-totals')),range:await numbers(phi.locator('.frame-range'))})
    }
    return {errors,saved,chime,people,frames}
  } finally {await context.close()}
}
