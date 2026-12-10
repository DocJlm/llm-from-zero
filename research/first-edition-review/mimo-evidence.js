async page => {
  const root = 'http://127.0.0.1:4267/llm-from-zero/zh-cn/'
  const routes = ['models/mimo-v2-5-6#read-qkv-shape','papers/mimo-v2-6#fixed-prefix',
                  'labs/mimo-evidence-ledger#reroll-one-turn']
  const errors = [], runs = []
  page.on('pageerror', e => errors.push(e.message))
  const check = (v,s) => { if (!v) throw Error(s) }
  for (const [width,theme] of [[320,'dark'],[390,'light'],[1280,'light']]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
    await page.goto(root,{waitUntil:'networkidle'})
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box = page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill('用投影行数认出 KV 头')
    const hit = box.locator('a.result').filter({hasText:'用投影行数认出 KV 头'}).first()
    await hit.click()
    const visits = []
    for (const [i,route] of routes.entries()) {
      await page.waitForURL(root + route)
      await page.locator('main #' + route.split('#')[1]).waitFor()
      const main = page.locator('main')
      const details = main.locator('details').filter({has:page.locator('summary')})
      const questions = []
      for(const d of await details.all()) {
        const toggle = d.locator('summary')
        if(await d.getAttribute('open')!==null) await toggle.click()
        await toggle.focus()
        await toggle.press('Enter')
        check(await d.getAttribute('open')!==null,'unopened reader question')
        questions.push(await toggle.innerText())
      }
      const sizes = []
      for(const font of [16,19,22]) {
        const measured = await main.evaluate((el,n)=>{
          document.documentElement.style.setProperty('--ev-doc-font-size',n+'px')
          const first = el.querySelector('.vp-doc p')
          return {width:document.documentElement.scrollWidth,font:getComputedStyle(first).fontSize,
                  formulas:el.querySelectorAll('.katex').length}
        },font)
        check(measured.width===width && measured.font===font+'px',JSON.stringify({route,width,font,measured}))
        sizes.push(measured)
      }
      await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
      visits.push({route,sizes,questions})
      if(i===0) await main.getByRole('link',{name:'图 13 带读',exact:true}).click()
      if(i===1) await main.getByRole('link',{name:'亲手查看三份前缀'}).click()
    }
    const link = page.locator('main').getByRole('link',{name:'下载离线实验包'})
    const waiting = page.waitForEvent('download')
    await link.focus()
    await link.press('Enter')
    const archive = await waiting
    check(await archive.failure()===null && archive.suggestedFilename()==='mimo-evidence-v1.zip','ZIP download')
    const bytes=[]
    for await(const chunk of await archive.createReadStream()) bytes.push(...chunk)
    const sha256=await page.evaluate(async raw=>{
      const hash=await crypto.subtle.digest('SHA-256',new Uint8Array(raw))
      return Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')
    },bytes)
    runs.push({width,theme,visits,download:{bytes:bytes.length,sha256}})
  }
  check(errors.length===0,JSON.stringify(errors))
  return {runs,errors}
}
