import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';import MarkdownIt from 'markdown-it';
const here=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(here,'../..');
const md=new MarkdownIt({html:true});let links=0;
const files=['research/minimax01-code-v1/model-candidate.md','research/minimax01-code-v1/code-study.md','research/reading/minimax01-code-v1.md','research/minimax01-code-v1/SOURCES-LICENSE.md'];
const rows=files.map(file=>{
 const text=fs.readFileSync(path.join(root,file),'utf8');
 if(text.includes('\uFFFD')||!md.render(text).length)throw new Error('render '+file);
 for(const m of text.matchAll(/\]\(([^)]+)\)/g)){
  if(/^(https?:|#)/.test(m[1]))continue;
  if(!fs.existsSync(path.resolve(root,path.dirname(file),m[1].split('#')[0])))throw new Error('missing '+m[1]);links++;
 }
 const sections=(text.match(/^## /gm)||[]).length,answers=(text.match(/<details>/g)||[]).length;
 if(/model-candidate|code-study/.test(file)&&(sections!==8||answers!==6))throw new Error('structure '+file);
 if((text.match(/<\/details>/g)||[]).length!==answers||(text.match(/<\/summary>/g)||[]).length!==answers)throw new Error('answer tags');
 return {path:file,sections,answers,bytes:Buffer.byteLength(text),sha256:crypto.createHash('sha256').update(text).digest('hex')};
});
const report={passed:true,rows,local_file_links:links,fragments_checked:false,formulas:0,site_build:false,browser_acceptance:false};
fs.writeFileSync(path.join(here,'content-checks.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(report));
