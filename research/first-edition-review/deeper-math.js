async page => {
  const root = 'http://127.0.0.1:4267/llm-from-zero/zh-cn/'
  const course = root + 'course/03-math-ml/'
  const cases = [
    ['沿哪个方向量','dot-products-linear-maps','one-projection',['换用奇异值分解']],
    ['四张卡通过三张','random-variables-and-distributions','predict-next-card',['为什么预测接下来两张']],
    ['六次用时来自哪两组','regularization-and-early-stopping','six-times-em',
      ['讲义里的三项初始权重','如果第一组最多占六成','怎样知道可以停下']]
  ]
  const runs = [], errors = []
  const need = (ok,message) => { if (!ok) throw new Error(message) }
  page.on('pageerror', e => errors.push(e.message))
  for (const [width, theme] of [[320,'dark'],[390,'light'],[1280,'light']]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
    const sections = []
    for (const [query,slug,id,questions] of cases) {
      await page.goto(root,{waitUntil:'networkidle'})
      await page.getByRole('button',{name:'搜索教程'}).click()
      const box = page.locator('.VPLocalSearchBox')
      await box.locator('input[type=search]').fill(query)
      const href = course + slug + '#' + id
      await page.waitForFunction(url => document.querySelector('.VPLocalSearchBox a.result')?.href === url,href)
      await box.locator('a.result').first().click()
      await page.waitForURL(href)
      await box.waitFor({state:'detached'})
      const heading = page.locator('main #' + id)
      await heading.waitFor()
      const toggles = []
      for (const q of questions) {
        const details = page.locator('main details').filter({has:page.locator('summary').filter({hasText:q})})
        const summary = details.locator('summary')
        await summary.focus()
        await summary.press('Enter')
        need(await details.getAttribute('open') !== null, q)
        toggles.push(summary)
      }
      const sizes = []
      for (const font of [16,19,22]) {
        const result = await heading.evaluate((h,n) => {
          document.documentElement.style.setProperty('--ev-doc-font-size',n+'px')
          const nodes = []
          for (let p=h.nextElementSibling;p && p.tagName!=='H2';p=p.nextElementSibling) nodes.push(p)
          const math = nodes.flatMap(el=>[...el.querySelectorAll('.katex')])
          const problems = math.filter(el => {
            const block = el.closest('.katex-display')
            if (block) return block.clientWidth < block.scrollWidth && getComputedStyle(block).overflowX !== 'auto' && getComputedStyle(block).overflowX !== 'scroll'
            const rect = el.getBoundingClientRect()
            return rect.width > 0 && (rect.right > document.documentElement.clientWidth+1 || rect.left < -1)
          }).map(el=>el.querySelector('annotation')?.textContent)
          return {width:document.documentElement.scrollWidth,font:getComputedStyle(nodes.find(n=>n.tagName==='P')).fontSize,
                  formulas:math.length,problems}
        },font)
        need(result.width === width && result.font === font+'px' && result.formulas > 0 && !result.problems.length,
             JSON.stringify({slug,width,font,result}))
        sizes.push(result)
      }
      await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
      for (const summary of toggles) await summary.press('Space')
      if (slug === 'regularization-and-early-stopping') {
        const link = page.locator('main').getByRole('link',{name:'下载第三编深入练习包'})
        const waiting = page.waitForEvent('download')
        await link.focus()
        await link.press('Enter')
        const download = await waiting
        need(await download.failure() === null && download.suggestedFilename() === 'math-deeper-v1.zip','download')
        const stream = await download.createReadStream()
        const bytes=[]
        for await (const b of stream) bytes.push(...b)
        const digest=await page.evaluate(async raw=>{
          const h=await crypto.subtle.digest('SHA-256',new Uint8Array(raw))
          return Array.from(new Uint8Array(h),n=>n.toString(16).padStart(2,'0')).join('')
        },bytes)
        sections.push({slug,sizes,questions,download:{bytes:bytes.length,sha256:digest}})
      } else {
        sections.push({slug,sizes,questions})
      }
      await page.reload({waitUntil:'networkidle'})
      await heading.waitFor()
      need(page.url() === href,'restored anchor')
    }
    runs.push({width,theme,sections})
  }
  need(!errors.length,JSON.stringify(errors))
  return {runs,errors}
}
