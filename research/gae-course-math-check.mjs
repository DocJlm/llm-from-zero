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
const pages=[];
function walk(folder){for(const entry of fs.readdirSync(folder,{withFileTypes:true})){
 const file=path.join(folder,entry.name);
 if(entry.isDirectory())walk(file);
 else if(entry.name.endsWith('.md')){const raw=fs.readFileSync(file,'utf8');pages.push({file,raw,...matter(raw),link:'/'+path.relative(docs,file).replaceAll('\\','/').replace(/\.md$/,'')});}
}}
walk(path.join(docs,'zh-cn'));
const file=path.join(root,'research/reading/gae-course-1103.md');
const raw=fs.readFileSync(file,'utf8');
const candidate={file,raw,...matter(raw),link:'/zh-cn/course/11-reinforcement/baselines-values-advantages'};
pages.push(candidate);
const byId=new Map(),byLink=new Map();
for(const p of pages){if(!p.data.id||byId.has(p.data.id))throw Error('Missing/duplicate id '+p.file);byId.set(p.data.id,p);byLink.set(p.link,p);}
for(const dep of candidate.data.prerequisites??[]){
 const p=byId.get(dep.id);
 if(p?.link!==dep.link||p.data.title!==dep.title)throw Error('Bad prerequisite '+dep.id);
}
for(const id of candidate.data.related??[])if(!byId.has(id))throw Error('Bad related '+id);
const noCode=candidate.content.replace(/```[\s\S]*?```/g,'');
const formulas=[...noCode.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
for(const f of formulas)katex.renderToString(f[1]??f[2],{strict:'error',throwOnError:true,displayMode:f[1]!==undefined});
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
const html=md.render(candidate.content);
const rendered=(html.match(/class="katex"/g)||[]).length;
if(rendered!==formulas.length)throw Error('Math count mismatch');
if((html.match(/<h1>/g)||[]).length!==1)throw Error('Bad H1');
if((html.match(/<summary>展开解答<\/summary>/g)||[]).length!==6)throw Error('Six answers');
const visiting=new Set(),done=new Set();
function visit(id){if(visiting.has(id))throw Error('Cycle '+id);if(done.has(id))return;const p=byId.get(id);if(!p)throw Error('Absent id '+id);visiting.add(id);for(const d of p.data.prerequisites??[])visit(d.id);visiting.delete(id);done.add(id);}
for(const id of byId.keys())visit(id);
const result={status:'passed',created_utc:new Date().toISOString(),scope:'1103 candidate mapped to proposed final URL; strict/rendered math, prerequisite identities/titles, related IDs and DAG. No browser acceptance.',chapter_sha256:crypto.createHash('sha256').update(raw).digest('hex'),bytes:Buffer.byteLength(raw),formulas:rendered,exercises:6,pythonBlocks:(raw.match(/```python/g)||[]).length,id:candidate.data.id,order:candidate.data.order,proposedUrl:candidate.link};
if(!process.argv[2])throw Error('Fresh output path required');
fs.writeFileSync(path.resolve(process.argv[2]),JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result,null,2));
