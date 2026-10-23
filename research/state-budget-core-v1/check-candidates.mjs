import fs from 'node:fs';import crypto from 'node:crypto';import katex from 'katex';
const d='research/state-budget-core-v1';let formulas=0;const rows=[];
for(const name of ['model-candidate.md','paper-candidate.md','t1-candidate.md']){
 const file=d+'/'+name,raw=fs.readFileSync(file),s=raw.toString();if((s.match(/^## /gm)||[]).length!==8||(s.match(/<summary>/g)||[]).length!==6||(s.match(/<\/details>/g)||[]).length!==6)throw Error(name);
 for(const m of s.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{displayMode:true,throwOnError:true,strict:'error'});formulas++}
 for(const m of s.matchAll(/\]\(([^)]+)\)/g)){if(m[1].startsWith('/zh-cn/')&&!fs.existsSync('docs'+m[1].split('#')[0]+'.md'))throw Error(m[1])}
 rows.push({path:file,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex'),sections:8,answers:6})
}
fs.writeFileSync(d+'/candidate-check.json',JSON.stringify({passed:true,files:rows,strict_display_formulas:formulas,formal_integration:false},null,2)+'\n',{flag:'wx'});console.log({passed:true,formulas});
