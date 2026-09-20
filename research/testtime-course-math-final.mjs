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
const file=path.join(root,'research/reading/testtime-course-1110.md');
const raw=fs.readFileSync(file,'utf8');
const candidate={file,raw,...matter(raw),link:'/zh-cn/course/11-reinforcement/test-time-compute'};
const priorIndex=pages.findIndex(p=>p.link===candidate.link); if(priorIndex>=0){if(pages[priorIndex].data.id!==candidate.data.id)throw Error("Candidate path has different ID"); pages.splice(priorIndex,1);} pages.push(candidate);
const byId=new Map(),byLink=new Map();
for(const p of pages){if(!p.data.id||byId.has(p.data.id))throw Error('Missing/duplicate ID '+p.file);byId.set(p.data.id,p);byLink.set(p.link,p);}
for(const dep of candidate.data.prerequisites??[]){const p=byId.get(dep.id);if(p?.link!==dep.link||p.data.title!==dep.title)throw Error('Prerequisite mismatch '+dep.id);}
for(const id of candidate.data.related??[])if(!byId.has(id))throw Error('Related ID absent '+id);
const noCode=candidate.content.replace(/```[\s\S]*?```/g,'');
const formulas=[...noCode.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
for(const f of formulas)katex.renderToString(f[1]??f[2],{strict:'error',throwOnError:true,displayMode:f[1]!==undefined});
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
const html=md.render(candidate.content);
const rendered=(html.match(/class="katex"/g)||[]).length;
if(rendered!==formulas.length)throw Error(`Formula count mismatch: ${rendered}/${formulas.length}`);
if((html.match(/<h1>/g)||[]).length!==1)throw Error('One H1 required');
if((html.match(/<summary>展开解答<\/summary>/g)||[]).length!==6)throw Error('Six detailed answers required');
const internal=[];
for(const match of noCode.matchAll(/\]\(([^)]+)\)/g)){
 const url=match[1];
 if(url.startsWith('http')||url.startsWith('#'))continue;
 const normalized=path.posix.resolve(path.posix.dirname(candidate.link),url).replace(/\.md$/,'').split('#')[0];
 if(!byLink.has(normalized))throw Error('Unresolved internal link '+url);
 internal.push(normalized);
}
const visiting=new Set(),done=new Set();
function visit(id){if(visiting.has(id))throw Error('Prerequisite cycle '+id);if(done.has(id))return;const p=byId.get(id);if(!p)throw Error('Missing '+id);visiting.add(id);for(const d of p.data.prerequisites??[])visit(d.id);visiting.delete(id);done.add(id);}
for(const id of byId.keys())visit(id);
const result={status:'passed',chapter_sha256:crypto.createHash('sha256').update(raw).digest('hex'),bytes:Buffer.byteLength(raw),formulas:rendered,answers:6,pythonBlocks:(raw.match(/```python/g)||[]).length,id:candidate.data.id,order:candidate.data.order,proposedUrl:candidate.link,internalLinks:internal,scope:'Strict KaTeX plus actual Markdown rendering, prerequisite titles/IDs, related links and DAG. No site/browser acceptance.'};
if(!process.argv[2])throw Error('Fresh output path required');
fs.writeFileSync(path.resolve(process.argv[2]),JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result,null,2));
