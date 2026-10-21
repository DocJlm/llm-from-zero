import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import {katex} from '@mdit/plugin-katex'
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs'
import {collectPages} from '../docs/.vitepress/content.mjs'
const out='research/glm-primary-intake-v1/static-v1';assert.ok(!fs.existsSync(out));fs.mkdirSync(out)
fs.copyFileSync(import.meta.filename,out+'/check-glm-candidate-v1.mjs')
const files=['research/glm-primary-intake-v1/paper-candidate.md','labs/126-glm-blank-infilling/README.md','labs/126-glm-blank-infilling/RESEARCH-DESIGN-V1.md']
const md=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
const pages=collectPages(),byId=new Map(pages.map(p=>[p.id,p]));assert.equal(pages.length,276)
const warnings=[],oldWarn=console.warn;console.warn=(...args)=>warnings.push(args.join(' '))
let result
try{
  const rows=[]
  for(const file of files){
    const raw=fs.readFileSync(file),{data,content}=matter(raw.toString('utf8')),tokens=md.parse(content,{}),html=md.render(content)
    const links=[];const walk=items=>{for(const t of items){if(t.type==='link_open')links.push(t.attrGet('href'));if(t.children)walk(t.children)}};walk(tokens)
    for(const link of links){
      if(link.startsWith('/zh-cn/'))assert.ok(pages.some(p=>p.link===link),link)
      else if(!/^(https?:|#)/.test(link))assert.ok(fs.existsSync(path.resolve(path.dirname(file),link.split('#')[0])),link)
    }
    const clean=content.replace(/^```[^\n]*\n[\s\S]*?^```\s*$/gm,'')
    const formulas=[...clean.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
    for(const f of formulas)KaTeX.renderToString(f[1]??f[2],{throwOnError:true,strict:'error',trust:false,displayMode:f[1]!==undefined})
    assert.equal((html.match(/class="katex"/g)||[]).length,formulas.length)
    if(file===files[0]){
      assert.equal(data.id,'paper-glm');assert.ok(!byId.has(data.id));assert.ok(fs.existsSync(data.code))
      for(const p of data.prerequisites)assert.equal(byId.get(p.id)?.link,p.link)
      for(const id of data.related)assert.ok(byId.has(id),id)
      assert.equal(tokens.filter(t=>t.type==='heading_open'&&t.tag==='h2').length,8)
      assert.equal((html.match(/<details>/g)||[]).length,6);assert.equal(formulas.length,3)
    }
    fs.writeFileSync(`${out}/${path.basename(file,'.md')}.html`,html,{flag:'wx'})
    rows.push({file,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex'),h2:tokens.filter(t=>t.type==='heading_open'&&t.tag==='h2').length,
      answers:(html.match(/<details>/g)||[]).length,formulas:formulas.length,local_links:links.filter(u=>!u.startsWith('http'))})
  }
  assert.deepEqual(warnings,[])
  assert.ok(Math.abs((70.7-66.1)/66.1*100-6.959152798790)<1e-9)
  result={passed:true,scope:'same-author candidate Markdown, strict formulas, local links and existing IDs; not formal-site/build/browser acceptance',rows,warnings,formal_content:269,navigation:7}
}catch(error){result={passed:false,error:String(error),stack:error.stack,warnings}}
console.warn=oldWarn;fs.writeFileSync(out+'/report.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(result));if(!result.passed)process.exitCode=1
