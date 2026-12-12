async page=>{
  const {root,plan}=__CONFIG__
  const cases=[],errors=[]
  page.on('pageerror',e=>errors.push([page.url(),e.message]))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push([page.url(),m.text()])})
  await page.emulateMedia({reducedMotion:'reduce'})
  await page.setViewportSize({width:390,height:844})
  const wait=async()=>{
    await page.locator('main .vp-doc h1').waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await page.waitForTimeout(870)
  }
  const visit=async (index,para,action)=>page.evaluate(({index,para,action})=>{
    const root=document.querySelector('main .vp-doc h1').parentElement
    const boxes=[...root.children].filter(n=>n.tagName==='DETAILS')
    const box=boxes[index]
    const ps=box.querySelectorAll(':scope > p')
    const node=ps[para]
    if(action==='open')for(const el of boxes)el.open=el===box
    const r=node.getBoundingClientRect()
    if(action==='aim'||action==='open')scrollBy({top:r.top+r.height*.35-128,behavior:'instant'})
    const b=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))
    return {text:node.textContent.trim(),top:r.top,height:r.height,n:ps.length,child:[...box.children].indexOf(node),
      position:b?.position?.inside,opened:boxes.flatMap((el,i)=>el.open?[i]:[])}
  },{index,para,action})
  let last
  for(const [slug,index,n] of plan){
    const url=root+'/'+slug,para=Math.floor(n*.45)
    if(last!==slug){await page.goto(url);await wait();last=slug}
    await page.keyboard.press('Escape')
    await visit(index,para,'open')
    await page.waitForTimeout(250)
    await visit(index,para,'aim')
    await page.waitForTimeout(440)
    const a=await visit(index,para)
    const offset=(128-a.top)/a.height
    const start=a.n===n&&a.height>0&&Math.abs(offset-.35)<.04&&a.position?.index===a.child
    await page.goto('about:blank')
    await page.goto(url+'?via=return')
    await wait()
    const b=await visit(index,para)
    const delta=Math.abs(b.top+b.height*offset-128)
    const same=a.text===b.text
    const ok=!!start&&same&&b.opened.length===1&&b.opened[0]===index&&b.top<=128&&b.top+b.height>128&&delta<=2
    cases.push({slug,index,n,para,excerpt:a.text.slice(0,20),start:!!start,offset,
      same,open:b.opened,top:b.top,height:b.height,delta,ok})
  }
  return {errors,cases}
}
