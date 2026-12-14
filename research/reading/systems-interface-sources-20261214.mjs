// Structural inventory only. Never import or execute the inspected modules.
import { createRequire } from 'node:module'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { extname } from 'node:path'
import assert from 'node:assert/strict'
import { parse as sfc } from '@vue/compiler-sfc'
import { parse } from '@babel/parser'
import postcss from 'postcss'
const require=createRequire(import.meta.url)
const versions=Object.fromEntries(['@babel/parser','@vue/compiler-sfc','postcss'].map(
  key=>[key,require(key+'/package.json').version]))
const files=JSON.parse(readFileSync(0,'utf8'))
const result={}
const outline=[]
for(const {id,path,sha256} of files) {
  const data=readFileSync(path)
  assert.equal(createHash('sha256').update(data).digest('hex'),sha256)
  const ext=extname(path)
  const text=data.toString('utf8')
  const stats={lines:text.split(/\r?\n/).length-Number(text.endsWith('\n')),imports:0,
    statements:0,styles:0,rules:0,selectors:0,decl:0,template:false,scripts:0}
  function css(source){
    stats.styles++
    const sheet=postcss.parse(source,{from:undefined})
    sheet.walkRules(rule=>{stats.rules++;stats.selectors+=rule.selectors.length})
    sheet.walkDecls(()=>stats.decl++)
  }
  function js(source,lang) {
    stats.scripts++
    const plugins=['importAttributes']
    if(['ts','tsx','mts'].includes(lang))plugins.push('typescript')
    if(['tsx','jsx'].includes(lang))plugins.push('jsx')
    const tree=parse(source,{sourceType:'module',plugins})
    stats.statements+=tree.program.body.length
    stats.imports+=tree.program.body.filter(n=>n.type==='ImportDeclaration').length
    if(id===221){
      const get=(o,k)=>o.properties.find(p=>p.key.name===k).value
      const array=name=>tree.program.body.find(
        s=>s.declaration?.declarations?.[0]?.id?.name===name
      ).declaration.declarations[0].init.elements
      let chapter=0
      for(const part of array('parts')){
        for(const item of get(part,'chapters').elements) {
          const prefix=get(part,'prefix').value
          const n=chapter++
          outline.push({n,path:'docs'+prefix+'chapter'+n+'/index.md',
            title:get(item,'title').value,summary:get(item,'summary').value,
            lead:get(item,'lead').value,sections:get(item,'sections').elements.length})
        }
      }
      const entries=array('appendices')
      const present=entries.flatMap((x,i)=>x?[i]:[])
      const reconstructed=Array(entries.length)
      for(const k of present) reconstructed[k]=get(entries[k],'title').value
      let calls=0
      const sidebar=reconstructed.map(title=>{calls++;return {text:title}})
      stats.appendices={slots:reconstructed.length,positions:present,mapCalls:calls,
        afterSerialization:JSON.parse(JSON.stringify(sidebar)).map(x=>x===null?null:true)}
      for(const appendix of entries.filter(Boolean))outline.push({n:null,path:get(appendix,'source').value,
        title:get(appendix,'title').value,lead:get(appendix,'lead').value})
    }
  }
  if(ext==='.vue'){
    const {descriptor:unit,errors}=sfc(text,{filename:'sample.vue'})
    assert.deepEqual(errors,[],String(id))
    stats.template=!!unit.template
    for(const s of [unit.script,unit.scriptSetup])if(s)js(s.content,s.lang||'js')
    for(const sheet of unit.styles)css(sheet.content)
  }else if(ext==='.css')css(text)
  else js(text,ext.slice(1))
  result[id]=stats
}
console.log(JSON.stringify({node:process.version,versions,result,outline}))
