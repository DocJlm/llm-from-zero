import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
const here=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(here,'../..');
const files=['research/glm-next-primary-v1/model-candidate.md','research/glm-next-primary-v1/paper-candidate.md','labs/132-bebop-rejection/README.md','labs/132-bebop-rejection/training-design.md','research/reading/glm-next-primary-v1.md'];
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
 return {file,sections,answers,bytes:Buffer.byteLength(source)};
});
if(formulas!==4)throw new Error('formula count');
const report={rows,local_links:links,strict_katex_formulas:formulas,site_build:false};
fs.writeFileSync(path.join(here,'content-checks.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
