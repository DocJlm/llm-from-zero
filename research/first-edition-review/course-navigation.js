async page => {
  const base = 'http://127.0.0.1:4267/llm-from-zero/zh-cn/course/'
  const entry = page.url()
  const startPart = Number(entry.slice(base.length,base.length+2))
  const parts = {2:[[2,10],[3,14]],4:[[4,13]],5:[[5,6],[6,6]],7:[[7,4]],8:[[8,6]],9:[[9,11]],10:[[10,10]],11:[[11,12]],12:[[12,15]],13:[[13,11]],14:[[14,12]],15:[[15,14]]}[startPart]
  if (!entry.startsWith(base) || !parts) throw Error('Open the first course page of a supported part')
  const sequence = parts.flatMap(([part,n])=>Array.from({length:n},(_,i)=>part*100+i+1))
  const errors = []
  page.on('pageerror',error=>errors.push(error.message))
  const pages = []
  for (const width of [390,1280]) {
    await page.setViewportSize({width,height:850})
    await page.goto(entry)
    for (const number of sequence) {
      const slug = new URL(page.url()).pathname
      await page.waitForFunction(n=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===n,number)
      const body = page.locator('.vp-doc')
      if (number===308) await body.locator('details.diagram-source').waitFor({state:'attached'})
      if (number===602) await body.locator('.attention-lab details').waitFor({state:'attached'})
      if (number===802) await body.locator('.dedup-pair details').waitFor({state:'attached'})
      const details = await body.locator('details').all()
      for (const item of details) {
        const summary = item.locator('summary').first()
        if (await item.getAttribute('open')!==null) await summary.press('Enter')
        await summary.press('Enter')
        if (await item.getAttribute('open')===null || (await item.innerText()).trim()===(await summary.innerText()).trim()) throw Error('Empty exercise at '+slug)
        await summary.press('Enter')
      }
      if (number===203 && !(await body.textContent()).includes('总数仍是 24')) throw Error('Missing zero-score correction')
      if (number===208 && !(await body.textContent()).includes('--graph --decorate')) throw Error('Missing decorated Git history')
      if (number===402 && !(await body.textContent()).includes('py -V:3.12 -m venv .venv-torch')) throw Error('Missing Python 3.12 environment')
      if (number===411 && !(await body.textContent()).includes('单建了')) throw Error('Missing checkpoint environment guidance')
      const diagrams = []
      for (const img of await body.locator('img').all()) {
        await img.scrollIntoViewIfNeeded()
        diagrams.push(await img.evaluate(async el=>{await el.decode(); return {src:el.getAttribute('src'),width:el.naturalWidth,height:el.naturalHeight}}))
      }
      const overflow = await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1)
      const mathErrors = await body.locator('.katex-error').count()
      if (overflow || mathErrors || diagrams.some(d=>!d.width)) throw Error('Layout or rendering issue at '+slug)
      const next = page.locator('.pager-link.next')
      const destination = new URL(await next.getAttribute('href'),page.url()).pathname
      pages.push({number,slug,width,details:details.length,diagrams,formulaNodes:await body.locator('.katex').count(),destination})
      await next.click()
      await page.waitForURL(url=>url.pathname===destination)
    }
    await page.waitForFunction(n=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===n,(parts.at(-1)[0]+1)*100+1)
  }
  if (errors.length) throw Error(JSON.stringify(errors))
  return {pages,errors}
}
