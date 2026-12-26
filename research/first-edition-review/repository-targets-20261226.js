async page=>{
  const {base,pages,archive,samples,out}=__CHECK__
  const errors=[],visits=[],pictures=[]
  const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(JSON.stringify({a,b}))}
  const require=(ok,info)=>{if(!ok)throw Error(JSON.stringify(info))}
  for(const [width,size] of [[320,22],[390,17],[1280,17]]){
    const ctx=await page.context().browser().newContext({viewport:{width,height:940},colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(17500)
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,160))})
      p.on('pageerror',e=>errors.push(e.message.slice(0,160)))
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(0,128)])})
      for(const [i,entry] of pages.entries()){
        await p.goto(base+'zh-cn/course/12-training-systems/'+entry.slug)
        const article=p.locator('main .vp-doc').first()
        await article.waitFor()
        await p.waitForTimeout(450)
        if(size===22&&i===0){
          const settings=p.getByRole('button',{name:'阅读设置',exact:true})
          await settings.click()
          await p.getByRole('slider',{name:/字号/}).press('End')
          await settings.click()
        }
        await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',size)
        await p.evaluate(()=>document.fonts.ready.then(()=>true))
        const summary=p.locator('details.source-list summary').first()
        await summary.scrollIntoViewIfNeeded()
        if(!(await summary.evaluate(s=>s.parentElement.open)))await summary.press('Enter')
        const text=await article.innerText()
        require(text.includes(entry.example),entry)
        const reader=[]
        for(const {file,count} of entry.refs){
          const target='https://github.com/DocJlm/llm-from-zero/blob/main/'+file
          const anchors=p.locator('a[href="'+target+'"]')
          eq(await anchors.count(),count)
          for(const a of await anchors.all()){
            await a.scrollIntoViewIfNeeded()
            await a.focus()
            const link=await a.evaluate(a=>{
              const r=a.getBoundingClientRect()
              return {text:a.innerText,left:r.left,right:r.right,focus:a===document.activeElement}
            })
            require(link.text&&link.left>=-1&&link.right<=width+1&&link.focus,link)
            reader.push(link.text)
          }
        }
        const pack=p.locator('main a[href$="/training-systems.zip"]').first()
        const received=await pack.evaluate(async a=>{
          const r=await fetch(a.href)
          const buf=await r.arrayBuffer()
          const hash=await crypto.subtle.digest('SHA-256',buf)
          return [r.status,buf.byteLength,Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')]
        })
        eq(received,[200,archive.bytes,archive.sha256])
        const overflow=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
        require(overflow<=1,overflow)
        visits.push({width,size,slug:entry.slug,reader,received,overflow})
        if(i!==1)continue
        const panel=p.locator('.training-rates')
        const detail=panel.locator('details')
        await detail.locator('summary').press('Space')
        for(const id of ['reference','replay']){
          if(id==='replay')await panel.locator('input[value="reference"]').press('ArrowRight')
          eq(await panel.locator('input:checked').inputValue(),id)
          const all=await panel.locator('.samples span').allTextContents()
          eq(all,['T4','T8'].flatMap(k=>samples[id][k].map(n=>(n/1e6).toFixed(4))))
          const values=await panel.locator('.measure span').allTextContents()
          eq(values,['reference','replay'].indexOf(id)===0?['642.33','674.66','5138.65','10794.62']:['346.95','293.76','2775.60','4700.13'])
        }
        await detail.locator('summary').press('Enter')
        await detail.locator('summary').press('Shift+Tab')
        await p.waitForTimeout(320)
        const hit=await panel.evaluate(panel=>{
          const tab=document.activeElement
          const input=panel.querySelector('input:checked')
          const box=input.getBoundingClientRect()
          const x=box.left+box.width/2,y=box.top+box.height/2
          const receives=document.elementFromPoint(x,y)
          return {checked:tab===input,visible:receives===input,top:box.top,height:box.height,
            owner:receives?.className||receives?.tagName||null}
        })
        require(hit.checked,hit)
        await p.keyboard.press('ArrowLeft')
        eq(await panel.locator('input:checked').inputValue(),'reference')
        await p.keyboard.press('ArrowRight')
        eq(await panel.locator('input:checked').inputValue(),'replay')
        const h=Math.ceil((await panel.boundingBox()).height)
        await p.setViewportSize({width,height:Math.max(940,h+320)})
        await panel.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(260)
        for(const input of await panel.locator('label').all()){
          await input.click()
          require(await input.locator('input').isChecked(),'switch via label')
        }
        const file='rates-'+width+'.png'
        await panel.screenshot({path:out+'/'+file,animations:'disabled'})
        pictures.push({width,size,file,hit})
        await p.setViewportSize({width,height:940})
      }
    }finally{await ctx.close()}
  }
  return {visits,pictures,errors}
}
