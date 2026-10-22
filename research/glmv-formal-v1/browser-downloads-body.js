async page => {
 const expected=__ASSETS__
 const assets=await page.evaluate(async list=>{const out=[];for(const a of list){const r=await fetch(location.origin+'/llm-from-zero'+a.site);const b=await r.arrayBuffer(),h=await crypto.subtle.digest('SHA-256',b);out.push({site:a.site,status:r.status,bytes:b.byteLength,sha256:[...new Uint8Array(h)].map(n=>n.toString(16).padStart(2,'0')).join('')})}return out},expected)
 for(const a of assets){const e=expected.find(x=>x.site===a.site);if(a.status!==200||a.bytes!==e.bytes||a.sha256!==e.sha256)throw new Error('asset identity '+a.site)}
 const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'Lab130完整练习包',exact:true}).click()]);const downloaded='output/playwright/glmv-formal/download-v1.zip';await download.saveAs(downloaded);if(await download.failure())throw new Error('download failed')
 const screenshots=[]
 for(const [width,height,name] of [[1365,1000,'desktop'],[390,844,'390']]){await page.setViewportSize({width,height});await page.locator('.vp-doc h2').nth(1).evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'));const path='output/playwright/glmv-formal/lab-download-'+name+'.png';await page.screenshot({path});screenshots.push(path);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('overflow')}
 await page.setViewportSize({width:1365,height:1000})
 return {passed:true,assets,downloaded,download_name:download.suggestedFilename(),screenshots}
}
