import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import { katex as plugin } from '@mdit/plugin-katex';
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const names=['models/olmo-history','papers/olmo-1','papers/olmo-2','labs/olmo-training','models/olmo-3','papers/olmo-3','labs/olmo-rl'];
const folder=path.join(root,'docs/zh-cn');
const drafts=names.map(name=>{
  const file=path.join(folder,name+'.md'),raw=fs.readFileSync(file,'utf8');
  return {file,raw,...matter(raw),link:'/zh-cn/'+name};
});
const pages=[];
function walk(folder) {
  for(const entry of fs.readdirSync(folder,{withFileTypes:true})) {
    const file=path.join(folder,entry.name);
    if(entry.isDirectory())walk(file);
    else if(entry.name.endsWith('.md')) {
      const {data}=matter(fs.readFileSync(file,'utf8'));
      pages.push({data,link:'/zh-cn/'+path.relative(path.join(root,'docs/zh-cn'),file).replaceAll('\\','/').replace(/\.md$/,'')});
    }
  }
}
walk(path.join(root,'docs/zh-cn'));
const byId=new Map();
for(const page of pages) {
  if(byId.has(page.data.id))throw Error('Duplicate id '+page.data.id);
  byId.set(page.data.id,page);
}
const links=new Set(pages.map(x=>x.link));
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
const rows=[];
for(const draft of drafts) {
  for(const p of draft.data.prerequisites??[]) {
    if(byId.get(p.id)?.link!==p.link)throw Error('Prerequisite mismatch '+p.id);
  }
  for(const id of draft.data.related??[])if(!byId.has(id))throw Error('Unknown related '+id);
  const noCode=draft.content.replace(/```[\s\S]*?```/g,'');
  const formulas=[...noCode.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
  for(const formula of formulas)katex.renderToString(formula[1]??formula[2],{strict:'error',throwOnError:true,displayMode:formula[1]!==undefined});
  const html=md.render(draft.content);
  const rendered=(html.match(/class="katex"/g)||[]).length;
  if(rendered!==formulas.length)throw Error(`Math not rendered in ${draft.file}: ${rendered}/${formulas.length}`);
  if((html.match(/<h1>/g)||[]).length!==1)throw Error('Wrong H1 count');
  if((html.match(/<details>/g)||[]).length!==6 || (html.match(/<\/details>/g)||[]).length!==6)throw Error('Expected six exercises');
  for(const m of draft.content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g))if(!links.has(m[1]))throw Error('Missing link '+m[1]);
  rows.push({file:path.relative(root,draft.file).replaceAll('\\','/'),id:draft.data.id,order:draft.data.order,formulas:rendered,exercises:6,
             bytes:Buffer.byteLength(draft.raw),sha256:crypto.createHash('sha256').update(draft.raw).digest('hex')});
}
const visiting=new Set(),complete=new Set();
function visit(id) {
  if(visiting.has(id))throw Error('Prerequisite cycle '+id);
  if(complete.has(id))return;
  visiting.add(id);
  for(const p of byId.get(id).data.prerequisites??[])visit(p.id);
  visiting.delete(id);complete.add(id);
}
for(const id of byId.keys())visit(id);
const report={scope:'Seven integrated OLMo articles: metadata, cross-links, prerequisites, six answers each, strict KaTeX and actual Markdown math counts. No browser or whole-site acceptance.',allPassed:true,rows};
const output=process.argv[2];
if(!output)throw Error('Pass a fresh output JSON path');
fs.writeFileSync(path.resolve(output),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(report,null,2));
