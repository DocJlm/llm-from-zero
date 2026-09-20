import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import { katex as plugin } from '@mdit/plugin-katex';
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const docs=path.join(root,'docs');
const drafts=['learning-from-scores','policy-gradients-from-expectations'];
const pages=[];
function walk(folder){for(const entry of fs.readdirSync(folder,{withFileTypes:true})){
 const file=path.join(folder,entry.name);
 if(entry.isDirectory())walk(file);
 else if(entry.name.endsWith('.md')){const raw=fs.readFileSync(file,'utf8');pages.push({file,raw,...matter(raw),link:'/'+path.relative(docs,file).replaceAll('\\','/').replace(/\.md$/,'')});}
}}
walk(path.join(docs,'zh-cn'));
const candidates=drafts.map(name=>{
 const file=path.join(root,'research/reading/rl-foundations-drafts',name+'.md');
 const raw=fs.readFileSync(file,'utf8');
 return {file,raw,...matter(raw),link:'/zh-cn/course/11-reinforcement/'+name};
});
pages.push(...candidates);
const byId=new Map(),byLink=new Map();
for(const p of pages){if(!p.data.id||byId.has(p.data.id))throw Error('Missing/duplicate id '+p.file);byId.set(p.data.id,p);byLink.set(p.link,p);}
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
const rows=[];
for(const p of candidates){
 for(const dep of p.data.prerequisites??[])if(byId.get(dep.id)?.link!==dep.link)throw Error('Bad prerequisite '+dep.id);
 for(const id of p.data.related??[])if(!byId.has(id))throw Error('Bad related '+id);
 const noCode=p.content.replace(/```[\s\S]*?```/g,'');
 const formulas=[...noCode.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
 for(const f of formulas)katex.renderToString(f[1]??f[2],{strict:'error',throwOnError:true,displayMode:f[1]!==undefined});
 const html=md.render(p.content);const rendered=(html.match(/class="katex"/g)||[]).length;
 if(rendered!==formulas.length)throw Error('Math count mismatch '+p.file);
 if((html.match(/<h1>/g)||[]).length!==1)throw Error('Bad H1 '+p.file);
 let links=0;
 for(const match of noCode.matchAll(/(?<!!)\]\(([^\s)]+)(?:\s+"[^"]*")?\)/g)){
  const href=match[1];if(/^(https?:|mailto:|#)/.test(href))continue;
  const normalized=path.posix.resolve(path.posix.dirname(p.link),href.split('#')[0]);
  if(!byLink.has(normalized))throw Error('Unresolved local content link '+href);links++;
 }
 rows.push({file:path.relative(root,p.file).replaceAll('\\','/'),id:p.data.id,order:p.data.order,formulas:rendered,exercises:(html.match(/<summary>展开解答<\/summary>/g)||[]).length,localLinks:links,bytes:Buffer.byteLength(p.raw),sha256:crypto.createHash('sha256').update(p.raw).digest('hex')});
}
const visiting=new Set(),done=new Set();
function visit(id){if(visiting.has(id))throw Error('Cycle '+id);if(done.has(id))return;const p=byId.get(id);if(!p)throw Error('Absent id '+id);visiting.add(id);for(const d of p.data.prerequisites??[])visit(d.id);visiting.delete(id);done.add(id);}
for(const id of byId.keys())visit(id);
const result={status:'passed',scope:'Two candidate articles mapped to proposed final URLs; strict/rendered math, metadata, links and prerequisite DAG. No browser acceptance.',rows};
if(!process.argv[2])throw Error('Fresh output path required');
fs.writeFileSync(path.resolve(process.argv[2]),JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result,null,2));
