import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import MarkdownIt from 'markdown-it';import katex from 'katex';
const root=process.cwd(),dir='research/cispo-lab-v1',md=new MarkdownIt({html:true});let links=0,formulas=0;
const files=['labs/137-cispo-weights/README.md','labs/137-cispo-weights/training-design.md','labs/137-cispo-weights/SOURCES.md','labs/137-cispo-weights/LICENSE.md',dir+'/model-candidate.md',dir+'/paper-candidate.md','research/reading/cispo-lab-v1.md'];
const rows=files.map(file=>{const s=fs.readFileSync(file,'utf8');if(s.includes('\uFFFD')||!md.render(s).length)throw new Error('render '+file);
 for(const m of s.matchAll(/\]\(([^)]+)\)/g)){if(/^(https?:|#)/.test(m[1]))continue;const p=path.resolve(path.dirname(file),m[1].split('#')[0]);if(!fs.existsSync(p))throw new Error('link '+p);links++;}
 for(const m of s.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{throwOnError:true,strict:'error',displayMode:true});formulas++;}
 const sections=(s.match(/^## /gm)||[]).length,answers=(s.match(/<details>/g)||[]).length;
 if((file.endsWith('/README.md')||file.includes('-candidate'))&&(sections!==8||answers!==6))throw new Error('structure');
 if((s.match(/<\/details>/g)||[]).length!==answers||(s.match(/<\/summary>/g)||[]).length!==answers)throw new Error('answer tags');
 return {path:file,sections,answers,bytes:Buffer.byteLength(s),sha256:crypto.createHash('sha256').update(s).digest('hex')};
});
if(formulas!==4)throw new Error('formula count');const out={passed:true,rows,local_links:links,strict_display_formulas:formulas,site_build:false,browser_acceptance:false};fs.writeFileSync(dir+'/'+(process.argv[2]??'content-check.json'),JSON.stringify(out,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(out));
