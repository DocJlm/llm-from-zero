async page => {
  const searchLanding={url:page.url(),top:await page.locator('.vp-doc h2').nth(2).evaluate(el=>el.getBoundingClientRect().top)}
  if(!searchLanding.url.includes('#_3-')||searchLanding.top<0||searchLanding.top>600)throw new Error('search anchor landing')
  const assets=await page.locator('.vp-doc a[href*="/labs/125-tinystories-audit/"]').evaluateAll(async links=>{
    const rows=[]
    for(const a of links){const response=await fetch(a.href);const bytes=await response.arrayBuffer();const digest=await crypto.subtle.digest('SHA-256',bytes);rows.push({url:a.href,status:response.status,bytes:bytes.byteLength,sha256:Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,'0')).join('')})}
    return rows
  })
  if(assets.length!==6||assets.some(r=>r.status!==200))throw new Error('download links')
  const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'Lab125完整练习包',exact:true}).click()])
  const downloaded='output/playwright/tinystories-formal/download-v2.zip'
  await download.saveAs(downloaded)
  if(await download.failure())throw new Error('download failed')
  const screens=[]
  async function shot(name,index){await page.locator('.vp-doc h2').nth(index).evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'));const file='output/playwright/tinystories-formal/'+name+'.png';await page.screenshot({path:file});screens.push(file);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('overflow')}
  await shot('lab-desktop-download',0)
  await page.setViewportSize({width:390,height:844});await shot('lab-390-light',0)
  await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'));await shot('lab-320-dark-code',1)
  await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'))
  return {passed:true,searchLanding,assets,downloaded,download_name:download.suggestedFilename(),screenshots:screens,code_blocks:await page.locator('.vp-doc pre').count()}
}
