import fs from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'
import crypto from 'node:crypto'
import postcss from 'postcss'
import {parse} from '@vue/compiler-sfc'
const D='research/table-reader-font-v1/',edits=JSON.parse(fs.readFileSync(D+'font-edits-v2.json','utf8'))
const variables=new Set(['--ev-table-unit','--vp-custom-block-font-size','--vp-custom-block-code-font-size'])
function nonFont(css){
 function node(n){
  if(n.type==='comment')return null
  if(n.type==='decl')return ['font','font-size'].includes(n.prop)||variables.has(n.prop)?null:{prop:n.prop,value:n.value,important:!!n.important}
  const children=(n.nodes??[]).map(node).filter(Boolean);if(!children.length)return null
  return {type:n.type,selector:n.selector,name:n.name,params:n.params,children}
 }
 return node(postcss.parse(css))
}
function skeleton(raw,d){let text=raw;for(const s of [...d.styles].reverse())if(!s.src)text=text.slice(0,s.loc.start.offset)+'__STYLE_CONTENT__'+text.slice(s.loc.end.offset);return text}
const rows=[]
for(const file of edits.changed_files){
 const before=fs.readFileSync(D+'before/'+file,'utf8'),after=fs.readFileSync(file,'utf8')
 assert.notEqual(before,after,file)
 if(file.endsWith('.vue')){
  const a=parse(before).descriptor,b=parse(after).descriptor
  assert.equal(skeleton(after,b),skeleton(before,a),'non-style bytes '+file)
  assert.equal(a.styles.length,b.styles.length)
  for(let i=0;i<a.styles.length;i++)if(!a.styles[i].src)assert.deepEqual(nonFont(a.styles[i].content),nonFont(b.styles[i].content),'non-font CSS '+file)
 }else assert.deepEqual(nonFont(before),nonFont(after),'non-font CSS '+file)
 rows.push({file,bytes:Buffer.byteLength(after),sha256:crypto.createHash('sha256').update(after).digest('hex')})
}
const global=fs.readFileSync('docs/.vitepress/theme/style.css','utf8')
assert(global.includes('--ev-table-unit: calc(var(--ev-doc-font-size) / 17)'))
assert(global.includes('min-width: 100px; font-size: inherit'))
assert(global.includes('--vp-custom-block-font-size: calc(var(--ev-table-unit) * 14)'))
assert(global.includes('.vp-doc table :is(button, input, select, textarea) { font: inherit; }'))
const result={passed:true,font_files:rows.length,rows,script_and_template_bytes_unchanged:true,non_font_CSS_semantics_unchanged:true,only_font_declarations_and_table_font_variables_changed:true,base_reader_px:17,root_rem_px:16,example_sizes:[16,18,22].map(reader=>({reader,compact12:reader*12/17,compact13:reader*13/17,ordinary94percent:reader*.94})),new_unit_tests_added:0}
fs.writeFileSync(D+'static-check-v1.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'})
console.log(JSON.stringify({passed:true,font_files:rows.length,script_template_bytes_unchanged:true,non_font_styles_unchanged:true}))
