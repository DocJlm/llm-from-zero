async page => {
  const {courses, root} = __ROUTE_BATCH__
  const errors = [], runs = []
  page.on('pageerror', e => errors.push({url:page.url(),message:e.message}))
  const url = row => root + row.slug
  async function arrive(row) {
    await page.waitForURL(url(row))
    const heading = page.locator('main h1').first()
    await page.waitForFunction(id => document.querySelector('main h1')?.id === id, row.heading)
    await heading.waitFor()
  }
  for (const [width,theme,way] of [[320,'dark','next'],[1280,'light','prev']]) {
    const path = way === 'next' ? courses : [...courses].reverse()
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
    await page.goto(url(path[0]), {waitUntil:'networkidle'})
    await arrive(path[0])
    const visited = [path[0].order]
    for (const next of path.slice(1)) {
      const link = page.locator('a.pager-link.' + way)
      try {
        await page.waitForFunction(({way,href}) => document.querySelector('a.pager-link.' + way)?.href === href,
                                   {way,href:url(next)})
        await link.focus()
        await link.press('Enter')
        await arrive(next)
      } catch (error) {
        throw new Error([width, way, visited.at(-1), next.order, page.url(), error.message].join(' '))
      }
      visited.push(next.order)
    }
    runs.push({width,theme,way,visited})
  }
  if (errors.length) throw new Error(JSON.stringify(errors))
  return {runs,errors}
}
