import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
const md=new MarkdownIt({html:true}),root=process.cwd()
const walk=dir=>fs.readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(path.join(dir,e.name)):[path.join(dir,e.name)])
const rel=p=>path.relative(root,p).replaceAll('\\','/')
const pages=[]
for(const p of walk(path.join(root,'docs/zh-cn')).filter(p=>p.endsWith('.md'))){
 const raw=fs.readFileSync(p),{data,content}=matter(raw.toString('utf8')),tokens=md.parse(content,{})
 let tables=0,inHead=false,columns=0,maxColumns=0
 for(const t of tokens){if(t.type==='table_open')tables++;if(t.type==='thead_open'){inHead=true;columns=0}if(inHead&&t.type==='th_open')columns++;if(t.type==='thead_close'){maxColumns=Math.max(maxColumns,columns);inHead=false}}
 if(tables)pages.push({path:rel(p),id:data.id,kind:data.kind,title:data.title,tables,max_header_columns:maxColumns,sha256:crypto.createHash('sha256').update(raw).digest('hex')})
}
const components=[]
for(const p of walk(path.join(root,'docs/.vitepress/theme')).filter(p=>p.endsWith('.vue'))){
 const raw=fs.readFileSync(p),text=raw.toString('utf8'),tables=(text.match(/<table(?:\s|>)/g)||[]).length
 if(tables)components.push({path:rel(p),literal_table_declarations:tables,sha256:crypto.createHash('sha256').update(raw).digest('hex')})
}
const kinds={};for(const p of pages)kinds[p.kind]=(kinds[p.kind]??0)+1
const result={scope:'Static inventory only. Markdown tables and literal Vue table declarations; not all runtime table instances or a CSS acceptance audit.',
 status:'whole_book_font_audit_pending',markdown_pages_with_tables:pages.length,markdown_table_count:pages.reduce((s,p)=>s+p.tables,0),kinds,
 Vue_files_with_table_declarations:components.length,Vue_literal_table_declarations:components.reduce((s,p)=>s+p.literal_table_declarations,0),
 dependency_default_cell_font_px:14,dependency_source:'node_modules/vitepress/dist/client/theme-default/styles/components/vp-doc.css:191,198',
 static_inventory_is_not_full_text_reading_credit:true,all_tables_runtime_checked:false,all_tables_fixed:false,
 widest_markdown_candidates:[...pages].sort((a,b)=>b.max_header_columns-a.max_header_columns).slice(0,12),pages,components}
fs.writeFileSync('research/seed-audio-formal-v1/global-table-font-inventory.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'})
console.log(JSON.stringify({pages:pages.length,tables:result.markdown_table_count,kinds,Vue_files:components.length,Vue_declarations:result.Vue_literal_table_declarations,acceptance_complete:false}))
