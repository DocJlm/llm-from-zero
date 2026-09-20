import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import {katex as plugin} from '@mdit/plugin-katex';
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const docs=path.join(root,'docs');const pages=[];
function walk(folder){for(const e of fs.readdirSync(folder,{withFileTypes:true})){
 const file=path.join(folder,e.name);
 if(e.isDirectory())walk(file);
 else if(e.name.endsWith('.md'))pages.push({file,...matter(fs.readFileSync(file,'utf8')),link:'/'+path.relative(docs,file).replaceAll('\\','/').replace(/\.md$/,'')});
}}
walk(path.join(docs,'zh-cn'));
const file=path.join(root,'research/reading/rl-training-course-1108.md');
const raw=fs.readFileSync(file,'utf8');const candidate=matter(raw);const byId=new Map(pages.map(p=>[p.data.id,p]));
for(const dep of candidate.data.prerequisites??[]){const p=byId.get(dep.id);if(p?.link!==dep.link||p.data.title!==dep.title)throw Error('Prerequisite: '+dep.id);}
for(const id of candidate.data.related??[])if(!byId.has(id))throw Error('Related: '+id);
if(candidate.data.id!=='course-small-reward-training'||candidate.data.order!==1108)throw Error('Chapter identity');
const clean=candidate.content.replace(/```[\s\S]*?```/g,'');
if(clean.includes('\\[')||clean.includes('\\]'))throw Error('Use site display delimiters');
const formulas=[...clean.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
for(const f of formulas)katex.renderToString(f[1]??f[2],{strict:'error',throwOnError:true,displayMode:f[1]!==undefined});
const html=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput}).render(candidate.content);
const rendered=(html.match(/class="katex"/g)||[]).length;
if(rendered!==formulas.length)throw Error('Source/rendered math mismatch');
if((html.match(/<h1>/g)||[]).length!==1||(html.match(/<summary>展开解答<\/summary>/g)||[]).length!==6)throw Error('H1/answers');
const links=[...clean.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(x=>x[1]);
for(const link of links)if(!pages.some(p=>p.link===link))throw Error('Missing link: '+link);
const result={status:'passed',chapter_sha256:crypto.createHash('sha256').update(raw).digest('hex'),bytes:Buffer.byteLength(raw),formulas:rendered,display_formulas:formulas.filter(x=>x[1]!==undefined).length,exercises:6,python_blocks:(raw.match(/```python/g)||[]).length,id:candidate.data.id,order:candidate.data.order,proposed_url:'/zh-cn/course/11-reinforcement/small-reward-training',scope:'Strict KaTeX plus actual Markdown rendering/count, metadata, existing prerequisite/related/content links. No browser or website build.'};
if(!process.argv[2])throw Error('Fresh output path required');
fs.writeFileSync(path.resolve(process.argv[2]),JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(result,null,2));
