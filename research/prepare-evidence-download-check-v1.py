from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
assets=json.loads((ROOT/'research/evidence-formal-audit-v1/site-assets.json').read_text(encoding='utf-8'))
dest=ROOT/'output/playwright/evidence1618-formal/downloads.js';assert not dest.exists()
source="""async page => {
  const assets=ASSETS;
  const observed=await page.locator('.vp-doc a[href],.vp-doc img[src]').evaluateAll(es=>es.map(e=>e.getAttribute('href')||e.getAttribute('src')).filter(x=>x.includes('/labs/114-evidence/')));
  const records=await page.evaluate(async assets=>{
    const out=[];
    for(const asset of assets){
      const url='/llm-from-zero'+asset.site,response=await fetch(url),bytes=await response.arrayBuffer();
      const sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
      out.push({url,status:response.status,bytes:bytes.byteLength,sha256,passed:response.ok&&bytes.byteLength===asset.bytes&&sha256===asset.sha256});
    }
    return out;
  },assets);
  return {passed:records.every(r=>r.passed)&&observed.length>=10&&observed.every(x=>x.startsWith('/llm-from-zero/labs/114-evidence/')),observed,records,diagnostics:page.evidenceQA};
}
""".replace('ASSETS',json.dumps(assets,ensure_ascii=False))
dest.write_text(source,encoding='utf-8')
