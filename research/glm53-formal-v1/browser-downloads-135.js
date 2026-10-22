async page => {
 const expected=[{"path": "docs/public/labs/135-mhc-mixing/cpu-provenance-v1.json", "url": "/labs/135-mhc-mixing/cpu-provenance-v1.json", "bytes": 422, "sha256": "8f46e6b3f34e089361b14732901f05852a913915e8ee37d48b070f4b0920b6ed"}, {"path": "docs/public/labs/135-mhc-mixing/cpu-reference-v1.json", "url": "/labs/135-mhc-mixing/cpu-reference-v1.json", "bytes": 86336, "sha256": "2512d0e7f9cc6947c140d4b62644b79dd824873be03a921f36d7af49368f1b82"}, {"path": "docs/public/labs/135-mhc-mixing/mhc-mixing-v1.zip", "url": "/labs/135-mhc-mixing/mhc-mixing-v1.zip", "bytes": 20002, "sha256": "58c8bf03e4bb6124ccb468f1ffa2710f6ad64c6f77f2cc810334aef49aec1dba"}, {"path": "docs/public/labs/135-mhc-mixing/run.py.txt", "url": "/labs/135-mhc-mixing/run.py.txt", "bytes": 8733, "sha256": "d9e364779d53a342a34569dea68f620d5f51ee7d712a5ed14d78b0992021842a"}, {"path": "docs/public/labs/135-mhc-mixing/SHA256SUMS.txt", "url": "/labs/135-mhc-mixing/SHA256SUMS.txt", "bytes": 513, "sha256": "24d53fc320d9f0f1d6c002ffe66937bb11b5c045ea669323476ca63d1ee5ba48"}, {"path": "docs/public/labs/135-mhc-mixing/source-notes-v1.txt", "url": "/labs/135-mhc-mixing/source-notes-v1.txt", "bytes": 964, "sha256": "9c82daeddc96863ca0c33fa41849a43bb7a1d1c91cee8dd41a8763d5989a17db"}, {"path": "docs/public/labs/135-mhc-mixing/training-design-v1.txt", "url": "/labs/135-mhc-mixing/training-design-v1.txt", "bytes": 6052, "sha256": "003135dee41f49ac2a98b56ba533525bd952b02dd3459af42dffd041414f1814"}]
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
