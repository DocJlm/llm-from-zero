async page => {
  const {root, jobs} = __CONFIG__
  const errors = [], opened = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', m => { if (m.type() === 'error' || /hydration.*mismatch/i.test(m.text())) errors.push(m.text()) })
  await page.setViewportSize({width:320,height:900})
  await page.emulateMedia({colorScheme:'dark',reducedMotion:'reduce'})
  const wait = async () => {
    await page.waitForFunction(() => document.querySelector('#app')?.__vue_app__)
    await page.locator('main .vp-doc h1').waitFor()
  }
  for (const [slug,label,target,id] of jobs) {
    try {
      const dest = root + target + '#' + id
      await page.goto(root + slug, {waitUntil:'domcontentloaded'})
      await wait()
      const link = page.locator('main p a[href]').filter({hasText:label})
      const exact = await link.evaluateAll((some, {label,dest}) =>
        some.map((a,i) => a.textContent === label && decodeURI(a.href) === dest ? i : -1).filter(i => i >= 0), {label,dest})
      if (exact.length !== 1) throw Error('ambiguous anchor ' + exact.length)
      const choice = link.nth(exact[0])
      await choice.focus()
      if (!await choice.evaluate(a => a === document.activeElement)) throw Error('focus')
      await choice.press('Enter')
      await page.waitForURL(url => decodeURI(url.href) === dest, {timeout:12000})
      await page.waitForFunction(id => {
        const h = document.getElementById(id)
        if (h?.tagName !== 'H2') return false
        const r = h.getBoundingClientRect()
        return r.top >= 0 && r.bottom <= innerHeight && h.contains(document.elementFromPoint(r.left+16, r.top+r.height/2))
      },id,{timeout:10000})
      await page.evaluate(() => document.fonts.ready.then(() => true))
      await page.waitForTimeout(180)
      const hit = await page.evaluate(id => {
        const h = document.getElementById(id), r = h.getBoundingClientRect()
        return {y:Math.round(r.top), bottom:Math.round(r.bottom), width:document.documentElement.scrollWidth,
                exposed:h.contains(document.elementFromPoint(r.left+16, r.top+r.height/2)),
                title:h.innerText.replace(/\u200b/g,'').trim()}
      },id)
      opened.push({...hit, slug, label, target, id})
    } catch (err) {
      errors.push({slug,label,target,id,url:page.url(),error:err.message.slice(0,280)})
    }
  }
  return {opened, errors}
}
