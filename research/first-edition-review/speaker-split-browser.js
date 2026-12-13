async page=>{
  const {site,mode,work}=__CONFIG__
  const errors=[],runs=[]
  const need=(ok,info)=>{if(!ok)throw Error(JSON.stringify(info))}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  const math='course/03-math-ml/data-splits-and-generalization'
  const lab='labs/document-splits#new-speaker'
  const audio='course/16-multimodal/audio-inputs#same-two-frames'
  const slug='speaker-split.zip'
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
        const overflow=[...el.querySelectorAll('button,.speaker,.who,.clip,.ticks,.pair,.toolbar,.result,.legend')].filter(n=>n.scrollWidth>n.clientWidth+1)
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
    await page.waitForURL(site+to,{timeout:60000})
    await page.locator('main #'+to.split('#')[1]).waitFor({state:'visible',timeout:60000})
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

    await page.goto(site+math,{waitUntil:'domcontentloaded',timeout:60000})
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__)
    await settle()
    const toLab=()=>go(page.locator('main a[href$="document-splits#new-speaker"]').first(),lab)
    const fromMath=await toLab()
    const zone=page.getByRole('region',{name:'十句朗读的划分'})
    const button=name=>zone.getByRole('button',{name})
    const person=button('按人分'),sentence=button('按句分'),change=button('换个顺序')
    const images=[],states=[]
    const capture=async (index,shot=false)=>{
      const sizes=await sizing(zone)
      const view=await zone.evaluate(el=>{
        const one=q=>el.querySelector(q)
        const theme=getComputedStyle(el)
        const luminance=color=>{
          const rgb=color.match(/^rgb\((\d+), (\d+), (\d+)\)$/)
          if(!rgb)throw Error(color)
          return rgb.slice(1).map(n=>Number(n)/255).map(n=>n<=.04045?n/12.92:((n+.055)/1.055)**2.4)
            .reduce((sum,n,i)=>sum+n*[.2126,.7152,.0722][i],0)
        }
        const contrast=n=>{
          let bg=n
          while(getComputedStyle(bg).backgroundColor==='rgba(0, 0, 0, 0)')bg=bg.parentElement
          const a=luminance(getComputedStyle(n).color)
          const b=luminance(getComputedStyle(bg).backgroundColor)
          return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)
        }
        const contrastRatios=[...el.querySelectorAll('button,.legend span,.clip,.who,.result b,.result span')].map(contrast)
        const tiles=[...el.querySelectorAll('.clip')].map(c=>{
          const style=getComputedStyle(c)
          return {
            id:c.dataset.clip,valid:c.classList.contains('valid'),label:c.getAttribute('aria-label'),
            text:c.innerText.trim(),frames:c.querySelectorAll('.ticks i').length,
            drawn:[...c.querySelectorAll('.ticks i')].every(t=>t.offsetWidth>0&&t.offsetHeight>0),
            colors:[style.color,style.backgroundColor]
          }
        })
        return {
          minContrast:Math.min(...contrastRatios),checkedColors:contrastRatios.length,
          seed:one('.seed').innerText,pressed:[...el.querySelectorAll('button[aria-pressed]')].map(b=>b.ariaPressed),
          buttons:[...el.querySelectorAll('button')].map(b=>b.offsetHeight),dark:document.documentElement.classList.contains('dark'),
          status:one('[role=status]').innerText.split('\n').filter(Boolean),tiles,
          palette:['--ink','--light','--accent','--warm'].map(k=>theme.getPropertyValue(k).trim())
        }
      })
      states.push({index,sizes,...view})
      if(shot){
        const name=mode+'-'+width+'-'+index+'.png'
        await zone.screenshot({path:work+'/'+name})
        images.push(name)
      }
    }
    await capture(0,true)
    await person.press('Enter')
    await capture(1,true)
    await change.press('Space')
    await capture(2)
    await sentence.press('Space')
    await capture(3)
    await change.press('Enter')
    await capture(4)
    const file=await download(width)
    const table=await page.locator('main #speaker-counts').evaluate(el=>{
      let next=el.nextElementSibling
      while(next && !next.matches('table') && !next.querySelector('table'))next=next.nextElementSibling
      const t=next.matches('table')?next:next.querySelector('table')
      return [...t.querySelectorAll('tbody tr')].map(r=>[...r.cells].map(c=>c.innerText.trim()))
    })
    await person.press('Space')
    await change.press('Space')
    const toAudio=await go(page.locator('main a[href$="audio-inputs#same-two-frames"]').first(),audio)
    const fromAudio=await toLab()
    await capture(5)
    runs.push({width,images,fromMath,fromAudio,toAudio,file,table,states})
  }
  return {errors,runs}
}
