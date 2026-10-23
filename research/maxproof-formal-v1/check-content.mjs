import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import matter from 'gray-matter';import katex from 'katex';
const root=process.cwd(),dir='research/maxproof-formal-v1',catalog=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/catalog.json','utf8'));let links=0,formulas=0;
const rows=['papers/maxproof','labs/proof-population'].map(slug=>{
 const file='docs/zh-cn/'+slug+'.md',bytes=fs.readFileSync(file),s=bytes.toString('utf8'),{data,content}=matter(s),entry=catalog.find(x=>x.id===data.id);
 if(!entry||entry.link!=='/zh-cn/'+slug)throw new Error('catalog identity');
 const sections=(content.match(/^## /gm)||[]).length,answers=(content.match(/<details>/g)||[]).length;
 if(sections!==8||answers!==6||(content.match(/<\/details>/g)||[]).length!==6||s.includes('\uFFFD')||/goal保持|尚未正式集成|未在本机/.test(content))throw new Error('reader structure');
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){
  if(/^(https?:|#)/.test(m[1]))continue;
  const destination=m[1].split('#')[0];let target;
  if(destination.startsWith('/zh-cn/'))target=path.join(root,'docs',destination)+'.md';
  else if(destination.startsWith('/labs/'))target=path.join(root,'docs/public',destination);
  else throw new Error('Unexpected relative link '+destination);
  if(!fs.existsSync(target))throw new Error('Missing '+target);links++;
 }
 for(const m of content.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{throwOnError:true,strict:'error',displayMode:true});formulas++}
 if(slug.startsWith('labs/')&&(content.match(/^### [1-8]\. /gm)||[]).length!==8)throw new Error('Missing complete experiment design');
 for(const name of ['JudgeAgreementLab','ProofSelectionLab'])if((content.match(new RegExp('<'+name+' />','g'))||[]).length!==1)throw new Error('Widget placement');
 return {path:file,id:data.id,sections,answers,sources:data.sources.length,bytes:bytes.length,sha256:crypto.createHash('sha256').update(bytes).digest('hex')}
});
const counts={};for(const p of catalog)counts[p.kind]=(counts[p.kind]||0)+1;
if(catalog.length!==323||counts.navigation!==7||formulas!==6)throw new Error('Totals '+JSON.stringify({counts,formulas}));
const result={passed:true,content:316,navigation:7,counts,new_pages:rows,local_links:links,strict_display_formulas:formulas,full_design_nested_sections:8};
fs.writeFileSync(dir+'/content-check-v1.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(result);
