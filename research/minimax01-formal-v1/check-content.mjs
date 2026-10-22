import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import matter from 'gray-matter';import katex from 'katex';
const root=process.cwd(),dir='research/minimax01-formal-v1',cat=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/catalog.json','utf8'));let links=0,formulas=0;
const rows=['models/minimax01','papers/minimax01','labs/lightning-state'].map(slug=>{
 const file='docs/zh-cn/'+slug+'.md',s=fs.readFileSync(file,'utf8'),{data,content}=matter(s),entry=cat.find(x=>x.id===data.id);
 if(!entry||entry.link!=='/zh-cn/'+slug)throw new Error('catalog '+slug);
 const sections=(content.match(/^## /gm)||[]).length,answers=(content.match(/<details>/g)||[]).length;
 if(sections!==8||answers!==6||s.includes('\uFFFD')||content.includes('带读候选'))throw new Error('content '+file);
 if((content.match(/<\/details>/g)||[]).length!==6||(content.match(/<\/summary>/g)||[]).length!==6)throw new Error('details');
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){
  if(/^(https?:|#)/.test(m[1]))continue;const dest=m[1].split('#')[0];let p;
  if(dest.startsWith('/zh-cn/'))p=path.join(root,'docs',dest)+'.md';else if(dest.startsWith('/labs/'))p=path.join(root,'docs/public',dest);else throw new Error('unresolved relative '+dest);
  if(!fs.existsSync(p))throw new Error('missing '+p);links++;
 }
 for(const m of content.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{throwOnError:true,strict:'error',displayMode:true});formulas++;}
 return {path:file,id:data.id,sections,answers,sources:data.sources.length,bytes:Buffer.byteLength(s),sha256:crypto.createHash('sha256').update(s).digest('hex')};
});
const counts={};for(const x of cat)counts[x.kind]=(counts[x.kind]||0)+1;
if(cat.length!==304||counts.navigation!==7||formulas!==2)throw new Error('totals');
const report={passed:true,counts,content:297,navigation:7,new_pages:rows,local_links:links,strict_display_formulas:formulas,anchors_checked_by_HTTP_script:true};
fs.writeFileSync(dir+'/'+(process.argv[2]??'content-check.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(report));
