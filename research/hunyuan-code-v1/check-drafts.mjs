import fs from 'node:fs';import path from 'node:path';import katex from 'katex';import crypto from 'node:crypto';import {fileURLToPath} from 'node:url';
const dir=path.dirname(fileURLToPath(import.meta.url));
const records=[];let formulas=0;
for(const name of ['model-candidate.md','paper-candidate.md','experiment-design.md']){
 const p=path.join(dir,name),s=fs.readFileSync(p,'utf8'),sections=[...s.matchAll(/^## /gm)].length;
 if(sections!==8)throw Error(name+' sections '+sections);
 const answers=[...s.matchAll(/<summary>/g)].length;if(answers!==(name==='experiment-design.md'?0:6))throw Error('answers');
 for(const m of s.matchAll(/\$\$([\s\S]+?)\$\$/g)){katex.renderToString(m[1],{displayMode:true,throwOnError:true,strict:'error'});formulas++}
 if(s.includes('待补正文')||s.includes('TODO'))throw Error('placeholder');
 records.push({path:'research/hunyuan-code-v1/'+name,sections,answers,bytes:fs.statSync(p).size,sha256:crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex')});
}
if(formulas!==8)throw Error('formula count');
const r={passed:true,files:records,strict_display_formulas:formulas,formal_integration:false,planned_CLI_implemented:false};fs.writeFileSync(path.join(dir,'draft-check.json'),JSON.stringify(r,null,2)+'\n');console.log(r);
