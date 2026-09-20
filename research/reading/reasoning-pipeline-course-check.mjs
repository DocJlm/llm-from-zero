// Static candidate check only: no training, source execution, or pseudo-code run.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import {katex as plugin} from '@mdit/plugin-katex';
import {checkMathOutput} from '../../docs/.vitepress/math-output.mjs';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const file=path.join(root,'research/reading/reasoning-pipeline-course-1109.md');
const output=path.resolve(process.argv[2]??path.join(root,'research/reading/reasoning-pipeline-course-check.json'));
if(fs.existsSync(output))throw Error('Fresh output path required');
const raw=fs.readFileSync(file,'utf8');
const result={status:'started',chapter_sha256:crypto.createHash('sha256').update(raw).digest('hex'),bytes:Buffer.byteLength(raw),modelRuns:0};
try{
 const pages=[];
 function walk(folder){for(const item of fs.readdirSync(folder,{withFileTypes:true})){
  const p=path.join(folder,item.name);
  if(item.isDirectory())walk(p);
  else if(p.endsWith('.md')){const text=fs.readFileSync(p,'utf8');pages.push({file:p,...matter(text),link:'/'+path.relative(path.join(root,'docs'),p).replaceAll('\\','/').replace(/\.md$/,'')});}
 }}
 walk(path.join(root,'docs/zh-cn'));
 const candidate={file,...matter(raw),link:'/zh-cn/course/11-reinforcement/reasoning-model-pipeline'};
 const prior=pages.findIndex(p=>p.link===candidate.link);
 if(prior>=0){if(pages[prior].data.id!==candidate.data.id)throw Error('Different ID at candidate path');pages.splice(prior,1);}
 pages.push(candidate);
 const byId=new Map(),byLink=new Map();
 for(const p of pages){if(!p.data.id||byId.has(p.data.id))throw Error('Missing/duplicate ID '+p.file);byId.set(p.data.id,p);byLink.set(p.link,p);}
 for(const d of candidate.data.prerequisites??[]){const p=byId.get(d.id);if(p?.link!==d.link||p.data.title!==d.title)throw Error('Prerequisite mismatch '+d.id);}
 for(const id of candidate.data.related??[])if(!byId.has(id))throw Error('Unknown related '+id);
 const body=candidate.content.replace(/```[\s\S]*?```/g,'');
 const formulas=[...body.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
 for(const m of formulas)katex.renderToString(m[1]??m[2],{strict:'error',throwOnError:true,displayMode:m[1]!==undefined});
 const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
 const html=md.render(candidate.content);
 const rendered=(html.match(/class="katex"/g)||[]).length;
 if(rendered!==formulas.length)throw Error('Math node count mismatch');
 if((html.match(/<h1>/g)||[]).length!==1)throw Error('One H1 expected');
 if((html.match(/<summary>展开解答<\/summary>/g)||[]).length!==6)throw Error('Six answers expected');
 const links=[];
 for(const m of body.matchAll(/\]\(([^)]+)\)/g)){
  if(m[1].startsWith('http')||m[1].startsWith('#'))continue;
  const url=path.posix.resolve(path.posix.dirname(candidate.link),m[1]).replace(/\.md$/,'').split('#')[0];
  if(!byLink.has(url))throw Error('Unknown local link '+url);
  links.push(url);
 }
 const visiting=new Set(),done=new Set();
 function visit(id){if(visiting.has(id))throw Error('Prerequisite cycle '+id);if(done.has(id))return;const p=byId.get(id);if(!p)throw Error('Missing '+id);visiting.add(id);for(const d of p.data.prerequisites??[])visit(d.id);visiting.delete(id);done.add(id);}
 for(const id of byId.keys())visit(id);
 Object.assign(result,{status:'passed',formulas:rendered,answers:6,mermaidBlocks:(raw.match(/```mermaid/g)||[]).length,pythonBlocks:0,
  internalLinks:links,id:candidate.data.id,order:candidate.data.order,proposedUrl:candidate.link,
  scope:'Actual Markdown/strict KaTeX, six answer containers, source frontmatter and internal dependency links. Mermaid text reviewed by author, no browser rendering or model/pseudo-code execution.'});
}catch(e){Object.assign(result,{status:'failed',error:String(e),stack:e.stack});process.exitCode=1;}
fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result,null,2));
