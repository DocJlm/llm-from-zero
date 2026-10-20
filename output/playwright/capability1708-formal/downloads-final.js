async page => {
  await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'比较一次能力适配，并保留旧题与原始失败',exact:true}).click();await page.waitForURL('**/labs/capability-project');
  const assets=[{"site": "/labs/122-capability-project/capability-project-v1.zip", "bytes": 10826206, "sha256": "7fa25712941d1df044761f835501ca31dc54ca05c079f3260a017fdaf6ca54fe"}, {"site": "/labs/122-capability-project/contract-v1.json", "bytes": 5002, "sha256": "c99e253a155be4a37e340dee8743f7e75518d5899ce89d35ff343ffeb480edc2"}, {"site": "/labs/122-capability-project/public-pipeline-contract-v1.json", "bytes": 3061, "sha256": "8671d3fae99b414bce38cdd9f77d905d8faccfadf5aa0cafba3cdfb9f108d5e0"}, {"site": "/labs/122-capability-project/project-report-v1.txt", "bytes": 10058, "sha256": "8aa799c35ce6a55223966a419b01d29b43889494b526a12f33020bb72a2839dd"}, {"site": "/labs/122-capability-project/public-research-v1.txt", "bytes": 15945, "sha256": "54aad1018a28338ad09d0ea66541cc2ed399c040964f7ea70cf5693f67aa9e9f"}, {"site": "/labs/122-capability-project/SHA256SUMS.txt", "bytes": 451, "sha256": "20e5f2597c730ebdfe95b2e31cdfaf7049b2fe8bd58bef42cc1c390bd77f716c"}];
  const observed=await page.locator('.vp-doc a[href],.vp-doc img[src]').evaluateAll(es=>es.map(e=>e.getAttribute('href')||e.getAttribute('src')).filter(x=>x.includes('/labs/122-capability-project/')));
  const records=await page.evaluate(async assets=>{
    const out=[];
    for(const asset of assets){
      const url='/llm-from-zero'+asset.site,response=await fetch(url),bytes=await response.arrayBuffer();
      const sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
      out.push({url,status:response.status,bytes:bytes.byteLength,sha256,passed:response.ok&&bytes.byteLength===asset.bytes&&sha256===asset.sha256});
    }
    return out;
  },assets);
  await page.locator('.vp-doc').getByRole('link',{name:'课程的同题结果查看器',exact:true}).click();await page.waitForURL('**/17-independent-research/capability-improvement-project');
  return {passed:records.every(r=>r.passed)&&observed.length===6&&observed.every(x=>x.startsWith('/llm-from-zero/labs/122-capability-project/')),observed,records,diagnostics:page.capabilityQA};
}
