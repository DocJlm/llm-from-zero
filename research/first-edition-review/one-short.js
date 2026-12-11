async page => {
  const {root, dir} = __CONFIG__
  const lab = 'labs/practice-audit'
  const lesson = 'course/02-computer-python/functions-and-dictionaries'
  const target = lab + '#one-short'
  const results = [], errors = []
  const ensure = (pass, more) => { if (!pass) throw Error(JSON.stringify(more)) }
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', m => { if (m.type() === 'error' || /hydration.*mismatch/i.test(m.text())) errors.push(m.text()) })
  const arrive = async (slug, id) => {
    await page.waitForURL(url => decodeURI(url.href) === root + slug + '#' + id, {timeout:10000})
    await page.waitForFunction(id => {
      const h = document.getElementById(id)
      if (!h?.matches('main h2')) return false
      const rect = h.getBoundingClientRect()
      return rect.top >= 0 && rect.bottom < innerHeight &&
        h.contains(document.elementFromPoint(rect.left + 12, rect.top + rect.height / 2))
    }, id, {timeout:10000})
    await page.evaluate(() => document.fonts.ready.then(() => true))
  }
  const main = page.locator('main .vp-doc')
  const open = async (question, link) => {
    const summary = main.locator('summary').filter({hasText:question})
    const a = main.locator('a').filter({hasText:link})
    await summary.waitFor()
    if (!await a.isVisible()) await summary.click()
    await a.waitFor({state:'visible'})
    return a
  }
  const geometry = async (width, question) => {
    const checks = await main.locator('summary').filter({hasText:question}).evaluate(el => {
      const html = document.documentElement
      const block = el.closest('details')
      const sizes = [16,19,22].map(font => {
        html.style.setProperty('--ev-doc-font-size',font+'px')
        return {font, page:html.scrollWidth, overflow:Math.max(0,...[el,...block.querySelectorAll('p')].map(n=>n.scrollWidth-n.clientWidth))}
      })
      html.style.removeProperty('--ev-doc-font-size')
      return sizes
    })
    ensure(checks.every(r=>r.page===width && r.overflow<=1),checks)
    return checks
  }
  for (const width of [320,390,1280]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce', colorScheme:width===320?'dark':'light'})
    await page.goto(root)
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__)
    await page.getByRole('button',{name:'搜索教程'}).click()
    const panel = page.locator('.VPLocalSearchBox')
    const query = '差一道题为什么报告仍显示'
    await panel.locator('input[type=search]').fill(query)
    const first = panel.locator('a.result').first()
    await first.waitFor({timeout:12000})
    const hit = await first.evaluate(a=>decodeURI(a.href))
    ensure(hit===root+target,hit)
    await first.press('Enter')
    await arrive(lab, 'one-short')
    const start = await page.evaluate(()=>document.activeElement.id)
    ensure(start==='one-short',start)
    const toLesson = await open('核对两次报告','统计函数')
    const labLayout = await geometry(width,'核对两次报告')
    const answer = main.locator('details').filter({hasText:'核对两次报告'})
    const values = await answer.locator('tbody tr').evaluateAll(rows=>rows.map(r=>[...r.querySelectorAll('td')].map(x=>x.textContent.trim())))
    ensure(JSON.stringify(values)===JSON.stringify([['79999999999999999','0.8','0'],['80000000000000000','0.8','1']]),values)
    ensure(await answer.locator('.katex').count()===1, 'missing formula')
    await answer.locator('summary').evaluate(n=>n.scrollIntoView({block:'center'}))
    await page.waitForTimeout(380)
    await page.screenshot({path:dir+'/answer-'+width+'.png'})
    await toLesson.click()
    await arrive(lesson,'把功能保存为-practice-tools-py')
    const file = await main.locator('pre code').filter({hasText:'def summarize('}).filter({hasText:'def validate_record('}).innerText()
    ensure(file.includes('threshold = Fraction(str(target_rate))') && file.includes('if score >= threshold:'),'listing differs')
    const back = await open('为什么还要用 str','差一道题的实验')
    const lessonLayout = await geometry(width,'为什么还要用 str')
    await back.click()
    await arrive(lab, 'one-short')
    const led = main.locator('[data-ledger=split]')
    const before = await led.locator('.sum strong').allTextContents()
    await led.locator('input').last().press('ArrowRight')
    const after = await led.locator('.sum strong').allTextContents()
    ensure(before[1].trim()==='3 / 5' && after[1].trim()==='2 / 5',[before,after])
    const row={width,query,first:hit.slice(root.length),start,values,labLayout,lessonLayout,before,after}
    if (width === 390) {
      const download = page.waitForEvent('download',{timeout:25000})
      await main.locator('a[href$="/first-four-labs.zip"]').first().click()
      const saved = await download
      ensure(saved.suggestedFilename()==='first-four-labs.zip',saved.url())
      await saved.saveAs(dir+'/first-four-labs.zip')
      row.download = new URL(saved.url()).pathname
    }
    results.push(row)
  }
  return {results,errors}
}
