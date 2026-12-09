async page=>{
  const {entry}=__CFG__
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.goto(entry)
  await page.locator('.flow-points .plots').waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  const cases=[]
  for(const width of [320,360,1280]){
    await page.setViewportSize({width,height:960})
    for(let size=16;size<=22;size++){
      const row=await page.evaluate(size=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
        const box=document.querySelector('.flow-points')
        const button=box.querySelector('.budget span')
        const off=[...document.querySelectorAll('main .katex')].filter(n=>
          !n.closest('.katex-display,table')&&n.getBoundingClientRect().right>innerWidth-23
        ).map(n=>n.querySelector('annotation')?.textContent)
        return {viewport:innerWidth,font:getComputedStyle(document.querySelector('main p')).fontSize,
          doc:document.documentElement.scrollWidth,off,
          labelLines:Math.round(button.getBoundingClientRect().height/parseFloat(getComputedStyle(button).lineHeight))}
      },size)
      cases.push(row)
    }
  }
  return {cases,errors}
}
