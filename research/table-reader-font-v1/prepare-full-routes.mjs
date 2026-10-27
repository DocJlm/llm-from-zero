import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import matter from 'gray-matter'
const D='research/table-reader-font-v1/',inv=JSON.parse(fs.readFileSync(D+'inventory.json','utf8')),known=new Map(inv.pages.map(x=>[x.path,x]))
const walk=d=>fs.readdirSync(d,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(path.join(d,e.name)):[path.join(d,e.name)])
const pages=walk('docs/zh-cn').filter(p=>p.endsWith('.md')).map(p=>{
 const file=p.replaceAll('\\','/');if(known.has(file))return known.get(file)
 const raw=fs.readFileSync(p),{data}=matter(raw.toString('utf8'))
 return {path:file,slug:file.replace(/^docs\/zh-cn\//,'').replace(/\.md$/,''),id:data.id,kind:data.kind,title:data.title,markdown_tables:0,widgets:[],sha256:crypto.createHash('sha256').update(raw).digest('hex'),static_table_candidate:false}
})
if(pages.length!==412)throw Error('catalog changed')
fs.writeFileSync(D+'all-pages.json',JSON.stringify({pages:pages.length,static_candidates:331,runtime_scope:'all Markdown routes, including navigation and pages without static table candidates',rows:pages},null,2)+'\n',{flag:'wx'})
