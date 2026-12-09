async page=>{
  const {root,width,theme}=__CONFIG__
  const errors=[],samples=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width,height:900})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(root+'/labs/document-splits')
  const desk=page.locator('main .split-desk')
  await desk.waitFor()
  await desk.getByRole('button',{name:'第 4 种'}).click()
  await desk.locator('.miss').first().waitFor()
  const palette=await desk.evaluate(root=>{
    const rgb=text=>text.match(/[\d.]+/g).map(Number)
    const lum=arr=>{
      const [r,g,b]=arr.map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4)
      return .2126*r+.7152*g+.0722*b
    }
    return ['button[aria-pressed=true]','button[aria-pressed=false]','.check:not(.miss) strong',
      '.miss strong','.rule','.selection b','[role=status]'].map(selector=>{
      const node=root.querySelector(selector)
      const fg=rgb(getComputedStyle(node).color)
      let bg
      for(let p=node;p;p=p.parentElement){
        const c=rgb(getComputedStyle(p).backgroundColor)
        if(c.length===3||c[3]===1){bg=c;break}
        if(c[3]!==0)throw Error('non-solid '+selector)
      }
      if(!bg||fg.length!==3)throw Error('unknown color '+selector)
      const [a,b]=[lum(fg),lum(bg)].sort((a,b)=>b-a)
      return {selector,fg,bg,contrast:(a+.05)/(b+.05)}
    })
  })
  return {width,theme,palette,errors}
}
