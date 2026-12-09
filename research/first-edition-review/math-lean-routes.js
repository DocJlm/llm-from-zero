async page=>{
  const {root,rows,width,theme}=__CONFIG__
  const errors=[],checks=[]
  let current
  page.on('pageerror',e=>errors.push([current,e.message]))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push([current,m.text()])})
  await page.setViewportSize({width,height:864})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  for (const [slug,size,next,other] of rows){
    current=slug
    await page.goto(root+slug,{waitUntil:'domcontentloaded'})
    await page.waitForFunction(()=>document.documentElement.style.getPropertyValue('--ev-doc-font-size')!=='')
    const origin=await page.evaluate(()=>performance.timeOrigin)
    for(const [key,expected,spa] of [[slug,size,false],[next,other,true]]){
      current=key
      if(spa){
        await page.evaluate(href=>{
          const a=document.createElement('a')
          a.href=href
          document.body.append(a)
          a.click()
          a.remove()
        },root+key)
        await page.waitForURL(root+key)
        await page.waitForFunction(n=>document.querySelectorAll('main .katex-mathml').length===n,expected)
      }
      const result=await page.evaluate(async({key,spa,origin})=>{
        const src=await (await fetch(location.href)).text()
        const ssr=new DOMParser().parseFromString(src,'text/html')
        const collect=doc=>[...doc.querySelectorAll('main span.katex')].map(el=>
          (el.parentElement.classList.contains('katex-display')?el.parentElement:el).outerHTML)
        const a=collect(ssr),b=collect(document)
        const wrong=a.flatMap((s,i)=>s!==b[i]?[i]:[])
        const prefix='zh-cn_'+key.replaceAll('/','_')+'.md.'
        const script=performance.getEntriesByType('resource').some(r=>{
          const file=r.name.split('/').at(-1)
          return file.startsWith(prefix)&&file.endsWith('.js')&&file.endsWith('.lean.js')!==spa
        })
        const h=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(b)))
        return {key,spa,script,stable:performance.timeOrigin===origin,ssr:a.length,count:b.length,wrong,
          hash:[...new Uint8Array(h)].map(n=>n.toString(16).padStart(2,'0')).join('')}
      },{key,spa,origin})
      checks.push(result)
      if(result.count!==expected||result.ssr!==expected||result.wrong.length||!result.stable||!result.script)
        return {checks,errors,failed:result}
    }
  }
  return {checks,errors,browser:await page.evaluate(()=>navigator.userAgent)}
}
