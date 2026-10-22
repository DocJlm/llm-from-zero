async page => {
 const expected=__ASSETS__
 const assets=await page.evaluate(async list=>{
  const out=[]
  for(const a of list){const r=await fetch(location.origin+'/llm-from-zero'+a.url);const b=await r.arrayBuffer(),digest=await crypto.subtle.digest('SHA-256',b);out.push({url:a.url,status:r.status,bytes:b.byteLength,sha256:[...new Uint8Array(digest)].map(n=>n.toString(16).padStart(2,'0')).join('')})}
  return out
 },expected)
 for(let i=0;i<assets.length;i++){const a=assets[i],e=expected[i];if(a.status!==200||a.bytes!==e.bytes||a.sha256!==e.sha256)throw new Error('asset bytes mismatch '+a.url)}
 const lab=page.url().endsWith('/index-pool')?'133':page.url().endsWith('/sao-credit')?'134':'135'
 const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'Lab'+lab+'完整练习包',exact:true}).click()])
 const saved='output/playwright/glm53-formal/final-v2/download-'+lab+'.zip';await download.saveAs(saved);if(await download.failure())throw new Error('download failed')
 const link=page.getByRole('link',{name:'Lab'+lab+'完整练习包',exact:true})
 await page.setViewportSize({width:390,height:844});await link.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-110))
 await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'))
 const screenshot='output/playwright/glm53-formal/final-v2/download-'+lab+'-390.png';await page.screenshot({path:screenshot})
 if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('download section overflow')
 await page.setViewportSize({width:1365,height:1000})
 const report={passed:true,lab,assets,saved,suggestedName:download.suggestedFilename(),screenshots:[screenshot]}
 page.__glm53Audit.downloads??=[];page.__glm53Audit.downloads.push(report);return report
}
