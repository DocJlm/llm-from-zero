async page => {
  await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'先数清楚，你究竟比较了什么',exact:true}).click();await page.waitForURL('**/labs/research-question');
  const assets=[{"site": "/labs/115-research-question/research-question-v1.zip", "bytes": 11438, "sha256": "11bb55c06486135fd8d7882e63f2393835a109c1d50b988ffdc3f13520e31ef3", "members": ["LICENSE.md", "THIRD_PARTY_NOTICES.md", "labs/115-research-question/README.md", "labs/115-research-question/author-cases-v1.json", "labs/115-research-question/study-question-v1.json", "labs/115-research-question/summarize_v1.py", "labs/115-research-question/test_summary_v1.py", "labs/115-research-question/results/reference-v1/summary/report.json"]}, {"site": "/labs/115-research-question/study-question-v1.json", "source": "labs/115-research-question/study-question-v1.json", "bytes": 2222, "sha256": "575871c21bef9e29bbba23e5a1b3d2d22079e080eacb23660bfcd5972cc5473e"}, {"site": "/labs/115-research-question/author-cases-v1.json", "source": "labs/115-research-question/author-cases-v1.json", "bytes": 1220, "sha256": "b65427db818156554e82b39a0b6825c78be83cc891a94f951c33f3b7f1ad110c"}];
  const observed=await page.locator('.vp-doc a[href],.vp-doc img[src]').evaluateAll(es=>es.map(e=>e.getAttribute('href')||e.getAttribute('src')).filter(x=>x.includes('/labs/115-research-question/')));
  const records=await page.evaluate(async assets=>{
    const out=[];
    for(const asset of assets){
      const url='/llm-from-zero'+asset.site,response=await fetch(url),bytes=await response.arrayBuffer();
      const sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
      out.push({url,status:response.status,bytes:bytes.byteLength,sha256,passed:response.ok&&bytes.byteLength===asset.bytes&&sha256===asset.sha256});
    }
    return out;
  },assets);
  await page.locator('.vp-doc').getByRole('link',{name:'课程互动',exact:true}).click();await page.waitForURL('**/17-independent-research/formulating-research-questions');
  return {passed:records.every(r=>r.passed)&&observed.length===4&&observed.every(x=>x.startsWith('/llm-from-zero/labs/115-research-question/')),observed,records,diagnostics:page.researchQA};
}
