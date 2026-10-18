async page => {
  const response=await page.request.get(page.url())
  const source=await response.text()
  const rows=await page.evaluate(html=>{
    const original=new DOMParser().parseFromString(html,'text/html')
    const mismatch=(a,b)=>{
      if(a===b)return null
      let i=0;while(i<Math.min(a.length,b.length)&&a[i]===b[i])i++
      return {offset:i,server:a.slice(Math.max(0,i-70),i+130),client:b.slice(Math.max(0,i-70),i+130)}
    }
    return Array.from(document.querySelectorAll('[data-unified-mode]')).map(client=>{
      const mode=client.dataset.unifiedMode,server=original.querySelector('[data-unified-mode="'+mode+'"]')
      return {mode,heading_ids:[server.querySelector('h3').id,client.querySelector('h3').id],
        record_diff:mismatch(server.querySelector('details.raw pre').textContent,client.querySelector('details.raw pre').textContent),
        visible_text_diff:mismatch(server.cloneNode(true).textContent,client.cloneNode(true).textContent)}
    })
  },source)
  return {passed:response.ok(),scope:'read-only server HTML versus hydrated DOM; diagnose exact source of mismatch',rows}
}
