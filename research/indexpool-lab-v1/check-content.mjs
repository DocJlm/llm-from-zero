import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';import MarkdownIt from 'markdown-it';import katex from 'katex';
const here=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(here,'../..');
const files=['labs/133-index-pool/README.md','labs/133-index-pool/training-design.md','research/glm53-primary-v1/model-candidate.md','research/glm53-primary-v1/experiment-design.md','research/reading/indexpool-lab-v1.md'];
const md=new MarkdownIt({html:true});let links=0,formulas=0;
const rows=files.map(file=>{
 const text=fs.readFileSync(path.join(root,file),'utf8');if(text.includes('\uFFFD')||!md.render(text).length)throw new Error('render '+file);
 for(const m of text.matchAll(/\]\(([^)]+)\)/g)){
  if(/^(https?:|#)/.test(m[1]))continue;
  if(!fs.existsSync(path.resolve(root,path.dirname(file),m[1].split('#')[0])))throw new Error('link '+file+' '+m[1]);
  links++;
 }
 for(const m of text.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{strict:'error',throwOnError:true,displayMode:true});formulas++;}
 const sections=(text.match(/^## /gm)||[]).length,answers=(text.match(/<details>/g)||[]).length;
 if((file.endsWith('/README.md')||file.endsWith('/model-candidate.md'))&&(sections!==8||answers!==6))throw new Error('structure');
 if((text.match(/<\/details>/g)||[]).length!==answers||(text.match(/<\/summary>/g)||[]).length!==answers)throw new Error('answers');
 return {path:file,sections,answers,bytes:Buffer.byteLength(text),sha256:crypto.createHash('sha256').update(text).digest('hex')};
});
if(formulas!==1)throw new Error('formula count');
const report={passed:true,rows,local_file_links:links,strict_katex_formulas:formulas,fragments_checked:false,site_build:false,browser_acceptance:false};
fs.writeFileSync(path.join(here,'content-checks.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(report));
