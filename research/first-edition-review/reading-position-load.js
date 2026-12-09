async page=>{
  const {root,slugs}=__CONFIG__,slug=slugs[0]
  const url=root+'/'+slug,errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.setViewportSize({width:360,height:860})
  await page.emulateMedia({reducedMotion:'reduce'})
  await page.goto(url)
  const target=page.locator('main .vp-doc p').filter({hasText:'这组有理数核对专门防止漏掉'})
  const ready=async()=>{
    await page.waitForFunction(()=>document.querySelectorAll('main .diffusion-lab').length===7)
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await page.waitForTimeout(500)
  }
  await ready()
  await target.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-82,behavior:'instant'}))
  await page.waitForTimeout(450)
  const start=await target.evaluate(el=>({y:scrollY,top:el.getBoundingClientRect().top,height:el.clientHeight}))
  const openList=async()=>{
    await page.goto(root+'/reading')
    const link=page.locator('main .reading-library ol a[href$="/'+slug+'"]')
    await link.waitFor()
    return link
  }
  const link=await openList()
  await page.evaluate(()=>{
    const begin=performance.now(),frames=window.positionFrames=[]
    const observe=()=>{
      const p=[...document.querySelectorAll('main .vp-doc p')].find(el=>el.textContent.includes('这组有理数核对专门防止漏掉'))
      if(p){
        const record={modes:document.querySelectorAll('main .diffusion-lab').length,y:scrollY,
          height:document.documentElement.scrollHeight,top:p.getBoundingClientRect().top}
        if(!frames.length||Object.keys(record).some(k=>frames.at(-1)[k]!==record[k])){
          frames.push({...record,ms:Math.round(performance.now()-begin)})
        }
      }
      if(!window.stopPositionFrames)requestAnimationFrame(observe)
    }
    requestAnimationFrame(observe)
  })
  await link.click()
  await page.waitForURL(url)
  await ready()
  await page.waitForTimeout(1150)
  const frames=await page.evaluate(()=>{window.stopPositionFrames=true;return window.positionFrames})
  const heading=await page.locator('main .vp-doc h2[id]').nth(1).getAttribute('id')
  await page.goto(root+'/reading')
  await page.goto(url+'#'+encodeURIComponent(heading))
  await ready()
  const actual=await page.evaluate(id=>document.getElementById(id).getBoundingClientRect().top,heading)
  const again=await openList()
  await again.click()
  await page.waitForURL(url)
  await ready()
  const from=await page.evaluate(()=>scrollY)
  await page.mouse.move(150,400)
  await page.mouse.wheel(0,530)
  await page.waitForFunction(y=>scrollY>y+200,from,{timeout:5000})
  await page.waitForTimeout(260)
  const userY=await page.evaluate(()=>scrollY)
  await page.evaluate(()=>{document.querySelector('main .vp-doc').style.paddingBottom='110px'})
  await page.waitForTimeout(380)
  const finalY=await page.evaluate(()=>scrollY)
  const actions={heading,actual,fragment:actual>=0&&actual<300,from,userY,finalY,manual:Math.abs(userY-finalY)<=1}
  return {errors,start,frames,actions}
}
