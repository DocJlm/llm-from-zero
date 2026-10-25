import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import katex from 'katex';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const md=new MarkdownIt({html:true}),rows=[];
for(const name of fs.readdirSync(path.join(dir,'candidates')).filter(s=>s.endsWith('.md')).sort()){
 const p=path.join(dir,'candidates',name),raw=fs.readFileSync(p,'utf8'),{data,content}=matter(raw);
 assert(data.title && data.description);
 const sections=[...content.matchAll(/^## /gm)].length,answers=[...content.matchAll(/<details>/g)].length;
 assert.equal(sections,8); assert.equal(answers,6);assert.equal([...content.matchAll(/<\/details>/g)].length,6);
 const formulas=[...content.matchAll(/\$\$([\s\S]*?)\$\$/g)].map(m=>m[1]);
 for(const tex of formulas)katex.renderToString(tex,{displayMode:true,throwOnError:true,strict:'error'});
 let localLinks=0;
 for(const token of md.parse(content,{}))for(const c of token.children??[]){
  if(c.type!=='link_open')continue;const href=c.attrGet('href');if(/^(https?:|#)/.test(href))continue;
  const stripped=decodeURIComponent(href.split('#')[0]);let target=stripped.startsWith('/')?path.join(root,'docs',stripped):path.resolve(path.dirname(p),stripped);
  if(!path.extname(target))target+='.md';assert(fs.existsSync(target),`${name}: ${href}`);localLinks++;
 }
 assert(!/TODO|待补|占位正文/.test(content));assert(content.length>1800);
 const html=md.render(content);assert(html.includes('<details>'));
 rows.push({path:path.relative(root,p).replaceAll('\\','/'),sections,answers,formulas:formulas.length,localLinks,characters:content.length,html_rendered:true});
}
assert.equal(rows.length,4);
const result={passed:true,pages:4,sections:rows.reduce((n,r)=>n+r.sections,0),answers:rows.reduce((n,r)=>n+r.answers,0),strict_formulas:rows.reduce((n,r)=>n+r.formulas,0),local_links:rows.reduce((n,r)=>n+r.localLinks,0),rows,formal_integration:false,production_build:false,browser_review:false};
fs.writeFileSync(path.join(dir,'content-check-v2.json'),JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(result));
