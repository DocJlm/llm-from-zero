import fs from 'node:fs';import matter from 'gray-matter';import katex from 'katex';import crypto from 'node:crypto';
const D='research/hunyuan-dense-a13b-formal-v1/',catalog=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/catalog.json','utf8')),records=[];let formulas=0,links=0;
for(const slug of ['models/hunyuan-dense','models/hunyuan-a13b','papers/hunyuan-a13b','labs/mode-boundaries']){
 const file='docs/zh-cn/'+slug+'.md',raw=fs.readFileSync(file),{data,content}=matter(raw.toString());const entry=catalog.find(x=>x.id===data.id);
 if(!entry||entry.link!=='/zh-cn/'+slug)throw Error('catalog identity');
 if((content.match(/^## /gm)||[]).length!==8||(content.match(/<summary>/g)||[]).length!==6||(content.match(/<\/details>/g)||[]).length!==6||/\uFFFD|研究候选|尚未进入正式|未在本机|TODO|FULL_DESIGN|集成待续/.test(content))throw Error('reader structure '+slug);
 for(const widget of ['HeadGeometryLab','ModeBoundaryLab'])if((content.match(new RegExp('<'+widget+' />','g'))||[]).length!==1)throw Error('widget');
 if(slug.startsWith('labs/')&&(content.match(/^### [1-8]\. /gm)||[]).length!==8)throw Error('complete design');
 for(const m of content.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{displayMode:true,throwOnError:true,strict:'error'});formulas++}
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){const h=m[1];if(/^(https?:|#)/.test(h))continue;const url=h.split('#')[0];const target=url.startsWith('/zh-cn/')?'docs'+url+'.md':url.startsWith('/labs/')?'docs/public'+url:null;if(!target||!fs.existsSync(target))throw Error('Missing link '+h);links++}
 records.push({path:file,id:data.id,sections:8,answers:6,sources:data.sources.length,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex')});
}
const counts={};for(const p of catalog)counts[p.kind]=(counts[p.kind]||0)+1;if(catalog.length!==330||counts.navigation!==7||formulas!==8)throw Error(JSON.stringify({counts,formulas}));const result={passed:true,content:323,navigation:7,counts,new_pages:records,local_links:links,strict_display_formulas:formulas,full_design_nested_sections:8};fs.writeFileSync(D+'content-check-v1.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(result);
