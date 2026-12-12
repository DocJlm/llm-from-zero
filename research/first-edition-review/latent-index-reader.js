async page => {
  const { sites, observed, path } = __SETTINGS__
  const visits = []
  const errors = []
  const check = (passed, detail) => { if (!passed) throw Error(JSON.stringify(detail)) }
  page.on('pageerror', error => errors.push(error.message))
  const main = page.locator('main .vp-doc')
  const region = page.getByRole('region', {name:'九份题名的检索结果'})
  const rank = region.getByRole('slider', {name:'保留方向数'})
  const threshold = region.getByRole('slider', {name:'余弦门槛'})

  async function inspect(k, minimum) {
    const run = observed.runs[k - 1]
    const rows = await region.locator('li').evaluateAll(items => items.map(row =>
      Array.from(row.children, cell => cell.textContent.trim())))
    const accepted = []
    check(rows.length === 9, rows)
    for (const [j, cells] of rows.entries()) {
      const value = run.scores[j]
      const shown = Math.abs(value) < 0.00005 ? '0.0000' : value.toFixed(4)
      const passes = value >= minimum / 100
      const name = observed.documents[j]
      if (passes) accepted.push(name)
      const expected = [name, String(observed.overlap[j]), shown, passes ? '是' : '否']
      check(cells.join('|') === expected.join('|'), {k, minimum, cells, expected})
    }
    const status = await region.getByRole('status').filter({hasText:'找回'}).innerText()
    const good = accepted.filter(id => id.startsWith('c')).length
    check(status.includes('找回 '+good+' / 5') && status.includes('另收 '+(accepted.length-good)+' 篇')
        && status.includes(run.error.toFixed(4)), {k, minimum, status})
    const fit = await region.evaluate(el =>
      document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1 &&
      el.scrollWidth <= el.clientWidth + 1)
    check(fit, {k, minimum, message:'overflow'})
    return accepted
  }

  for (const site of sites) {
    for (const width of [320, 390, 1280]) {
      await page.setViewportSize({width, height:900})
      await page.goto(site+'zh-cn/course/15-applications/lexical-retrieval')
      await main.getByRole('link', {name:'九份题名里的间接联系', exact:true}).click()
      await page.waitForURL('**/papers/latent-index#follow-terms')
      const question = main.locator('summary').filter({hasText:'右栏印的是'})
      await question.press('Enter')
      check(await question.evaluate(el => el.parentElement.open && el.parentElement.innerText.includes('0.143268')), 'appendix')
      await main.getByRole('link', {name:'亲手多留一个方向', exact:true}).click()
      await page.waitForURL('**/labs/latent-index#change-rank')
      check((await inspect(2,90)).join() === 'c1,c2,c3,c4,c5', 'default')
      await rank.press('Home')
      const hits = []
      for (let k=1; k<=9; k++) {
        if (k>1) await rank.press('ArrowRight')
        hits.push(await inspect(k,90))
      }
      const reset = region.getByRole('button',{name:'回到图 1 的设置'})
      await reset.click()
      for (let step=0; step<5; step++) await threshold.press('ArrowRight')
      const strict = await inspect(2,95)
      check(strict.join() === hits[2].join(), 'same two missing')
      await reset.press('Enter')
      check(await rank.inputValue()==='2' && await threshold.inputValue()==='90','reset')
      const zip = main.getByRole('link',{name:'九篇题名的复算包', exact:true})
      const [download] = await Promise.all([page.waitForEvent('download'),zip.click()])
      check(download.suggestedFilename()==='latent-index.zip','filename')
      const name = new URL(site).port+'-'+width+'.zip'
      await download.saveAs(path+'/'+name)
      check(await download.failure()===null,'download')
      await download.delete()
      await main.getByRole('link',{name:'BGE 家族', exact:true}).click()
      await page.waitForURL('**/models/bge')
      await main.getByRole('link',{name:'九份题名的计算',exact:true}).click()
      await page.waitForURL('**/papers/latent-index#fold-query')
      await main.getByRole('link',{name:'检索向量课',exact:true}).click()
      await page.waitForURL('**/course/15-applications/retrieval-vectors')
      await main.getByRole('link',{name:'改变投影维数',exact:true}).click()
      await page.waitForURL('**/labs/latent-index#change-rank')
      visits.push({width, site, hits, strict, file:name})
    }
  }
  check(errors.length===0,errors)
  return {visits, errors}
}
