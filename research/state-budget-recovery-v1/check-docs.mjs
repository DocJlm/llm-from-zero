import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import katex from 'katex';
const d='research/state-budget-recovery-v1',lab='labs/147-state-budget';let formulas=0,links=0;const rows=[];
for(const file of [lab+'/README.md',lab+'/training-design.md',lab+'/SOURCES.md',lab+'/LICENSE.md',...['model-candidate.md','paper-candidate.md','t1-candidate.md'].map(n=>d+'/'+n)]){
 const raw=fs.readFileSync(file),s=raw.toString(),name=path.basename(file);const sections=(s.match(/^## /gm)||[]).length,answers=(s.match(/<summary>/g)||[]).length;
 if((name==='README.md'||name.endsWith('candidate.md'))&&(sections!==8||answers!==6))throw Error(file);if(name==='training-design.md'&&sections!==8)throw Error(file);if(/\uFFFD|TODO|TBD/.test(s))throw Error('Placeholder '+file);
 for(const m of s.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{displayMode:true,throwOnError:true,strict:'error'});formulas++}
 for(const m of s.matchAll(/\]\(([^)]+)\)/g)){const href=m[1];if(/^(https?:|#)/.test(href))continue;const target=href.startsWith('/zh-cn/')?'docs'+href.split('#')[0]+'.md':path.resolve(path.dirname(file),href.split('#')[0]);if(!fs.existsSync(target))throw Error('Missing '+href);links++}
 rows.push({path:file,sections,answers,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex')})
}
if(formulas!==6)throw Error('Formula scope '+formulas);fs.writeFileSync(d+'/docs-check.json',JSON.stringify({passed:true,files:rows,strict_display_formulas:formulas,local_links:links,formal_integration:false},null,2)+'\n',{flag:'wx'});console.log({passed:true,files:rows.length,formulas,links});
