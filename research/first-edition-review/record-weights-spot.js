async page=>{
  const {base,places}=__CONFIG__
  await page.setViewportSize({width:320,height:900})
  await page.emulateMedia({reducedMotion:"reduce"})
  const rows=[]
  for(const [slug,index] of places) {
    if(!page.url().endsWith('/'+slug)){
      await page.goto(base+slug)
      await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__)
    }
    const box=page.locator('main .vp-doc details').nth(index)
    const title=box.locator('summary').first()
    if(!await box.evaluate(n=>n.open))await title.press('Enter')
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    const measurements=await box.evaluate(d=>{
      if(!d.open)throw Error("not open")
      const doc=document.documentElement
      const values=[]
      for (const size of [16,19,22]) {
        doc.style.setProperty('--ev-doc-font-size',size+'px')
        const code=[...d.querySelectorAll('div[class*="language-"]')]
        const math=[...d.querySelectorAll(':not(.katex-display) > .katex')]
        const widths=[]
        for (const el of math){
          if (el.clientWidth && el.scrollWidth>el.clientWidth+1) {
            el.scrollLeft=el.scrollWidth
            widths.push([el.clientWidth,el.scrollWidth,el.scrollLeft])
            el.scrollLeft=0
          }
        }
        values.push({size,page:doc.scrollWidth,outer:d.scrollWidth-d.clientWidth,
                     code:code.map(c=>getComputedStyle(c).marginLeft),math:widths})
      }
      doc.style.removeProperty('--ev-doc-font-size')
      return values
    })
    rows.push({slug,index,title:(await title.innerText()).trim(),measurements})
    await title.press('Space')
  }
  return {rows}
}
