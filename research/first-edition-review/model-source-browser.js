async page=>{
  const urls=__URLS__
  const items=[]
  for(const url of urls){
    const row={url}
    try{
      const reply=await page.goto(url,{waitUntil:'domcontentloaded',timeout:30000})
      row.http=reply.status()
      await page.waitForFunction(()=>document.querySelector('h1')?.innerText.trim().length>0,{},{timeout:15000})
      row.heading=await page.locator('h1').first().innerText()
      row.text_length=await page.locator('body').evaluate(el=>el.innerText.trim().length)
    } catch(e){row.failure=String(e.message).split('\n')[0].slice(0,140)}
    row.final=page.url()
    row.title=await page.title()
    items.push(row)
  }
  return {items}
}
