async page => {
  await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'用四种条件检查一个比较设计',exact:true}).click();await page.waitForURL('**/labs/controlled-comparisons');
  const assets=[{"site": "/labs/118-controlled-comparisons/controlled-comparisons-v1.zip", "bytes": 14731, "sha256": "c12277fdb4dcbb9554a55393654521c3045bbbeb3fcc4ed77cb8b469541319c9", "members": ["LICENSE.md", "THIRD_PARTY_NOTICES.md", "labs/118-controlled-comparisons/README.md", "labs/118-controlled-comparisons/author-table-v1.json", "labs/118-controlled-comparisons/study-design-v1.json", "labs/118-controlled-comparisons/compare_v1.py", "labs/118-controlled-comparisons/test_compare_v1.py", "labs/118-controlled-comparisons/results/reference-v1/execution/report.json", "START.txt", "SOURCES.txt"]}, {"site": "/labs/118-controlled-comparisons/author-table-v1.json", "source": "labs/118-controlled-comparisons/author-table-v1.json", "bytes": 1142, "sha256": "7009d630970a07b012427337c6592d3e24a23db98e7160a9b88e85ae2d0a440b"}, {"site": "/labs/118-controlled-comparisons/study-design-v1.json", "source": "labs/118-controlled-comparisons/study-design-v1.json", "bytes": 3943, "sha256": "4f89b721769ab47d46cbf3af53a7f2c9170f3a1dcd7321cbaeec9964b1885f3d"}, {"site": "/labs/118-controlled-comparisons/SHA256SUMS.txt", "bytes": 270, "sha256": "5e33632ce94407ede605152a56f3da0a93bb26a7e1efe6c561f62662cfbd50af"}];
  const observed=await page.locator('.vp-doc a[href],.vp-doc img[src]').evaluateAll(es=>es.map(e=>e.getAttribute('href')||e.getAttribute('src')).filter(x=>x.includes('/labs/118-controlled-comparisons/')));
  const records=await page.evaluate(async assets=>{
    const out=[];
    for(const asset of assets){
      const url='/llm-from-zero'+asset.site,response=await fetch(url),bytes=await response.arrayBuffer();
      const sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
      out.push({url,status:response.status,bytes:bytes.byteLength,sha256,passed:response.ok&&bytes.byteLength===asset.bytes&&sha256===asset.sha256});
    }
    return out;
  },assets);
  await page.locator('.vp-doc').getByRole('link',{name:'课程中的结果互动',exact:true}).click();await page.waitForURL('**/17-independent-research/designing-controlled-comparisons');
  return {passed:records.every(r=>r.passed)&&observed.length===4&&observed.every(x=>x.startsWith('/llm-from-zero/labs/118-controlled-comparisons/')),observed,records,diagnostics:page.researchQA};
}
