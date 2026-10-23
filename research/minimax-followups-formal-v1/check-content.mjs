import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import matter from 'gray-matter';import katex from 'katex';
const root=process.cwd(),dir='research/minimax-followups-formal-v1',cat=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/catalog.json','utf8'));let links=0,formulas=0;
const rows=['models/minimax-m2-followups','labs/workflow-selection'].map(slug=>{
 const file='docs/zh-cn/'+slug+'.md',bytes=fs.readFileSync(file),s=bytes.toString('utf8'),{data,content}=matter(s),entry=cat.find(x=>x.id===data.id);
 if(!entry||entry.link!=='/zh-cn/'+slug)throw new Error('catalog '+slug);
 const sections=(content.match(/^## /gm)||[]).length,answers=(content.match(/<details>/g)||[]).length;
 if(sections!==8||answers!==6||s.includes('\uFFFD')||content.includes('研究候选')||content.includes('尚未接入正式导航'))throw new Error('content '+file);
 if((content.match(/<\/details>/g)||[]).length!==6||(content.match(/<\/summary>/g)||[]).length!==6)throw new Error('details');
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){if(/^(https?:|#)/.test(m[1]))continue;const dest=m[1].split('#')[0];let p;if(dest.startsWith('/zh-cn/'))p=path.join(root,'docs',dest)+'.md';else if(dest.startsWith('/labs/'))p=path.join(root,'docs/public',dest);else throw new Error('relative '+dest);if(!fs.existsSync(p))throw new Error('missing '+p);links++;}
 for(const m of content.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{throwOnError:true,strict:'error',displayMode:true});formulas++;}
 if(slug.startsWith('labs/')&&(content.match(/^### [1-8]\. /gm)||[]).length!==8)throw new Error('full training design missing');
 return {path:file,id:data.id,sections,answers,sources:data.sources.length,bytes:bytes.length,sha256:crypto.createHash('sha256').update(bytes).digest('hex')};
});
const counts={};for(const x of cat)counts[x.kind]=(counts[x.kind]||0)+1;if(cat.length!==312||counts.navigation!==7||formulas!==4)throw new Error('totals');
const report={passed:true,counts,content:305,navigation:7,new_pages:rows,local_links:links,strict_display_formulas:formulas,full_design_nested_sections:8};fs.writeFileSync(dir+'/'+(process.argv[2]||'content-check.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(report));
