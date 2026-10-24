import fs from 'node:fs';import matter from 'gray-matter';import katex from 'katex';import crypto from 'node:crypto';
const D='research/hunyuan-image-formal-v1/',catalog=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/catalog.json','utf8')),records=[];let formulas=0,links=0;
const pages=[['models/hunyuan-image',1,0],['papers/hunyuan-dit',1,0],['papers/hunyuan-image30',0,1],['labs/preserve-edits',0,1]];
for(const [slug,card,draft] of pages){
 const file='docs/zh-cn/'+slug+'.md',raw=fs.readFileSync(file),{data,content}=matter(raw.toString()),entry=catalog.find(x=>x.id===data.id);let count=0;
 if(!entry||entry.link!=='/zh-cn/'+slug)throw Error('catalog identity');
 const sections=(content.match(/^## /gm)||[]).length,answers=(content.match(/<summary>[1-6]\. /g)||[]).length;
 if(sections!==8||answers!==6||/\uFFFD|研究候选|尚未接入正式|未在本机|TODO|FULL_DESIGN|私有备份|Goal active/.test(content))throw Error('reader structure '+slug);
 if((content.match(/<ImageLatentPathLab[^>]*\/>/g)||[]).length!==card||(content.match(/<ImageConditionMaskLab[^>]*\/>/g)||[]).length!==draft)throw Error('widgets '+slug);
 if(slug.startsWith('labs/')&&(content.match(/^### [1-9]\. /gm)||[]).length!==9)throw Error('complete design');
 for(const m of content.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{displayMode:true,throwOnError:true,strict:'error'});formulas++;count++}
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){const h=m[1];if(/^(https?:|#)/.test(h))continue;const url=h.split('#')[0];const target=url.startsWith('/zh-cn/')?'docs'+url+'.md':url.startsWith('/labs/')?'docs/public'+url:null;if(!target||!fs.existsSync(target))throw Error('Missing link '+h);links++}
 records.push({path:file,id:data.id,sections,answers,sources:data.sources.length,formulas:count,card_widgets:card,draft_widgets:draft,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex')});
}
const counts={};for(const p of catalog)counts[p.kind]=(counts[p.kind]||0)+1;
if(catalog.length!==348||counts.navigation!==7||formulas!==6)throw Error(JSON.stringify({counts,formulas}));
const result={passed:true,content:341,navigation:7,counts,new_pages:records,local_links:links,strict_display_formulas:formulas,full_design_nested_sections:9};
fs.writeFileSync(D+'content-check-v1.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(result);
