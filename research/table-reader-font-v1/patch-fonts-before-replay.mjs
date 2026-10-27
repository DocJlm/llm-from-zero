import fs from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'
import postcss from 'postcss'
import {parse} from '@vue/compiler-sfc'
import {parse as parseTemplate} from '@vue/compiler-dom'
const D='research/table-reader-font-v1/',inv=JSON.parse(fs.readFileSync(D+'inventory.json','utf8'))
const edits=[],cssFiles=new Map([['docs/.vitepress/theme/branch-labs.css',new Set(['branch-scroll'])]])
const fixed=/(\d*\.?\d+)(px|rem)\b/g
function tableNames(template){
 const tags=new Set(['table','th','td','caption']),classes=new Set()
 function walk(n,inside=false){
  if(n.type===1){inside=inside||n.tag==='table';if(inside&&n.tag!=='svg'&&n.tag!=='text'){
   tags.add(n.tag)
   for(const p of n.props||[])if(p.type===6&&p.name==='class'&&p.value)for(const c of p.value.content.split(/\s+/))if(c)classes.add(c)
  }}
  for(const c of n.children||[])walk(c,inside)
 }
 walk(parseTemplate(template));return {tags,classes}
}
function transform(css,file,names){
 const replacements=[]
 postcss.parse(css).walkDecls(d=>{
  if(!['font-size','font'].includes(d.prop)||!d.parent.selector||!fixed.test(d.value)){fixed.lastIndex=0;return}fixed.lastIndex=0
  const selector=d.parent.selector
  const relevant=['table','th','td','caption'].some(t=>new RegExp('(^|[\\s>,+~(])'+t+'(?![-\\w])').test(selector))||[...names.classes].some(c=>selector.includes('.'+c)&&!new RegExp('\\.'+c+'[-\\w]').test(selector))
  if(!relevant)return
  const value=d.value.replace(d.prop==='font'?new RegExp(fixed.source):fixed,(_,n,unit)=>`calc(var(--ev-table-unit) * ${Number(n)*(unit==='rem'?16:1)})`)
  if(value===d.value)return
  const at=d.source.start.offset+d.prop.length+d.raws.between.length
  assert.equal(css.slice(at,at+d.value.length),d.value)
  replacements.push({at,end:at+d.value.length,value})
  edits.push({file,selector,property:d.prop,before:d.value,after:value,at_rules:(()=>{const a=[];for(let p=d.parent.parent;p&&p.type!=='root';p=p.parent)if(p.type==='atrule')a.push('@'+p.name+' '+p.params);return a})()})
 })
 for(const r of replacements.sort((a,b)=>b.at-a.at))css=css.slice(0,r.at)+r.value+css.slice(r.end)
 return css
}
for(const name of inv.component_names){
 const file='docs/.vitepress/theme/components/'+name+'.vue',raw=fs.readFileSync(file,'utf8'),{descriptor}=parse(raw),names=tableNames(descriptor.template.content)
 let text=raw
 for(const s of [...descriptor.styles].reverse()){
  if(s.src){const p=path.posix.normalize(path.posix.join(path.posix.dirname(file),s.src));const set=cssFiles.get(p)??new Set();for(const c of names.classes)set.add(c);cssFiles.set(p,set)}
  else {const out=transform(s.content,file,names);assert.equal(raw.slice(s.loc.start.offset,s.loc.end.offset),s.content);text=text.slice(0,s.loc.start.offset)+out+text.slice(s.loc.end.offset)}
 }
 if(text!==raw){const after=parse(text).descriptor;assert.equal(after.template.content,descriptor.template.content);assert.equal(after.script?.content,descriptor.script?.content);assert.equal(after.scriptSetup?.content,descriptor.scriptSetup?.content);fs.writeFileSync(file,text)}
}
for(const [file,classes] of cssFiles){
 const raw=fs.readFileSync(file,'utf8'),out=transform(raw,file,{tags:new Set(['table','th','td','caption']),classes});if(out!==raw)fs.writeFileSync(file,out)
}
const file='docs/.vitepress/theme/style.css',old=fs.readFileSync(file,'utf8')
assert.equal(old,fs.readFileSync(D+'before/'+file,'utf8'))
assert(old.includes('--ev-doc-font-size: 17px;'))
let text=old.replace('--ev-doc-font-size: 17px;','--ev-doc-font-size: 17px;\n  /* Keep authored compact table proportions while following the reader font setting. */\n  --ev-table-unit: calc(var(--ev-doc-font-size) / 17);')
text=text.replace('.vp-doc th, .vp-doc td { padding: 12px 16px; min-width: 100px; }','.vp-doc th, .vp-doc td { padding: 12px 16px; min-width: 100px; font-size: inherit; }')
assert.notEqual(old,text);fs.writeFileSync(file,text)
fs.writeFileSync(D+'font-edits-v2.json',JSON.stringify({base_reader_px:17,rem_assumption_root_px:16,global_cell_inheritance:true,script_and_template_unchanged:true,edits,changed_files:[...new Set([file,...edits.map(x=>x.file)])]},null,2)+'\n',{flag:'wx'})
console.log(JSON.stringify({font_declarations_changed:edits.length,files:[...new Set([file,...edits.map(x=>x.file)])]},null,2))
