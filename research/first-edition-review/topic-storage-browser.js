async page=>{
  const {site,mode,work}=__CONFIG__
  const errors=[],runs=[]
  const need=(ok,info)=>{if(!ok)throw Error(JSON.stringify(info))}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  const fourth='course/04-neural-networks/'
  const lesson=fourth+'checkpoints-and-resume#choose-and-resume'
  const audio='course/16-multimodal/audio-inputs#same-two-frames'
  const other=fourth+'validation-modes-and-regularization#change-neighbor'
  const slug='neural-networks-v1.zip'
  const settle=async()=>{
    await page.locator('main h1').first().waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await page.waitForTimeout(450)
  }
  const sizing=async target=>{
    const samples=[]
    for(const px of [16,19,22]){
      const value=await target.evaluate((el,px)=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',px+'px')
        const root=document.documentElement
        const overflow=[...el.querySelectorAll('button,.readout p')].filter(n=>n.scrollWidth>n.clientWidth+1)
        return {size:px,measured:getComputedStyle(document.querySelector('.vp-doc p')).fontSize,
          extent:root.scrollWidth,overflow:overflow.map(n=>n.innerText),box:el.getBoundingClientRect().width}
      },px)
      samples.push(value)
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
    return samples
  }
  const download=async label=>{
    const a=page.locator('main a[href$="/'+slug+'"]').first()
    const waiting=page.waitForEvent('download')
    await a.press('Enter')
    const dl=await waiting
    need(await dl.failure()===null && dl.suggestedFilename()===slug,label)
    const name=mode+'-'+label+'.zip'
    await dl.saveAs(work+'/'+name)
    return name
  }
  const go=async (link,to)=>{
    const marker=await page.evaluate(()=>performance.timeOrigin)
    await link.press('Enter')
    await page.waitForURL(site+to)
    await settle()
    return page.evaluate(marker=>{
      const h=document.getElementById(location.hash.slice(1))
      const rect=h.getBoundingClientRect()
      return {anchor:h.id,top:rect.top,visible:rect.top>38&&rect.bottom<innerHeight,
              focused:h===document.activeElement,clientRoute:performance.timeOrigin===marker}
    },marker)
  }
  for (const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await page.goto(site+lesson,{waitUntil:'domcontentloaded',timeout:60000})
    await settle()
    const widget=page.getByRole('region',{name:'分类器的验证与续训记录'})
    const slider=widget.getByRole('slider')
    const copy=widget.getByRole('button',{name:'入选时复制'})
    const ref=widget.getByRole('button',{name:'只留引用'})
    const snap=async()=>widget.evaluate(el=>({
      step:Number(el.querySelector('input').value),
      rows:[...el.querySelectorAll('dd')].map(n=>n.innerText.trim()),
      pressed:[...el.querySelectorAll('button')].map(n=>n.getAttribute('aria-pressed')),
      chosen:[...el.querySelectorAll('.series span')].findIndex(n=>n.classList.contains('chosen'))+1,
      visible:el.querySelectorAll('.series .visible').length,
      output:el.querySelector('.readout').innerText.replace(/\s+/g,' ').trim(),
      percent:parseFloat(el.querySelector('.distance span').style.width)
    }))
    const initial=await snap()
    const dimensions=await sizing(widget)
    const images=[]
    const shoot=async label=>{
      const path=mode+'-'+width+'-'+label+'.png'
      await widget.screenshot({path:work+'/'+path})
      images.push(path)
    }
    await shoot('copy')
    await ref.press('Enter')
    const delayed=await snap()
    await shoot('delayed')
    const trials=[]
    for (const [button,label] of [[ref,'ref'],[copy,'copy']]) {
      await button.press('Space')
      await slider.press('Home')
      for(let t=1;t<=48;t++){
        if(t>1)await slider.press('ArrowRight')
        if(width===390||[1,2,4,10,11,13,17,48].includes(t))trials.push({label,...await snap()})
      }
    }
    const files=[await download(width+'-training')]
    await page.goto(site+fourth+'validation-modes-and-regularization',{waitUntil:'domcontentloaded',timeout:60000})
    await settle()
    const toAudio=await go(page.locator('main a[href$="#same-two-frames"]').first(),audio)
    const h=page.locator('main #same-two-frames')
    const table=await h.evaluate(el=>{
      let next=el.nextElementSibling
      while(next && !next.matches('table') && !next.querySelector('table'))next=next.nextElementSibling
      const t=next.matches('table')?next:next.querySelector('table')
      return [...t.querySelectorAll('tbody tr')].map(tr=>[...tr.cells].map(c=>c.innerText.trim()))
    })
    const audioSize=await sizing(page.locator('main .vp-doc').first())
    const code=await page.locator('main pre code').filter({hasText:'padding_check.py'}).first().textContent()
    files.push(await download(width+'-audio'))
    const toFourth=await go(page.locator('main a[href$="#change-neighbor"]').first(),other)
    runs.push({width,initial,delayed,dimensions,images,trials,files,toAudio,table,audioSize,code,toFourth})
  }
  return {errors,runs}
}
