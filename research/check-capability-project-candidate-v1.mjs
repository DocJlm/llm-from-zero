import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import {katex as plugin} from '@mdit/plugin-katex'
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs'
import {collectPages} from '../docs/.vitepress/content.mjs'

const file='research/reading/capability-project-course-candidate.md'
const output=process.argv[2]??'research/capability-project-candidate-static-v1.json'
assert.ok(!fs.existsSync(output))
const raw=fs.readFileSync(file), hash=crypto.createHash('sha256').update(raw).digest('hex')
const warnings=[], oldWarn=console.warn
console.warn=(...args)=>warnings.push(args.join(' '))
let result
try{
  const {data,content}=matter(raw.toString('utf8'))
  const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput})
  const tokens=md.parse(content,{}), html=md.render(content)
  const formulas=[...content.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
  for(const f of formulas)KaTeX.renderToString(f[1]??f[2],{throwOnError:true,strict:'error',trust:false,displayMode:f[1]!==undefined})
  assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length)
  const count=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag==='h'+n).length
  assert.deepEqual([count(1),count(2),count(3)],[1,8,36])
  assert.equal((html.match(/<details>/g)??[]).length,6)
  const pages=collectPages(),byId=new Map(pages.map(p=>[p.id,p]))
  assert.equal(pages.length,267);assert.ok(!byId.has(data.id))
  for(const p of data.prerequisites)assert.equal(p.link,byId.get(p.id).link)
  for(const id of data.related)if(id!=='lab-capability-project')assert.ok(byId.has(id),id)
  for(const match of content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g))
    assert.ok(pages.some(p=>p.link===match[1]),match[1])
  assert.equal(data.order,1708);assert.equal(data.sources.length,6);assert.ok(fs.existsSync(data.code))
  const evidence=JSON.parse(fs.readFileSync('labs/122-capability-project/results/project-report-v1/reader-evidence.json'))
  const asFixed=x=>x.toFixed(6)
  for(const r of evidence.table_content_nll_excludes_eos){
    assert.ok(content.includes(`| ${r.model} | ${asFixed(r.new_validation_content_nll)} | ${asFixed(r.old_validation_content_nll)} | 0/40 | 0/16 |`))
    assert.equal(r.new_confirmation_correct,0);assert.equal(r.old_confirmation_correct,0)
  }
  assert.equal(8*(2048+1024)*2+8*(1024+1024)*2+8*(3072+1024)*3,180224)
  assert.equal(28*180224,5046272);assert.equal(151936*1024,155582464)
  assert.equal(12*596049920,7152599040);assert.equal(18*12*596049920,128746782720)
  assert.equal(800*3/16,150);assert.equal(8776*3,26328);assert.equal(64+6*12+5+7,148)
  const checks=JSON.parse(fs.readFileSync('labs/122-capability-project/results/public-pipeline-checks-v1/audit.json'))
  assert.equal(checks.actual_optimizer_updates,12);assert.equal(checks.guard_count,17)
  const pair=evidence.paired_old_records['lora-17081']['cpu-old-train'].copy.summary
  assert.deepEqual([pair.kept,pair.lost,pair.gained,pair.neither],[1,1,1,21])
  assert.equal(pair.retained_among_base_correct,.5)
  assert.equal(evidence.paired_old_records['lora-17081']['cpu-old-confirmation'].copy.summary.retained_among_base_correct,null)
  assert.deepEqual(warnings,[])
  result={passed:true,scope:'candidate Markdown/strict formulas/metadata links and saved result table identities; not independent review or formal site acceptance',
    file,bytes:raw.length,sha256:hash,headings:[count(1),count(2),count(3)],math:formulas.length,
    display_math:formulas.filter(f=>f[1]!==undefined).length,answers:6,sources:6,
    pending_related_page:'lab-capability-project',formal_content:260,navigation:7,warnings}
}catch(error){
  result={passed:false,file,bytes:raw.length,sha256:hash,error:String(error),stack:error.stack,warnings}
}
console.warn=oldWarn
fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'})
console.log(JSON.stringify(result,null,2))
if(!result.passed)process.exitCode=1
