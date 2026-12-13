async page=>{
  const {base,cases}=__CONFIG__
  const errors=[],writes=[]
  page.on('pageerror',e=>errors.push(e.message.slice(0,220)))
  page.on('console',m=>{
    if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,220))
  })
  await page.addInitScript(()=>{
    const capture=[]
    Object.defineProperty(window,'__copyChecks',{value:capture})
    const stub=Object.freeze({writeText:async text=>{capture.push(String(text))}})
    Object.defineProperty(navigator,'clipboard',{value:stub})
    Object.defineProperty(document,'execCommand',{value:()=>{throw Error('unexpected fallback')}})
  })
  await page.setViewportSize({width:1080,height:780})
  await page.emulateMedia({reducedMotion:'reduce'})
  for(const row of cases){
    const response=await page.goto(base+'zh-cn/'+row.path,{waitUntil:'domcontentloaded',timeout:45000})
    if(!response||!response.ok()||!page.url().startsWith(base))throw Error('route '+row.id)
    await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
    const verified=await page.evaluate(async()=>{
      const buttons=[...document.querySelectorAll('main div[class*="language-"] > button.copy')]
      const results=[]
      const digest=async s=>{
        const buf=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s))
        return Array.from(new Uint8Array(buf),n=>n.toString(16).padStart(2,'0')).join('')
      }
      if(!Object.hasOwn(navigator,'clipboard')||!Object.hasOwn(document,'execCommand')) throw Error('stub')
      for(const button of buttons){
        const text=button.parentElement.querySelector('pre code').textContent
        const n=window.__copyChecks.length
        button.click()
        await Promise.resolve()
        await Promise.resolve()
        if(window.__copyChecks.length!==n+1)throw Error('missing or duplicate writes')
        results.push({text:await digest(text),copied:await digest(window.__copyChecks[n]),
          feedback:button.classList.contains('copied'),title:button.title})
      }
      return results
    })
    writes.push({id:row.id,results:verified})
  }
  return {errors,writes}
}
