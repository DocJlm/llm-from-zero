import fs from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'
import postcss from 'postcss'
import {parse} from '@vue/compiler-sfc'
const D='research/table-reader-font-v1/',edits=JSON.parse(fs.readFileSync(D+'font-edits-v1.json','utf8'))
function undo(css,file){
 const changes=[]
 postcss.parse(css).walkDecls(d=>{
  const ats=[];for(let p=d.parent.parent;p&&p.type!=='root';p=p.parent)if(p.type==='atrule')ats.push('@'+p.name+' '+p.params)
  const matches=edits.edits.filter(e=>e.file===file&&e.selector===d.parent.selector&&e.property===d.prop&&e.after===d.value&&JSON.stringify(e.at_rules)===JSON.stringify(ats))
  if(!matches.length)return
  assert(new Set(matches.map(e=>e.before)).size===1)
  const at=d.source.start.offset+d.prop.length+d.raws.between.length;assert.equal(css.slice(at,at+d.value.length),d.value)
  changes.push({at,end:at+d.value.length,value:matches[0].before})
 })
 for(const c of changes.sort((a,b)=>b.at-a.at))css=css.slice(0,c.at)+c.value+css.slice(c.end)
 return css
}
const restore=[]
for(const file of edits.changed_files){
 const raw=fs.readFileSync(file,'utf8'),before=fs.readFileSync(D+'before/'+file,'utf8');let out=raw
 if(file.endsWith('/style.css'))out=out.replace('\n  /* Keep authored compact table proportions while following the reader font setting. */\n  --ev-table-unit: calc(var(--ev-doc-font-size) / 17);','').replace('min-width: 100px; font-size: inherit;','min-width: 100px;')
 else if(file.endsWith('.vue')){for(const s of parse(raw).descriptor.styles.toReversed())if(!s.src)out=out.slice(0,s.loc.start.offset)+undo(s.content,file)+out.slice(s.loc.end.offset)}
 else out=undo(out,file)
 assert.equal(out,before,file);restore.push({file,raw,before})
}
// All reverse transformations verified before any write; only our font edits are reverted.
for(const {file,raw,before} of restore){const target=D+'initial-patch/'+file;fs.mkdirSync(path.dirname(target),{recursive:true});fs.writeFileSync(target,raw,{flag:'wx'});fs.writeFileSync(file,before)}
fs.copyFileSync(D+'patch-fonts.mjs',D+'patch-fonts-before-replay.mjs',fs.constants.COPYFILE_EXCL)
console.log(JSON.stringify({restored_exactly:restore.length,reason:'Narrow selector targeting to table tags and actual table classes; preserve unrelated graphics/card fonts.'}))
