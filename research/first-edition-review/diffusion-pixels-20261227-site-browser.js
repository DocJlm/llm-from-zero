async page => {
  const {base,folder,upload,pasted,baseline} = __CONFIG__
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
      const info={width,font,touch,slots:[],requests:[]}
      const root=base+'zh-cn/'
      const main=p.locator('main .vp-doc')
      const card=main.getByRole('region',{name:'核对下载文件'})
      const press=async el=>touch?await el.tap():await el.press('Enter')
      const choose=async (box,name)=>press(box.getByRole('button',{name,exact:true}))
      const show=async (el,match)=>{
        await el.waitFor()
        await el.getByText(match,{exact:false}).first().waitFor({timeout:8000})
        const spill=await el.evaluate(t=>Math.max(document.documentElement.scrollWidth-innerWidth,
          ...[t,...t.querySelectorAll('button,.track,.reading,.request,.jump,summary,.digits,.examples')].map(x=>x.scrollWidth-x.clientWidth)))
        check(spill<=1,[width,match,spill])
      }
      const shot=async (el,label)=>{
        const file=label+'-'+width+'.png'
        const height=Math.max(940,Math.ceil((await el.boundingBox()).height)+240)
        await p.setViewportSize({width,height})
        await p.waitForTimeout(360)
        await el.evaluate(t=>t.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(420)
        await el.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({file,width})
        await p.setViewportSize({width,height:940})
        await p.waitForTimeout(360)
      }
      let checking=false
      p.on('request',r=>{
        if (!checking || !/^https?:/.test(r.url()))return
        const url=new URL(r.url())
        check(url.origin===new URL(base).origin && !url.search, 'unplanned network destination')
        info.requests.push([r.method(),r.resourceType(),url.pathname.split('/').pop()])
      })
      await p.goto(root+'resources/#check-lab-zip')
      await card.waitFor()
      const prefs=p.getByRole('button',{name:'阅读设置',exact:true})
      await prefs.waitFor()
      if(font===22){
        await prefs.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await prefs.click()
      }
      await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',font)
      await p.evaluate(()=>document.fonts.ready.then(()=>true))
      await p.waitForLoadState('networkidle')
      const target=card.locator('[data-diffusion-read]')
      if(!baseline)await ctx.setOffline(true)
      checking=true
      await card.locator('input[type=file]').setInputFiles(upload)
      await show(target,'第 2176 槽')
      const first=target.locator('.tiles img').first()
      await first.evaluate(img=>img.decode())
      info.file=await first.evaluate(img=>img.naturalWidth===128 && img.naturalHeight===32)
      if(!baseline)check(await first.evaluate(img=>img.src.startsWith('blob:')),'expected a local file URL')
      await choose(card,'粘贴摘要')
      await card.getByRole('textbox').fill(pasted.toUpperCase())
      await choose(card,'核对摘要')
      await show(target,'第 643 槽')
      if(!baseline){
        check(await target.locator('img').count()===0,'hash-only result fetched an image')
        await show(target,'只用摘要也能逐槽查分')
      }
      await show(target,'并列，不接受')
      info.hash=true
      await choose(card,'清空')
      await choose(card,'选择文件')
      await choose(card,'扩散末图')
      await show(target,'clean_9')
      check(await target.locator('.track').count()===2,'two fields')
      await show(target,'final')
      info.final=true
      await choose(card,'采样四连图')
      await show(target,'第 514 槽')
      await show(target,'最近模板变了')
      await target.locator('img').first().evaluate(img=>img.decode())
      await press(target.locator('details summary'))
      await show(target,'first_four[4, 2]')
      if(!baseline)check(await target.locator('img').first().evaluate(img=>img.src.startsWith('data:image/png;base64,')),'expected built-in PNG bytes')
      await show(target,'第 3 行')
      await p.waitForTimeout(400)
      checking=false
      info.offline=await p.evaluate(()=>!navigator.onLine)
      if(!baseline)await ctx.setOffline(false)
      await shot(target,'lookup')
      await press(target.locator('a.jump'))
      await p.waitForURL(root+'course/16-multimodal/latent-image-generation#pixel-rounding')
      const exercise=main.locator('[data-diffusion-read]')
      const verify=async (n,label)=>{
        await show(exercise,'第 '+n+' 槽')
        await show(exercise,label)
        const on=exercise.locator('.tiles [aria-pressed=true]')
        const box=await on.evaluate(b=>{
          const img=b.querySelector('img'),crop=b.querySelector('.crop')
          const r=crop.getBoundingClientRect(),s=img.getBoundingClientRect()
          return {slot:Number(b.textContent),ratio:s.width/r.width,offset:(r.left-s.left)/r.width,
            width:img.naturalWidth, height:img.naturalHeight}
        })
        check(box.slot===n && Math.abs(box.ratio-4)<.02 && Math.abs(box.offset-(n%128))<.02 &&
          box.width===128 && box.height===32,[width,n,box])
        info.slots.push(n)
      }
      await exercise.locator('.tiles img').first().evaluate(img=>img.decode())
      await verify(514,'最近模板变了')
      await shot(exercise,'compare')
      for (const n of [512,513,515]){
        await choose(exercise,'检查第 '+n+' 槽')
        await p.waitForTimeout(290)
        const overlay=p.locator('.viewer-container.viewer-in')
        if (await overlay.count()){
          info.unwantedViewer=(info.unwantedViewer||0)+1
          check(baseline,[width,n,'unexpected image viewer'])
          info.modalAt=n
          break
          // Baseline stops here. A revised build must reach every control with no overlay.
        }
        await verify(n,'超出半径')
      }
      if (baseline && info.modalAt) {
        info.controls=false
        visits.push(info)
        continue
      }
      await choose(exercise,'并列最近')
      await exercise.locator('img').first().evaluate(img=>img.decode())
      await verify(643,'并列，不接受')
      await choose(exercise,'通过但画错')
      await exercise.locator('img').first().evaluate(img=>img.decode())
      await verify(2,'接受，条件不符')
      await choose(exercise,'最近模板改变')
      await show(exercise,'第 514 槽')
      info.controls=true
      visits.push(info)
    }finally{await ctx.close()}
  }
  return {visits,errors,pictures}
}
