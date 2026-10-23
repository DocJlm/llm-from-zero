import fs from 'node:fs'
import crypto from 'node:crypto'
import katex from 'katex'
const files=['labs/142-music-hierarchy/README.md','labs/142-music-hierarchy/training-design.md','research/music-hierarchy-lab-v1/model-candidate.md'],rows=[]
for(const path of files){const b=fs.readFileSync(path),text=b.toString(),sections=[...text.matchAll(/^## /gm)].length,answers=[...text.matchAll(/<details>/g)].length,formulas=[...text.matchAll(/\$\$\s*\n([\s\S]*?)\n\$\$/g)];if(sections!==8||answers!==(path.includes('training-design')?0:6))throw new Error('structure '+path);for(const f of formulas)katex.renderToString(f[1],{throwOnError:true,strict:'error',displayMode:true});rows.push({path,bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex'),sections,answers,formulas:formulas.length})}
fs.writeFileSync('research/music-hierarchy-lab-v1/doc-check.json',JSON.stringify({passed:true,files:rows,scope:'Static structure and strict formulas; not website integration'},null,2)+'\n');console.log(JSON.stringify({passed:true,files:3,formulas:rows.reduce((n,x)=>n+x.formulas,0)}))
