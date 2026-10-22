import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import crypto from 'node:crypto';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
const here=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(here,'../..');
const files=['research/mhc-primary-v1/paper-candidate.md','labs/135-mhc-mixing/README.md','labs/135-mhc-mixing/training-design.md','research/reading/mhc-primary-v1.md','research/glm53-primary-v1/model-candidate.md'];
const md=new MarkdownIt({html:true});let links=0,formulas=0;
const rows=files.map(file=>{
 const source=fs.readFileSync(path.join(root,file),'utf8');
 if(!md.render(source).length||source.includes('\uFFFD'))throw new Error('encoding/render '+file);
 for(const m of source.matchAll(/\]\(([^)]+)\)/g)){
  if(/^(https?:|#)/.test(m[1]))continue;
  if(!fs.existsSync(path.resolve(root,path.dirname(file),m[1].split('#')[0])))throw new Error('missing '+file+' '+m[1]);
  links++;
 }
 for(const m of source.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{throwOnError:true,strict:'error',displayMode:true});formulas++;}
 const sections=(source.match(/^## /gm)||[]).length,answers=(source.match(/<details>/g)||[]).length;
 if(file.endsWith('candidate.md')&&(sections!==8||answers!==6))throw new Error('structure '+file);
 if(answers&&((source.match(/<\/summary>/g)||[]).length!==answers||(source.match(/<\/details>/g)||[]).length!==answers))throw new Error('answer boundaries');
 return {file,sections,answers,bytes:Buffer.byteLength(source),sha256:crypto.createHash('sha256').update(source).digest('hex')};
});
if(formulas!==5)throw new Error('formula count');
const report={passed:true,rows,local_file_links:links,fragment_targets_checked:false,strict_katex_formulas:formulas,site_build:false,browser_acceptance:false};
fs.writeFileSync(path.join(here,'content-checks.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(report));
