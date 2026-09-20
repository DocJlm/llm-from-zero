import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const folder=path.join(root,'research/reading/gemini-topic-drafts');
const names=['model','paper-1','paper-1-5','paper-2-5','paper-3','lab'];
const targets=['models/gemini','papers/gemini-1','papers/gemini-1-5','papers/gemini-2-5','papers/gemini-3','labs/gemini'];
const expected=new Set(targets.map(x=>'/zh-cn/'+x));
const md=new MarkdownIt({html:true});
const rows=[];
for(let i=0;i<names.length;i++) {
  const p=path.join(folder,names[i]+'.md'),raw=fs.readFileSync(p,'utf8');
  const {data,content}=matter(raw);
  const noCode=content.replace(/```[\s\S]*?```/g,'');
  const formulas=[...noCode.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
  for(const f of formulas)katex.renderToString(f[1]??f[2],{strict:'error',throwOnError:true,displayMode:f[1]!==undefined});
  const exercises=(content.match(/<details><summary>/g)||[]).length;
  if(exercises!==6 || (content.match(/<\/details>/g)||[]).length!==6)throw Error('exercises '+names[i]);
  const links=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(x=>x[1]);
  for(const prereq of data.prerequisites??[])links.push(prereq.link);
  for(const link of links)if(!expected.has(link)&&!fs.existsSync(path.join(root,'docs',link.slice(1)+'.md')))throw Error('missing '+link);
  for(const m of content.matchAll(/!\[[^\]]*\]\((\/images\/[^)]+)\)/g))if(!fs.existsSync(path.join(root,'docs/public',m[1].slice(1))))throw Error('missing image '+m[1]);
  const html=md.render(content);
  if((html.match(/<h1>/g)||[]).length!==1)throw Error('heading count '+names[i]);
  rows.push({file:path.relative(root,p).replaceAll('\\','/'),target:targets[i]+'.md',id:data.id,order:data.order,
    math:formulas.length,exercises,bytes:Buffer.byteLength(raw),sha256:crypto.createHash('sha256').update(raw).digest('hex')});
}
const output=path.join(root,'research/gemini-drafts-static.json');
fs.writeFileSync(output,JSON.stringify({allPassed:true,scope:'Six drafts, formulas/links/images/exercises; browser separate.',rows},null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(rows,null,2));
