async page => {
  const base='http://127.0.0.1:4270/llm-from-zero/zh-cn/'
  const fifth='course/05-text-language/perplexity#pieces-before-text'
  const seventh='course/07-first-training/reading-training-results#whole-eval-steps'
  const main=page.locator('main .vp-doc')
  const checked=[]
  let code
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{ if (/hydration.*mismatch/i.test(m.text())) errors.push(m.text()) })
  async function search(query, route) {
    await page.goto(base)
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box=page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill(query)
    await box.locator('a.result').filter({hasText:query}).first().click()
    await page.waitForURL(base+route)
    await main.locator('#'+route.split('#')[1]).waitFor()
  }
  async function layout(width) {
    for (const size of [16,19,22]) {
      const [measured,font]=await page.evaluate(s=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',s+'px')
        return [document.documentElement.scrollWidth,getComputedStyle(document.querySelector('main .vp-doc p')).fontSize]
      },size)
      if (measured!==width || font!==size+'px') throw Error([width,measured,font].join(' / '))
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
  }
  for (const width of [320,390,1280]) {
    await page.setViewportSize({width,height:900})
    await search('为什么会被计成六个字节',fifth)
    await layout(width)
    const snippet=main.locator('pre code').filter({hasText:'pieces = [bytes.fromhex'}).first()
    const current=await snippet.innerText()
    if(code && current!==code) throw Error('Different code across viewports')
    code=current
    await main.getByRole('link',{name:'到第 702 节核对评测预算'}).click()
    await page.waitForURL(base+seventh)
    await layout(width)
    await main.getByRole('link',{name:'手算“书”的两片字节和六次预测'}).click()
    await page.waitForURL(base+fifth)
    await search('实际用了几个',seventh)
    checked.push(width)
  }
  if(errors.length) throw Error(errors.join(' / '))
  return {checked,code,errors}
}
