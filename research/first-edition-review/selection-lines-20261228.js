async page=>{
  const {base,folder,css}=__CONFIG__
  const ctx=await page.context().browser().newContext({viewport:{width:320,height:1200},hasTouch:true,reducedMotion:'reduce',locale:'zh-CN'})
  const checks=[],errors=[]
  try {
    const p=await ctx.newPage()
    p.on('pageerror',e=>errors.push(e.message.slice(0,120)))
    p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,120))})
    p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
    for(const [key,slug,box,part] of [
      ['RepairWeights','papers/devstral-agents','.repair-weights','.metric span'],
      ['GalleryLabelLab','labs/gallery-labels','.gallery-groups','.merged']
    ]){
      await p.goto(base+'zh-cn/'+slug,{waitUntil:'networkidle'})
      const panel=p.locator('main '+box)
      if(key==='GalleryLabelLab'){
        await panel.locator('summary').click()
        await panel.locator('button').last().click()
      }else await panel.locator('button').first().click()
      const snapshot=()=>panel.locator(part).evaluateAll(elements=>elements.map(el=>{
        const lines={}
        const node=el.firstChild,range=document.createRange()
        for(let i=0;i<node.length;i++){
          range.setStart(node,i);range.setEnd(node,i+1)
          const y=Math.round(range.getBoundingClientRect().top)
          lines[y]=(lines[y]||'')+node.textContent[i]
        }
        return {lines:Object.values(lines).map(x=>x.trim()).filter(Boolean),spill:el.scrollWidth-el.clientWidth}
      }))
      for(const width of [320,390,768,1280])for(const font of [17,22]){
        await p.setViewportSize({width,height:1200})
        await p.evaluate(async font=>{
          document.documentElement.style.setProperty('--ev-doc-font-size',font+'px')
          document.documentElement.classList.toggle('dark',font===22)
          await document.fonts.ready
        },font)
        const before=await snapshot()
        const style=await p.addStyleTag({content:(key==='GalleryLabelLab'?'' :box+' ')+css[key]})
        const after=await snapshot()
        const file=width===320&&font===22?'fix-'+key+'.png':null
        if(file)await panel.locator(key==='RepairWeights'?'.pair':'.merged').screenshot({path:folder+'/'+file,animations:'disabled'})
        checks.push({key,width,font,before,after,file})
        await style.evaluate(el=>el.remove())
      }
    }
    return {checks,errors}
  }finally{await ctx.close()}
}
