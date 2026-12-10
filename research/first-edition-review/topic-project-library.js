async page => {
  const root = 'http://127.0.0.1:4268/llm-from-zero/zh-cn/'
  const slug = 'course/04-neural-networks/checkpoints-and-resume'
  const url = root+slug
  const need=(v,s)=>{if (!v) throw Error(s)}
  const errors=[],checks=[]
  page.on('pageerror', e=>errors.push(e.message))
  for (const width of [320,1280]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await page.goto(url,{waitUntil:'networkidle'})
    const star=page.getByRole('button',{name:'收藏本篇',exact:true})
    await star.click()
    need(await page.getByRole('button',{name:'已收藏',exact:true}).getAttribute('aria-pressed')==='true','favorite')
    const para=page.locator('main p').filter({hasText:'最后一个进程只拿选中的模型'}).first()
    await para.evaluate(el=>{
      const r=el.getBoundingClientRect()
      window.scrollBy({top:r.top+r.height*.25-128,behavior:'instant'})
    })
    await page.waitForFunction(path=>{
      const item=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+path)||'null')
      return item?.position?.heading==='choose-and-resume' && item.scrollY>0
    },new URL(url).pathname)
    const before=await para.boundingBox()
    await page.goto(root+'reading',{waitUntil:'networkidle'})
    const library=page.locator('.reading-library')
    const recent=library.locator('ol a').filter({hasText:'检查点与训练恢复'})
    const saved=library.locator('.saved-item').filter({hasText:'检查点与训练恢复'})
    need(await saved.count()===1,'saved entry')
    const label=await recent.locator('..').locator('small').innerText()
    await recent.click()
    await page.waitForURL(url)
    await page.waitForFunction(({y})=>{
      const el=[...document.querySelectorAll('main p')].find(p=>p.textContent.includes('最后一个进程只拿选中的模型'))
      return el && Math.abs(el.getBoundingClientRect().top-y)<12
    },before)
    const after=await para.boundingBox()
    need(await page.getByRole('button',{name:'已收藏',exact:true}).count()===1,'favorite survives return')
    await page.goto(root+'reading',{waitUntil:'networkidle'})
    await saved.getByRole('button').click()
    await saved.waitFor({state:'detached'})
    checks.push({width,label,paragraph_top_before:before.y,paragraph_top_after:after.y})
  }
  need(errors.length===0,JSON.stringify(errors))
  return {checks,errors}
}
