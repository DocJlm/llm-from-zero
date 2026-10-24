import fs from 'node:fs';import path from 'node:path';import matter from 'gray-matter';import katex from 'katex';import crypto from 'node:crypto';
const D='research/hunyuan-video-formal-v1/',catalog=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/catalog.json','utf8')),records=[];let formulas=0,links=0;
const slugs=['models/hunyuan-video','papers/hunyuan-video','papers/hunyuan-video15','labs/turning-boat'];
for(const slug of slugs){
 const file='docs/zh-cn/'+slug+'.md',raw=fs.readFileSync(file),{data,content}=matter(raw.toString()),entry=catalog.find(x=>x.id===data.id);
 if(!entry||entry.link!=='/zh-cn/'+slug)throw Error('catalog identity '+slug);
 const sections=(content.match(/^## /gm)||[]).length,answers=(content.match(/<details class="check-question">/g)||[]).length;
 if(sections!==8||answers!==6||/\uFFFD|候选v2|维护状态：|尚未进入正式|未在本机|TODO|私有备份|Goal active/.test(content))throw Error('reader structure '+slug);
 const widgets=(content.match(/<Video(?:Condition|SparseBlocks)Lab[^>]*\/>/g)||[]);if(widgets.length!==1)throw Error('widget count');
 if(slug.startsWith('labs/')&&(content.match(/^### [1-9]\. /gm)||[]).length!==9)throw Error('full design');
 const display=[...content.matchAll(/\$\$([\s\S]*?)\$\$/g)].map(m=>m[1]);
 const inline=[...content.replace(/\$\$[\s\S]*?\$\$/g,'').matchAll(/\$([^$\n]+)\$/g)].map(m=>m[1]);
 for(const formula of [...display,...inline]){katex.renderToString(formula,{throwOnError:true,strict:'error'});formulas++}
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){const h=m[1];if(/^(https?:|#)/.test(h))continue;const u=h.split('#')[0];const target=u.startsWith('/zh-cn/')?'docs'+u+'.md':u.startsWith('/labs/')?'docs/public'+u:null;if(!target||!fs.existsSync(target))throw Error('Missing '+h);links++}
 records.push({path:file,id:data.id,sections,answers,display_formulas:display.length,inline_formulas:inline.length,widgets,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex')});
}
const counts={};for(const p of catalog)counts[p.kind]=(counts[p.kind]||0)+1;
if(catalog.length!==352||counts.navigation!==7)throw Error(JSON.stringify(counts));
const runtime=JSON.parse(fs.readFileSync('labs/152-turning-boat/runtime-adopted-v1.json','utf8'));
const result={passed:true,content:345,navigation:7,counts,new_pages:records,local_links:links,strict_formulas:formulas,full_design_nested_sections:9};
fs.writeFileSync(D+'content-check-v2.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log({passed:true,counts,formulas,links});
