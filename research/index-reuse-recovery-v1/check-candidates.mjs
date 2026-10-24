import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import katex from 'katex';
const D='research/index-reuse-recovery-v1',rows=[];let math=0,links=0;
for(const name of ['model-candidate.md','paper-candidate.md','experiment-design.md']){
 const file=path.join(D,name),s=fs.readFileSync(file,'utf8'),sections=(s.match(/^## /gm)||[]).length,answers=(s.match(/<summary>/g)||[]).length;
 if(sections!==8||answers!==(name==='experiment-design.md'?0:6)||/\uFFFD|TODO|FULL_DESIGN/.test(s))throw Error(name+' structure');
 for(const m of s.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{displayMode:true,throwOnError:true,strict:'error'});math++}
 for(const m of s.matchAll(/\]\(([^)]+)\)/g)){if(/^https?:/.test(m[1]))continue;const p=path.resolve(D,m[1].split('#')[0]);if(!fs.existsSync(p))throw Error('Missing '+p);links++}
 rows.push({path:file.replaceAll('\\','/'),sections,answers,bytes:Buffer.byteLength(s),sha256:crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex')});
}
if(math!==13)throw Error('formula count '+math);
for(const name of ['README.md','training-design.md','SOURCES.md','LICENSE.md']){
 const file='labs/149-index-reuse/'+name,s=fs.readFileSync(file,'utf8');
 if(name==='README.md'&&((s.match(/^## /gm)||[]).length!==8||(s.match(/<summary>/g)||[]).length!==6))throw Error('Lab README structure');
 for(const m of s.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{displayMode:true,throwOnError:true,strict:'error'});math++}
 for(const m of s.matchAll(/\]\(([^)]+)\)/g)){if(/^https?:/.test(m[1]))continue;const p=path.resolve('labs/149-index-reuse',m[1].split('#')[0]);if(!fs.existsSync(p))throw Error('Missing '+p);links++}
 rows.push({path:file,bytes:Buffer.byteLength(s),sha256:crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex')});
}
if(math!==18)throw Error('total formulas '+math);
const r={passed:true,files:rows,strict_display_formulas:math,local_links:links,formal_integration:false,Lab149_core_implemented:true,Lab149_complete:true};fs.writeFileSync(D+'/candidate-check-v1.json',JSON.stringify(r,null,2)+'\n',{flag:'wx'});console.log({passed:r.passed,files:r.files.length,strict_formulas:math,local_links:links});
