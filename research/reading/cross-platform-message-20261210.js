async page => {
  const {url} = __CONFIG__
  const ctx = page.context()
  const worker = ctx.serviceWorkers()[0] || await ctx.waitForEvent('serviceworker', {timeout: 20000})
  await page.goto(url, {waitUntil: 'load'})
  const result = await worker.evaluate(async url => {
    const [tab] = (await chrome.tabs.query({})).filter(tab => tab.url === url)
    const ask = () => chrome.tabs.sendMessage(tab.id, {kind:'practice'})
    const reply = await ask()
    let arrayRead
    try { const [first] = await ask(); arrayRead = first }
    catch (error) { arrayRead = error.name }
    const guard = Object.fromEntries(['unavailable','downloadable','downloading','available']
      .map(value => [value, value === 'readily-available']))
    return {reply, arrayRead, guard}
  }, url)
  return {browser:ctx.browser().version(), ...result}
}
