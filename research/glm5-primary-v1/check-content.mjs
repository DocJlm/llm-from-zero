import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import katex from 'katex';
import MarkdownIt from 'markdown-it';
const here=path.dirname(fileURLToPath(import.meta.url));
const root=path.resolve(here,'../..');
const files=['research/glm5-primary-v1/model-candidate.md','research/glm5-primary-v1/paper-candidate.md','labs/131-glm5-async-credit/README.md','labs/131-glm5-async-credit/training-design.md','research/reading/glm5-primary-v1.md'];
const md=new MarkdownIt({html:true});
let links=0,formulas=0;
const rows=files.map((file)=>{
 const text=fs.readFileSync(path.join(root,file),'utf8');
 const html=md.render(text);
 if(!html.length || text.includes('\uFFFD'))throw new Error(`encoding/render ${file}`);
 for(const m of text.matchAll(/\]\(([^)]+)\)/g)){
  const target=m[1];
  if(/^(https?:|#)/.test(target))continue;
  if(!fs.existsSync(path.resolve(path.dirname(path.join(root,file)),target.split('#')[0])))throw new Error(`missing ${file} => ${target}`);
  links++;
 }
 for(const m of text.matchAll(/\$\$([\s\S]*?)\$\$/g)){
  katex.renderToString(m[1],{displayMode:true,throwOnError:true,strict:'error'});formulas++;
 }
 const sections=(text.match(/^## /gm)||[]).length;
 const answers=(text.match(/<details>/g)||[]).length;
 if(file.endsWith('candidate.md')&&(sections!==8||answers!==6))throw new Error(`structure ${file}`);
 return {file,sections,answers,utf8_bytes:Buffer.byteLength(text)};
});
if(formulas!==4)throw new Error(`formula count ${formulas}`);
const catalog=JSON.parse(fs.readFileSync(path.join(root,'docs/.vitepress/theme/data/catalog.json'),'utf8'));
const result={markdown_files:files.length,local_links:links,strict_katex_formulas:formulas,rows,catalog_shape:Array.isArray(catalog)?'array':Object.keys(catalog)};
fs.writeFileSync(path.join(here,'content-checks.json'),JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify(result));
