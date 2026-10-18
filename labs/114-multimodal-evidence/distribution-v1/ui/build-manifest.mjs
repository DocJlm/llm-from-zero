import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
const root=path.resolve(import.meta.dirname,'../src/llm_evidence_assistant/web-v1'),files=[]
function visit(dir){for(const e of fs.readdirSync(dir,{withFileTypes:true})){const p=path.join(dir,e.name);if(e.isDirectory())visit(p);else{const b=fs.readFileSync(p),name=path.relative(root,p).replaceAll('\\','/');files.push({path:name,bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex'),media_type:name.endsWith('.html')?'text/html; charset=utf-8':name.endsWith('.js')?'application/javascript; charset=utf-8':name.endsWith('.svg')?'image/svg+xml':'text/css; charset=utf-8'})}}}
visit(root);fs.writeFileSync(path.resolve(root,'../web-assets-v1.json'),JSON.stringify({schema:'lab114.web.v1',files},null,2)+'\n')
console.log(JSON.stringify({web_files:files.length}))
