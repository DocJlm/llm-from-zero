import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import katex from 'katex';
const dir='research/hunyuan-turbos-primary-v1',rows=[];let formulas=0,links=0;
for(const name of ['model-candidate.md','paper-candidate.md','t1-candidate.md','experiment-design.md']){
 const file=dir+'/'+name,raw=fs.readFileSync(file),s=raw.toString();const sections=(s.match(/^## /gm)||[]).length,answers=(s.match(/<summary>/g)||[]).length;
 if(sections!==8||answers!==(name==='experiment-design.md'?0:6)||(s.match(/<\/details>/g)||[]).length!==answers||/\uFFFD|TODO|TBD/.test(s))throw Error('Structure '+name);
 for(const m of s.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{displayMode:true,throwOnError:true,strict:'error'});formulas++}
 for(const m of s.matchAll(/\]\(([^)]+)\)/g)){const href=m[1];if(/^(https?:|#)/.test(href))continue;const target=href.startsWith('/zh-cn/')?'docs'+href.split('#')[0]+'.md':path.resolve(dir,href.split('#')[0]);if(!fs.existsSync(target))throw Error('Missing '+href);links++}
 rows.push({path:file,sections,answers,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex')})
}
if(formulas!==6)throw Error('Formula scope '+formulas);
const result={passed:true,files:rows,strict_display_formulas:formulas,local_links:links,reader_candidates:3,complete_design_sections:8,formal_integration:false};fs.writeFileSync(dir+'/draft-check.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(result);
