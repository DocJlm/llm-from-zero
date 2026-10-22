async page => {
 const expected=[
  {
    "site": "/labs/130-glmv-curriculum-sampling/case-v1.json",
    "bytes": 645,
    "sha256": "92f8b00c5c255a9ac1efba329198215df51e471f9777b0e0251be61f470f7560"
  },
  {
    "site": "/labs/130-glmv-curriculum-sampling/cpu-reference-v1.json",
    "bytes": 11391,
    "sha256": "4ba56282c98c5e026799ca86b1a420b5b6ed886f065174cbfa44891ea3c57802"
  },
  {
    "site": "/labs/130-glmv-curriculum-sampling/glmv-curriculum-sampling-v1.zip",
    "bytes": 67863,
    "sha256": "3e500e446f834cbf984d07c8f2def7155dab520e0600f84c687a85a3e761375f"
  },
  {
    "site": "/labs/130-glmv-curriculum-sampling/paper-arithmetic-v1.json",
    "bytes": 8227,
    "sha256": "b36ebc1931ce741cfb3e412172ed733a51457546b9977d6d7f195f8260d057cd"
  },
  {
    "site": "/labs/130-glmv-curriculum-sampling/research-design-v1.txt",
    "bytes": 7671,
    "sha256": "0393bff0369d99f9f53471f89c26c1354236671d4d222bfa5ccebf1cd6940275"
  },
  {
    "site": "/labs/130-glmv-curriculum-sampling/run.py.txt",
    "bytes": 6955,
    "sha256": "d2d175cba7c6900a0631476a1b59490d2d85f623e441f28dfa0cfef93c236c11"
  },
  {
    "site": "/labs/130-glmv-curriculum-sampling/source-manifest-v1.json",
    "bytes": 74554,
    "sha256": "94536c6a1336164d91de95bf7f58e4886725bfe2429a4e2cd5b08e847149d124"
  },
  {
    "site": "/labs/130-glmv-curriculum-sampling/source-notes-v1.txt",
    "bytes": 2641,
    "sha256": "bb72ccc5d632aa1eb94a2bc3106ba428ebefdcb961f9d2d3d124190092279bea"
  },
  {
    "site": "/labs/130-glmv-curriculum-sampling/SHA256SUMS.txt",
    "bytes": 698,
    "sha256": "24932cc9dc92dae181732173ba7e0681d34146e95e43547584673dd4b255d6c8"
  }
]
 const assets=await page.evaluate(async list=>{const out=[];for(const a of list){const r=await fetch(location.origin+'/llm-from-zero'+a.site);const b=await r.arrayBuffer(),h=await crypto.subtle.digest('SHA-256',b);out.push({site:a.site,status:r.status,bytes:b.byteLength,sha256:[...new Uint8Array(h)].map(n=>n.toString(16).padStart(2,'0')).join('')})}return out},expected)
 for(const a of assets){const e=expected.find(x=>x.site===a.site);if(a.status!==200||a.bytes!==e.bytes||a.sha256!==e.sha256)throw new Error('asset identity '+a.site)}
 const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'Lab130完整练习包',exact:true}).click()]);const downloaded='output/playwright/glmv-formal/download-v1.zip';await download.saveAs(downloaded);if(await download.failure())throw new Error('download failed')
 const screenshots=[]
 for(const [width,height,name] of [[1365,1000,'desktop'],[390,844,'390']]){await page.setViewportSize({width,height});await page.locator('.vp-doc h2').nth(1).evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'));const path='output/playwright/glmv-formal/lab-download-'+name+'.png';await page.screenshot({path});screenshots.push(path);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('overflow')}
 await page.setViewportSize({width:1365,height:1000})
 return {passed:true,assets,downloaded,download_name:download.suggestedFilename(),screenshots}
}
