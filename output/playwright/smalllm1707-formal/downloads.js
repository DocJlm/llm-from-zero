async page => {
  await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'从原始短文走到可复查的小语言模型项目',exact:true}).click();await page.waitForURL('**/labs/small-lm-project');
  const assets=[{"site": "/labs/121-small-lm-project/small-lm-project-v1.zip", "bytes": 4445413, "sha256": "93b3648a43d508620bdfe7fae33b9530a5ddb67624167e0567f103ec96aeef0c"}, {"site": "/labs/121-small-lm-project/profiles-v1.json", "bytes": 3601, "sha256": "a6a77cbfd66f3332c547b651b51af9faef012f97bdc0ccce0827cb1b7e279720"}, {"site": "/labs/121-small-lm-project/generation-plan-v1.json", "bytes": 1354, "sha256": "484213a2a18fa6f3dbd8cc1b183ae8032d3e6d25244fbc41a01655a53652bb95"}, {"site": "/labs/121-small-lm-project/study-material.json", "bytes": 1799, "sha256": "3979128eef9d6bd4804edb26460a721bc347520e8221cbcb74372234ba7467a0"}, {"site": "/labs/121-small-lm-project/project-report-v1.txt", "bytes": 7996, "sha256": "84beb956baf304b5cbdb09578092cac546e736c935bf28910da6d372b3032210"}, {"site": "/labs/121-small-lm-project/SHA256SUMS.txt", "bytes": 437, "sha256": "0b909990217969c418d42c0ea228c9bee5ea33d1e3b8d155e14624555fdce7da"}];
  const observed=await page.locator('.vp-doc a[href],.vp-doc img[src]').evaluateAll(es=>es.map(e=>e.getAttribute('href')||e.getAttribute('src')).filter(x=>x.includes('/labs/121-small-lm-project/')));
  const records=await page.evaluate(async assets=>{
    const out=[];
    for(const asset of assets){
      const url='/llm-from-zero'+asset.site,response=await fetch(url),bytes=await response.arrayBuffer();
      const sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
      out.push({url,status:response.status,bytes:bytes.byteLength,sha256,passed:response.ok&&bytes.byteLength===asset.bytes&&sha256===asset.sha256});
    }
    return out;
  },assets);
  await page.locator('.vp-doc').getByRole('link',{name:'课程的生成查看器',exact:true}).click();await page.waitForURL('**/17-independent-research/small-language-model-project');
  return {passed:records.every(r=>r.passed)&&observed.length===6&&observed.every(x=>x.startsWith('/llm-from-zero/labs/121-small-lm-project/')),observed,records,diagnostics:page.smallLmQA};
}
