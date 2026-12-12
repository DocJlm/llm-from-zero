async page=>{
  const {root,folder,mode}=__CONFIG__
  const results=[]
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  for(const theme of ['light','dark']){
    await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
    await page.goto(root+'labs/script-state#choose-word')
    const app=page.locator('main .script-state')
    await app.waitFor()
    await page.waitForTimeout(600)
    const measure=()=>app.evaluate(el=>{
      const pixels=color=>{
        const rgb=color.match(/[\d.]+/g).map(Number)
        if(rgb.length===3)rgb.push(1)
        if(!color.startsWith('rgb')||rgb.length!==4)throw Error(color)
        return rgb
      }
      const composite=([r,g,b,a],bg)=>[r,g,b].map((v,i)=>v*a+bg[i]*(1-a))
      const light=rgb=>rgb.map(n=>n/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
        .reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0)
      const texts={}
      for(const selector of ['label','select','.line span:not(.token)','.token','.gloss','.read','.tile:not(.won,.skipped)',
                              '.won','.skipped','.report p','.report strong','.slot','.reply','button:not(.reset)','.reset']){
        const node=el.querySelector(selector)
        if(!node)continue
        const layers=[]
        for(let n=node;n;n=n.parentElement){
          const rgba=pixels(getComputedStyle(n).backgroundColor)
          layers.push(rgba)
          if(rgba[3]===1)break
        }
        const bg=layers.reverse().reduce((v,layer)=>composite(layer,v),[255,255,255])
        const fg=composite(pixels(getComputedStyle(node).color),bg)
        const ratio=(Math.max(light(bg),light(fg))+.05)/(Math.min(light(bg),light(fg))+.05)
        texts[selector]={fg:fg.map(Math.round),bg:bg.map(Math.round),ratio}
      }
      return {dark:document.documentElement.classList.contains('dark'),texts,width:innerWidth,
        overflow:Math.max(el.scrollWidth-el.clientWidth,document.documentElement.scrollWidth-innerWidth)}
    })
    for (const width of [320,390,1280]){
      await page.setViewportSize({width,height:970})
      await page.evaluate(()=>document.fonts.ready.then(()=>true))
      await app.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center'}))
      await page.waitForTimeout(300)
      if(width===320)await page.screenshot({path:folder+'/'+mode+'-'+theme+'-contrast.png'})
      const data=await measure()
      if(data.dark!==(theme==='dark'))throw Error('unexpected color mode')
      results.push(data)
    }
  }
  return {results,errors}
}
