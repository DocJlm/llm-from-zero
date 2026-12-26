async page=>{
  const {base,pages,out}=__CONFIG__,results=[],errors=[]
  page.on('pageerror',e=>errors.push(e.message.slice(0,180)))
  page.on('console',m=>{
    if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,140))
  })
  for(const width of [320,1440]){
    await page.setViewportSize({width,height:924})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    for(const path of pages){
      await page.goto('about:blank')
      const response=await page.goto(new URL(path,base).href,{waitUntil:'domcontentloaded'})
      if(!response.ok())throw Error('missing page '+path)
      await page.getByRole('button',{name:'阅读设置',exact:true}).waitFor()
      const side=page.locator('aside.VPSidebar')
      if(width===320)await page.locator('.VPLocalNav button.menu').click()
      await side.waitFor({state:'visible'})
      await page.evaluate(()=>document.fonts.ready.then(()=>true))
      await page.waitForFunction(()=>document.querySelector('aside.VPSidebar').getBoundingClientRect().left>=-0.2)
      const data=await side.evaluate(async root=>{
        const rows=[]
        let shown=0
        for(const el of root.querySelectorAll('.VPSidebarItem,.VPSidebarItem>.item,.VPSidebarItem .text,.VPLink')){
          const s=getComputedStyle(el),rect=el.getBoundingClientRect()
          if(rect.height&&rect.width)shown++
          rows.push([el.tagName,el.className,el.getAttribute('href'),s.padding,s.margin,s.lineHeight,s.fontSize,s.fontWeight,s.display,
                     s.color,s.backgroundColor,rect.width,rect.height,s.borderWidth,el.textContent.trim()])
        }
        const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(rows)))
        const styles=Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')
        const current=root.querySelector('a[aria-current=page]')
        return {elements:rows.length,shown,styles,current:current?.getAttribute('href')||null,
                excess:root.scrollWidth-root.clientWidth,viewport:document.documentElement.scrollWidth-innerWidth}
      })
      if(data.shown<1||data.elements<100||data.excess>1||data.viewport>1)throw Error(JSON.stringify(data))
      const shot='nav-'+width+'-'+path.split('/').pop()+'.png'
      await side.screenshot({path:out+'/'+shot,animations:'disabled'})
      results.push({width,path,...data,shot})
    }
  }
  return {results,errors}
}
