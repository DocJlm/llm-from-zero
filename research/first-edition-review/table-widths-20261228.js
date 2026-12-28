async page=>{
  const {folder,base,ids}=__CONFIG__
  const rows=[],shots=[],errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
  await page.goto(base,{waitUntil:'networkidle'})
  for(const width of [320,390,768,1280])for(const font of [17,22]){
    await page.setViewportSize({width,height:1200})
    await page.evaluate(async f=>{
      document.documentElement.style.setProperty('--ev-doc-font-size',f+'px')
      document.documentElement.classList.toggle('dark',f===22)
      await document.fonts.ready
      await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))
    },font)
    for(const id of ids){
      const head=page.locator('main #'+id)
      const stats=await head.evaluate(h=>{
        const blocks=[]
        for(let s=h.nextElementSibling;s&&!/^H[1-3]$/.test(s.tagName);s=s.nextElementSibling){
          if(!s.matches('table,.katex-block'))continue
          const t=s.querySelector('.katex-display')||s
          s.classList.add('readable-'+h.id)
          blocks.push({width:t.clientWidth,content:t.scrollWidth,
            cells:[...s.querySelectorAll('th,td')].filter(c=>c.scrollWidth>c.clientWidth+1).length})
        }
        return {blocks,overflow:document.documentElement.scrollWidth-innerWidth,errors:document.querySelectorAll('.katex-error').length}
      })
      if(stats.overflow>1||stats.errors||!stats.blocks.length||stats.blocks.some(s=>s.cells||s.content>s.width+1))
        throw Error(JSON.stringify({id,width,font,stats}))
      rows.push({width,font,id,...stats})
      if(width===320&&font===22){
        const items=page.locator('main .readable-'+id)
        for(let i=0;i<stats.blocks.length;i++){
          const file=id+'-'+i+'.png'
          await items.nth(i).screenshot({path:folder+'/'+file,animations:'disabled'})
          shots.push(file)
        }
      }
    }
  }
  return {rows,shots,errors}
}
