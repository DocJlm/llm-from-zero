async page=>{
  const {base,work,pages,mode}=__CONFIG__
  const errors=[],visits=[]
  page.on('pageerror',e=>errors.push(e.message.slice(0,260)))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,260))})
  await page.addInitScript(()=>{
    const writes=[]
    Object.defineProperty(window,'__payloads',{value:writes})
    Object.defineProperty(navigator,'clipboard',{value:Object.freeze({writeText:async s=>{writes.push(s)}})})
    Object.defineProperty(document,'execCommand',{value:()=>{throw Error('unexpected fallback')}})
  })
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:850})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    for(const item of pages){
      const visit=await page.goto(base+'zh-cn/'+item.path,{waitUntil:'domcontentloaded'})
      if(!visit.ok()||!page.url().startsWith(base)) throw Error(item.path)
      await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__)
      await page.evaluate(()=>document.fonts.ready.then(()=>true))
      const block=page.locator('main div[class*="language-"] > button.copy').nth(item.index)
      await block.waitFor({state:'attached'})
      const info=await block.evaluate(button=>{
        const holder=button.parentElement
        const pre=holder.querySelector('pre')
        if(!Object.hasOwn(navigator,'clipboard')||!Object.hasOwn(document,'execCommand'))throw Error('stub')
        const result={visible:button.getClientRects().length>0,scroll:pre.scrollWidth-pre.clientWidth}
        pre.scrollLeft=pre.scrollWidth
        result.reachesEnd=Math.abs(pre.scrollLeft-result.scroll)<=1
        pre.scrollLeft=0
        holder.scrollIntoView({block:'center',behavior:'instant'})
        return result
      })
      await page.waitForTimeout(230)
      await block.focus()
      await page.waitForTimeout(250)
      const state=await block.evaluate(button=>{
        const r=button.getBoundingClientRect()
        const css=getComputedStyle(button)
        return {keyboard:document.activeElement===button,opacity:Number(css.opacity),inPage:r.left>=-1&&r.right<=innerWidth+1,
          outline:css.outlineStyle,screen:document.documentElement.scrollWidth,
          hit:document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.closest('button')===button,
          dark:document.documentElement.classList.contains('dark')}
      })
      await page.keyboard.press('Enter')
      await page.waitForFunction(()=>window.__payloads.length===1,null,{timeout:4000})
      const receipt=await block.evaluate(async button=>{
        const payload=window.__payloads[0]
        const raw=new TextEncoder().encode(payload)
        return {copied:button.classList.contains('copied'),bytes:raw.length,
                trailing:payload.match(/\n*$/)[0].length,
                sha:Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),
                  n=>n.toString(16).padStart(2,'0')).join('')}
      })
      const name=mode+'-copy-'+item.id+'-'+width+'.png'
      await page.waitForTimeout(180)
      await page.screenshot({path:work+'/'+name})
      visits.push({width,id:item.id,name,...info,...state,...receipt})
    }
  }
  return {visits,errors}
}
