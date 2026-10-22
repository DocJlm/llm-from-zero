import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import MarkdownIt from 'markdown-it';import katex from 'katex';import {fileURLToPath} from 'node:url';
const here=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(here,'../..'),md=new MarkdownIt({html:true});let links=0,formulas=0;
const files=['labs/136-lightning-state/README.md','labs/136-lightning-state/training-design.md','labs/136-lightning-state/SOURCES.md','research/lightning-lab-v1/model-candidate.md','research/lightning-lab-v1/paper-candidate.md','research/reading/lightning-lab-v1.md'];
const rows=files.map(file=>{const s=fs.readFileSync(path.join(root,file),'utf8');if(s.includes('\uFFFD')||!md.render(s).length)throw new Error('render '+file);
for(const m of s.matchAll(/\]\(([^)]+)\)/g)){if(/^(https?:|#)/.test(m[1]))continue;if(!fs.existsSync(path.resolve(root,path.dirname(file),m[1].split('#')[0])))throw new Error('link '+m[1]);links++;}
for(const m of s.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{throwOnError:true,strict:'error',displayMode:true});formulas++;}
const sections=(s.match(/^## /gm)||[]).length,answers=(s.match(/<details>/g)||[]).length;
if(/README|model-candidate|paper-candidate/.test(file)&&(sections!==8||answers!==6))throw new Error('structure '+file);
if((s.match(/<\/details>/g)||[]).length!==answers||(s.match(/<\/summary>/g)||[]).length!==answers)throw new Error('answers');
return {path:file,sections,answers,bytes:Buffer.byteLength(s),sha256:crypto.createHash('sha256').update(s).digest('hex')};});
const out={passed:true,rows,local_file_links:links,strict_formulas:formulas,fragments_checked:false,site_build:false,browser_acceptance:false};fs.writeFileSync(path.join(here,'content-checks.json'),JSON.stringify(out,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(out));
