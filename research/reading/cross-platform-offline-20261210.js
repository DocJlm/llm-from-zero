async page => {
  const {root, phase} = __CONFIG__
  const lesson = root + '/book/lesson'
  if (phase === 'prepare') {
    const ordinary = await page.goto(root + '/plain')
    const first = await page.goto(lesson)
    const installed = await page.evaluate(async () => {
      localStorage.setItem('page', '7')
      const ready = navigator.serviceWorker.ready
      await navigator.serviceWorker.register('/book/worker.js')
      await ready
      if (!navigator.serviceWorker.controller) {
        await new Promise(resolve => navigator.serviceWorker.addEventListener('controllerchange', resolve, {once: true}))
      }
      const cache = await caches.open('book-v1')
      const assets = (await cache.keys()).map(r => new URL(r.url).pathname).sort()
      const workerApi = await new Promise(resolve => {
        const channel = new MessageChannel()
        channel.port1.onmessage = event => { channel.port1.close(); resolve(event.data) }
        navigator.serviceWorker.controller.postMessage('summarizer-type', [channel.port2])
      })
      const windowApi = typeof globalThis.Summarizer
      const availability = windowApi === 'undefined' ? null : await globalThis.Summarizer.availability()
      return {assets, workerApi, windowApi, availability}
    })
    return {plainStatus: ordinary.status(), firstFromWorker: first.fromServiceWorker(), installed,
      browser: page.context().browser().version()}
  }

  await page.goto('about:blank')
  const reopened = await page.goto(lesson)
  const offline = await page.evaluate(async () => {
    const saved = localStorage.getItem('page')
    const cached = await (await fetch('/book/terms.json')).json()
    async function withoutCopy(path) {
      try { return {status: (await fetch(path)).status} }
      catch (error) { return {error: error.name} }
    }
    const missing = await withoutCopy('/book/online-only')
    localStorage.setItem('page', '8')
    const cache = await caches.open('book-v1')
    const removed = await cache.delete('/book/terms.json')
    const afterDelete = await withoutCopy('/book/terms.json')
    return {saved, cached, missing, removed, afterDelete}
  })
  const again = await page.reload()
  const recovered = await page.evaluate(() => localStorage.getItem('page'))
  let plainFailed = false
  try { await page.goto(root + '/plain') }
  catch (error) {
    if (!String(error).includes('ERR_CONNECTION_REFUSED')) throw error
    plainFailed = true
  }
  return {status: reopened.status(), reopenedFromWorker: reopened.fromServiceWorker(),
    offline, againFromWorker: again.fromServiceWorker(), recovered, plainFailed}
}
