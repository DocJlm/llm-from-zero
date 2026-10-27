import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import postcss from 'postcss'
import {parse} from '@vue/compiler-sfc'
const D='research/table-reader-font-v1/',md=new MarkdownIt({html:true})
const old=JSON.parse(fs.readFileSync('research/seed-audio-formal-v1/global-table-font-inventory.json','utf8'))
const names=old.components.map(x=>path.basename(x.path,'.vue')),pages=[]
const walk=dir=>fs.readdirSync(dir,{withFileTypes:true}).flatMap(x=>x.isDirectory()?walk(path.join(dir,x.name)):[path.join(dir,x.name)])
for(const p of walk('docs/zh-cn').filter(x=>x.endsWith('.md'))){
 const raw=fs.readFileSync(p),{data,content}=matter(raw.toString('utf8')),tables=md.parse(content,{}).filter(x=>x.type==='table_open').length
 const widgets=[]
 for(const name of names){const re=new RegExp('<'+name+'\\b([^>]*)>','g');for(const m of content.matchAll(re))widgets.push({name,attributes:m[1].trim()})}
 if(tables||widgets.length)pages.push({path:p.replaceAll('\\','/'),slug:p.replaceAll('\\','/').replace(/^docs\/zh-cn\//,'').replace(/\.md$/,''),id:data.id,kind:data.kind,title:data.title,markdown_tables:tables,widgets,sha256:crypto.createHash('sha256').update(raw).digest('hex')})
}
const styles=[],files=new Set(['docs/.vitepress/theme/style.css','docs/.vitepress/theme/branch-labs.css'])
for(const p of old.components.map(x=>x.path)){
 const {descriptor}=parse(fs.readFileSync(p,'utf8'))
 for(const s of descriptor.styles){
  if(s.src)files.add(path.posix.normalize(path.posix.join(path.posix.dirname(p),s.src)))
  else styles.push({path:p,scoped:s.scoped,css:s.content})
 }
}
for(const p of files)styles.push({path:p,css:fs.readFileSync(p,'utf8')})
const rules=[]
for(const s of styles)postcss.parse(s.css).walkDecls(d=>{
 if(d.prop==='font-size'||d.prop==='font')rules.push({file:s.path,selector:d.parent.selector,property:d.prop,value:d.value,atRules:(()=>{const a=[];for(let p=d.parent.parent;p&&p.type!=='root';p=p.parent)if(p.type==='atrule')a.push('@'+p.name+' '+p.params);return a})()})
})
const result={pages,component_names:names,component_usage_count:pages.reduce((n,p)=>n+p.widgets.length,0),CSS_font_declarations:rules,scope:'static declarations and Markdown use sites; no full-reading credit, runtime visibility and inheritance not inferred'}
fs.writeFileSync(D+'inventory.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'})
console.log(JSON.stringify({pages:pages.length,components:names.length,instances:result.component_usage_count,font_rules:rules.length,table_rules:rules.filter(x=>/(^|[\s>,+~(])(?:table|th|td)(?![-\w])/.test(x.selector??''))},null,2))
