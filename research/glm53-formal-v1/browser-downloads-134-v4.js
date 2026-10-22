async page => {
 const expected=[{"path": "docs/public/labs/134-sao-credit/cpu-provenance-v1.json", "url": "/labs/134-sao-credit/cpu-provenance-v1.json", "bytes": 465, "sha256": "d7127187b69beff80dc5851aded2f57593adc4231189c07fc8ac7209c8e84951"}, {"path": "docs/public/labs/134-sao-credit/cpu-reference-v1.json", "url": "/labs/134-sao-credit/cpu-reference-v1.json", "bytes": 921463, "sha256": "b4b124574602ad160a3d18f7fa2fec944ac03298de514bbf03a1e961dac77116"}, {"path": "docs/public/labs/134-sao-credit/run.py.txt", "url": "/labs/134-sao-credit/run.py.txt", "bytes": 9397, "sha256": "b832d002ad023737e7d0f8e8b73b93694f5f8535322f4678cbf5237307903042"}, {"path": "docs/public/labs/134-sao-credit/sao-credit-v1.zip", "url": "/labs/134-sao-credit/sao-credit-v1.zip", "bytes": 39702, "sha256": "7b7817177096a4689968b124c481579fa7c3103905550593e4b0d316f6164fa3"}, {"path": "docs/public/labs/134-sao-credit/SHA256SUMS.txt", "url": "/labs/134-sao-credit/SHA256SUMS.txt", "bytes": 513, "sha256": "af9330d10dfdbae3584e6b572fff15d2d51d80e3d5e31381774d63605d2f06d2"}, {"path": "docs/public/labs/134-sao-credit/source-notes-v1.txt", "url": "/labs/134-sao-credit/source-notes-v1.txt", "bytes": 964, "sha256": "9c82daeddc96863ca0c33fa41849a43bb7a1d1c91cee8dd41a8763d5989a17db"}, {"path": "docs/public/labs/134-sao-credit/training-design-v1.txt", "url": "/labs/134-sao-credit/training-design-v1.txt", "bytes": 6024, "sha256": "80db9f7ee7641ce893d6eee387390c1f0568ff0c1b8e831ad018effed996c8ae"}]
 const assets=await page.evaluate(async list=>{
  const out=[]
  for(const a of list){const r=await fetch(location.origin+'/llm-from-zero'+a.url);const b=await r.arrayBuffer(),digest=await crypto.subtle.digest('SHA-256',b);out.push({url:a.url,status:r.status,bytes:b.byteLength,sha256:[...new Uint8Array(digest)].map(n=>n.toString(16).padStart(2,'0')).join('')})}
  return out
 },expected)
 for(let i=0;i<assets.length;i++){const a=assets[i],e=expected[i];if(a.status!==200||a.bytes!==e.bytes||a.sha256!==e.sha256)throw new Error('asset bytes mismatch '+a.url)}
 const lab=page.url().endsWith('/index-pool')?'133':page.url().endsWith('/sao-credit')?'134':'135'
 const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'Lab'+lab+'完整练习包',exact:true}).click()])
 const saved='output/playwright/glm53-formal/final-v4/download-'+lab+'.zip';await download.saveAs(saved);if(await download.failure())throw new Error('download failed')
 const link=page.getByRole('link',{name:'Lab'+lab+'完整练习包',exact:true})
 await page.setViewportSize({width:390,height:844});await link.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-110))
 await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'))
 const screenshot='output/playwright/glm53-formal/final-v4/download-'+lab+'-390.png';await page.screenshot({path:screenshot})
 if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('download section overflow')
 await page.setViewportSize({width:1365,height:1000})
 const report={passed:true,lab,assets,saved,suggestedName:download.suggestedFilename(),screenshots:[screenshot]}
 page.__glm53Audit.downloads??=[];page.__glm53Audit.downloads.push(report);return report
}
