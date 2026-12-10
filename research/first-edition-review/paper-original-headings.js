async page => {
  const rows = []
  for (const target of __TARGETS__) {
    const response = await page.goto(target.url, {waitUntil:'domcontentloaded',timeout:35000})
    if (!response?.ok()) throw Error('article request '+target.slug)
    const match = await page.waitForFunction(parts => {
      const lines = document.body.innerText.split('\n').map(s=>s.trim()).filter(s=>s.length>0 && s.length<220)
      return lines.find(line => parts.every(p=>line.toLowerCase().includes(p))) || false
    },target.fragments,{timeout:18000})
    const line=await match.jsonValue()
    const phrase=target.fragments[0]
    const value=target.slug.startsWith('papers/hunyuan-') ? line.slice(line.toLowerCase().indexOf(phrase),line.toLowerCase().indexOf(phrase)+phrase.length) : line
    rows.push({slug:target.slug,url:target.url,http:response.status(),final:page.url(),title:await page.title(),
               visible_text:value})
  }
  return {rows}
}
