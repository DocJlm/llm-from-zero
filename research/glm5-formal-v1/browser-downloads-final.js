async page => {
 const expected=[
  {
    "site": "/labs/131-glm5-async-credit/cpu-provenance-v2.json",
    "bytes": 423,
    "sha256": "373762fc1b6faa80310b933c96952bc9e469562e0b242d405cf628cb96efb173"
  },
  {
    "site": "/labs/131-glm5-async-credit/cpu-reference-v2.json",
    "bytes": 66949,
    "sha256": "98883f1bb898d686d24e2d49d555be5ea59bca9ae2ecc04f72eca6905c906092"
  },
  {
    "site": "/labs/131-glm5-async-credit/glm5-async-credit-v1.zip",
    "bytes": 69937,
    "sha256": "3982a226e94c4d0e74ba17302c0e41c9161f7f58caa998cd83646c2e8e7c988c"
  },
  {
    "site": "/labs/131-glm5-async-credit/run.py.txt",
    "bytes": 8153,
    "sha256": "76b3d31fa71a7069331dd77769053ba9bc65f00a4c4c7857c1bce13310569217"
  },
  {
    "site": "/labs/131-glm5-async-credit/source-manifest-v1.json",
    "bytes": 24472,
    "sha256": "911af40c856bff80c7ff973d69c2343ca44c06648540db46acd59b1fa930d128"
  },
  {
    "site": "/labs/131-glm5-async-credit/source-notes-v1.txt",
    "bytes": 2547,
    "sha256": "ff0469bcc3b3e644800c2f7da6e8cf83d9a6b731e9f3752ebef4686b441a7e36"
  },
  {
    "site": "/labs/131-glm5-async-credit/training-design-v1.txt",
    "bytes": 8630,
    "sha256": "f676d3ad39334037662ee6c38ad84a21245718fe99f6f21b104aab5d44666978"
  },
  {
    "site": "/labs/131-glm5-async-credit/SHA256SUMS.txt",
    "bytes": 610,
    "sha256": "82c3194beb601cb880dc1f6a0389dc82b75ac43f2dcf6d20e2b9e9f14c22d3a7"
  }
]
 const assets=await page.evaluate(async list=>{const out=[];for(const a of list){const r=await fetch(location.origin+'/llm-from-zero'+a.site);const b=await r.arrayBuffer(),h=await crypto.subtle.digest('SHA-256',b);out.push({site:a.site,status:r.status,bytes:b.byteLength,sha256:[...new Uint8Array(h)].map(n=>n.toString(16).padStart(2,'0')).join('')})}return out},expected)
 for(const a of assets){const e=expected.find(x=>x.site===a.site);if(a.status!==200||a.bytes!==e.bytes||a.sha256!==e.sha256)throw new Error('asset identity '+a.site)}
 const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'Lab131完整练习包',exact:true}).click()]);const downloaded='output/playwright/glm5-formal/final/download-v1.zip';await download.saveAs(downloaded);if(await download.failure())throw new Error('download failed')
 const screenshots=[]
 for(const [width,height,name] of [[1365,1000,'desktop'],[390,844,'390']]){await page.setViewportSize({width,height});await page.locator('.vp-doc h2').nth(1).evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));const path='output/playwright/glm5-formal/final/lab-download-'+name+'.png';await page.screenshot({path});screenshots.push(path);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('overflow')}
 await page.setViewportSize({width:1365,height:1000})
 return {passed:true,assets,downloaded,download_name:download.suggestedFilename(),screenshots}
}
