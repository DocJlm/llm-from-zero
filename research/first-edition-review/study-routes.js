async page => {
  const {root, groups, work, samples} = __CONFIG__
  const errors = [], cases = []
  const ensure = (ok, message) => { if (!ok) throw Error(message) }
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', m => { if (m.type() === 'error' || /hydration.*mismatch/i.test(m.text())) errors.push(m.text()) })
  await page.emulateMedia({reducedMotion: 'reduce'})
  const ready = async () => {
    await page.waitForFunction(() => document.querySelector('#app')?.__vue_app__)
    await page.locator('main .vp-doc h1').waitFor()
    await page.evaluate(() => document.fonts.ready.then(() => true))
  }
  await page.setViewportSize({width: 320, height: 890})
  await page.goto(root + '/labs/code-hole')
  await ready()
  // Inspect all new paragraphs in the site's article container at the narrowest test width.
  const layout = await page.evaluate(async ({groups, root}) => {
    const container = document.querySelector('main .vp-doc h1').parentNode
    const all = []
    let links = 0
    const entries = Object.entries(groups)
    async function collect([slug, paragraphs]) {
      const response = await fetch(root + '/' + slug)
      if (!response.ok) throw Error(slug)
      const html = await response.text()
      const source = document.createElement('template')
      source.innerHTML = html.split('<main ')[1].split('</main>')[0]
      const anchors = Array.from(source.content.querySelectorAll('p a[href]'))
      for (const expected of paragraphs) {
        let p = null
        for (const [label, dest, id] of expected) {
          const url = root + '/' + dest + '#' + id
          const matches = anchors.filter(a => a.textContent === label &&
            decodeURI(new URL(a.getAttribute('href'), root + '/' + slug).href) === url)
          if (matches.length !== 1) throw Error(slug + ' ' + url + ' ' + matches.length)
          const parent = matches[0].closest('p')
          if (p && p !== parent) throw Error(slug + ' links are split')
          p = parent
          links++
        }
        if (p.querySelectorAll('a').length !== expected.length || p.querySelector('script,iframe,img')) throw Error(slug)
        all.push(p.cloneNode(true))
      }
    }
    for (let j = 0; j < entries.length; j += 4) await Promise.all(entries.slice(j, j + 4).map(collect))
    container.replaceChildren(...all)
    const sizes = []
    for (const px of [16,19,22]) {
      document.documentElement.style.setProperty('--ev-doc-font-size', px + 'px')
      void container.offsetHeight
      await document.fonts.ready
      let maxOverflow = 0
      for (const p of all) {
        const overflow = p.scrollWidth - p.clientWidth
        if (!p.clientWidth || overflow > 1 || parseFloat(getComputedStyle(p).fontSize) !== px)
          throw Error(p.textContent.slice(0,32) + ' width ' + p.clientWidth + ' overflow ' + overflow + ' font ' + getComputedStyle(p).fontSize)
        maxOverflow = Math.max(maxOverflow, overflow)
        for (const a of p.querySelectorAll('a')) {
          const rects = [...a.getClientRects()]
          if (!rects.length || rects.some(r => r.width && (r.left < -1 || r.right > innerWidth + 1))) throw Error(a.href)
        }
      }
      sizes.push({px, maxOverflow})
    }
    return {view: innerWidth, content: container.clientWidth, pages: entries.length, paragraphs: all.length, links, sizes}
  }, {groups, root})
  ensure(layout.content === 272 && layout.pages === 120, JSON.stringify(layout))
  for (const width of [320,390,1280]) {
    await page.setViewportSize({width,height:890})
    for (const [i, [slug, label, target, fragment]] of samples.entries()) {
      const from = root + '/' + slug
      const dest = root + '/' + target + '#' + fragment
      await page.goto(from)
      await ready()
      const link = page.locator('main .vp-doc').getByRole('link', {name:label, exact:true})
      await link.waitFor()
      await link.evaluate(a => a.scrollIntoView({block:'center', behavior:'instant'}))
      await page.waitForTimeout(350)
      const action = (i + (width === 390 ? 1 : 0)) % 2 ? 'enter' : 'click'
      if (action === 'enter') {
        await link.focus()
        ensure(await link.evaluate(a => document.activeElement === a), 'focus ' + slug)
        await link.press('Enter')
      } else {
        await link.click()
      }
      await page.waitForURL(url => decodeURI(url.href) === dest, {timeout:10000})
      await page.waitForFunction(id => {
        const h = document.getElementById(id)
        if (!h || h.tagName !== 'H2') return false
        const r = h.getBoundingClientRect()
        return r.top >= 0 && r.bottom <= innerHeight
      }, fragment, {timeout:10000})
      await ready()
      await page.waitForTimeout(450)
      const hit = await page.evaluate(id => {
        const h = document.getElementById(id)
        const r = h.getBoundingClientRect()
        const top = Math.round(r.top)
        const inFront = h.contains(document.elementFromPoint(r.left + 16, r.top + r.height / 2))
        return {title:h.innerText.trim(), top, visible:inFront && top >= 0 && r.bottom <= innerHeight,
                pageWidth:document.documentElement.scrollWidth}
      },fragment)
      ensure(hit.visible && hit.pageWidth <= width + 1, JSON.stringify({slug,target,width,hit}))
      if (i === 2) await page.screenshot({path:work + '/jump-' + width + '.png'})
      await page.goBack()
      await page.waitForURL(from, {timeout:10000})
      await link.waitFor()
      cases.push({width, slug, label, action, target, fragment, ...hit, back:page.url() === from})
    }
  }
  return {errors, cases, layout}
}
