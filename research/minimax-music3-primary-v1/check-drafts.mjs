import fs from 'node:fs';import crypto from 'node:crypto';import katex from 'katex';
const dir='research/minimax-music3-primary-v1',files=[];
for(const name of ['model-candidate.md','experiment-design.md']){
 const path=dir+'/'+name,raw=fs.readFileSync(path),s=raw.toString('utf8');const sections=(s.match(/^## /gm)||[]).length,answers=(s.match(/<details>/g)||[]).length;
 if(sections!==8||answers!==(name.startsWith('model')?6:0)||s.includes('\uFFFD'))throw new Error('structure '+name);
 let formulas=0;for(const m of s.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{throwOnError:true,strict:'error',displayMode:true});formulas++;}
 files.push({path,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex'),sections,answers,formulas});
}
const r={passed:true,files,scope:'Draft structure and strictKaTeX only;not formal website integration'};fs.writeFileSync(dir+'/'+(process.argv[2]||'draft-check.json'),JSON.stringify(r,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(r));
