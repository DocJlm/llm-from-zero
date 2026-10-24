from pathlib import Path
import json
D=Path(__file__).resolve().parent
start="""async page => {
 page.__ocrAudit={started:new Date().toISOString(),errors:[],console:[],failedRequests:[]};
 page.on('pageerror',e=>page.__ocrAudit.errors.push(String(e)));
 page.on('console',m=>{if(['error','warning'].includes(m.type()))page.__ocrAudit.console.push({type:m.type(),text:m.text()})});
 page.on('requestfailed',r=>page.__ocrAudit.failedRequests.push({url:r.url(),failure:r.failure()}));
 await page.locator('[data-ocr-faithful]').waitFor();
 return await page.evaluate("""
(D/'pw-interactions.js').write_text(start+(D/'browser-interactions.js').read_text(encoding='utf8')+');\n}',encoding='utf8')
pagecheck=(D/'browser-page-check.js').read_text(encoding='utf8')
body=(D/'pw-layout-body.js').read_text(encoding='utf8')
(D/'pw-layout.js').write_text(body.replace('PAGE_CHECK_FUNCTION',pagecheck),encoding='utf8')
