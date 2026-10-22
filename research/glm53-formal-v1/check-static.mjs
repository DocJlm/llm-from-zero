import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';
import matter from 'gray-matter';import MarkdownIt from 'markdown-it';import katex from 'katex';
const root=process.cwd(),dir=path.join(root,'research/glm53-formal-v1');
const pages=JSON.parse(fs.readFileSync(path.join(dir,'pages.json'))),assets=JSON.parse(fs.readFileSync(path.join(dir,'public-assets.json')));
const md=new MarkdownIt({html:true});let links=0,formulas=0;const rows=[];
for(const item of pages){
 const bytes=fs.readFileSync(item.path),raw=bytes.toString('utf8'),{data,content}=matter(raw);
 if(data.id!==item.id||!md.render(content)||content.includes('\uFFFD')||/候选稿|未接正式网页|正式导航与网页交互尚待/.test(content))throw new Error('page '+item.path);
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){
  if(/^(https?:|#)/.test(m[1]))continue;
  const target=m[1].split('#')[0];
  const file=target.startsWith('/zh-cn/')?path.join(root,'docs',target+'.md'):path.join(root,'docs/public',target);
  if(!fs.existsSync(file))throw new Error('missing '+item.path+' '+target);links++;
 }
 for(const m of content.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{throwOnError:true,strict:'error',displayMode:true});formulas++}
 if((content.match(/^## /gm)||[]).length!==item.sections||(content.match(/<details>/g)||[]).length!==item.answers)throw new Error('structure');
 if(!content.includes('<'+item.component+' />'))throw new Error('interaction missing');
 rows.push({...item,bytes:bytes.length,sha256:crypto.createHash('sha256').update(bytes).digest('hex')});
}
for(const a of assets){const b=fs.readFileSync(a.path);if(b.length!==a.bytes||crypto.createHash('sha256').update(b).digest('hex')!==a.sha256)throw new Error('asset changed '+a.path)}
const catalog=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/catalog.json'));
if(catalog.filter(p=>p.kind!=='navigation').length!==294||catalog.filter(p=>p.kind==='navigation').length!==7)throw new Error('catalog size');
if(formulas!==11)throw new Error('formula count '+formulas);
const report={passed:true,pages:rows,local_file_links:links,strict_katex_formulas:formulas,public_assets_verified:assets.length,formal_content:294,navigation:7,rendered_anchor_and_browser_checks_pending:true};
fs.writeFileSync(path.join(dir,process.argv[2]||'static-v1.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify({pages:6,links,formulas,assets:assets.length,catalog:301}));
