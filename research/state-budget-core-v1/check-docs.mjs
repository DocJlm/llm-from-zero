import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import katex from 'katex';
const dir='labs/147-state-budget';let formulas=0,links=0;const rows=[];
for(const name of ['README.md','training-design.md','SOURCES.md','LICENSE.md']){
 const file=dir+'/'+name,raw=fs.readFileSync(file),s=raw.toString();const sections=(s.match(/^## /gm)||[]).length,answers=(s.match(/<summary>/g)||[]).length;
 if((name==='README.md'&&(sections!==8||answers!==6))||(name==='training-design.md'&&sections!==8)||/\uFFFD|TODO|TBD/.test(s))throw Error('Structure '+name);
 for(const m of s.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{displayMode:true,throwOnError:true,strict:'error'});formulas++}
 for(const m of s.matchAll(/\]\(([^)]+)\)/g)){const href=m[1];if(/^(https?:|#)/.test(href))continue;if(!fs.existsSync(path.resolve(dir,href.split('#')[0])))throw Error('Missing '+href);links++}
 rows.push({path:file,sections,answers,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex')})
}
fs.writeFileSync('research/state-budget-core-v1/docs-check-v2.json',JSON.stringify({passed:true,files:rows,strict_display_formulas:formulas,local_links:links,formal_integration:false,complete_training_design:true},null,2)+'\n',{flag:'wx'});console.log({passed:true,formulas,links});
