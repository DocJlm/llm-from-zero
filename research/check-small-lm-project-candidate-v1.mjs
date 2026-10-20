import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import {katex as plugin} from '@mdit/plugin-katex'
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs'
import {collectPages} from '../docs/.vitepress/content.mjs'
const file='research/reading/small-lm-project-course-candidate.md'
const output=process.argv[2]??'research/small-lm-project-candidate-static-v1.json'
assert.ok(!fs.existsSync(output))
const raw=fs.readFileSync(file), hash=crypto.createHash('sha256').update(raw).digest('hex')
const warnings=[],oldWarn=console.warn
console.warn=(...args)=>warnings.push(args.join(' '))
let result
try {
  const {data,content}=matter(raw.toString('utf8'))
  const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput})
  const tokens=md.parse(content,{}),html=md.render(content)
  const noFences=content.replace(/^~~~[^\n]*\n[\s\S]*?^~~~\s*$/gm,'')
  const formulas=[...noFences.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
  for(const f of formulas)KaTeX.renderToString(f[1]??f[2],{throwOnError:true,strict:'error',trust:false,displayMode:f[1]!==undefined})
  assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length)
  const count=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag==='h'+n).length
  assert.deepEqual([count(1),count(2),count(3)],[1,8,36])
  assert.equal((html.match(/<details>/g)??[]).length,6)
  const pages=collectPages(),byId=new Map(pages.map(p=>[p.id,p]))
  assert.equal(pages.length,265);assert.ok(!byId.has(data.id))
  for(const p of data.prerequisites)assert.equal(p.link,byId.get(p.id).link)
  for(const id of data.related)assert.ok(byId.has(id),id)
  assert.equal(data.order,1707);assert.equal(data.sources.length,6);assert.ok(fs.existsSync(data.code))
  const read=p=>JSON.parse(fs.readFileSync(p))
  const cpu=read('labs/121-small-lm-project/results/cpu-stage-v1/audit/audit.json')
  const publicData=read('research/small-lm-project-public-intake-v1/study-material.json')
  const generation=read('labs/121-small-lm-project/results/generation-v1/audit.json')
  assert.ok(cpu.passed&&generation.passed)
  assert.equal(publicData.effect_comparison_enabled,false);assert.equal(publicData.training_exact_copies_removed,0)
  assert.deepEqual(['train-retain','validation','test'].map(r=>publicData.statistics[r].documents),[15902,4098,2000])
  assert.equal(generation.samples.length,8)
  assert.ok(generation.samples.every(x=>!x.valid_utf8&&x.steps===32&&x.bytes===32&&x.stop_reason==='step_budget'))
  const design=read('labs/121-small-lm-project/profiles-v1.json')
  const profile=design.profiles.cpu_mechanism
  const history=read('labs/121-small-lm-project/results/cpu-stage-v1/continuous/run.json').history
  for(const row of history){
    const k=row.update,w=profile.warmup_updates,u=profile.updates,max=design.optimizer.learning_rate,min=profile.minimum_lr
    const lr=k<=w?max*k/w:min+(max-min)/2*(1+Math.cos(Math.PI*(k-w)/(u-w)))
    assert.ok(Math.abs(lr-row.lr)<1e-18)
  }
  for(const p of Object.values(design.profiles)){
    const parameters=259*p.width+p.context*p.width+p.layers*(12*p.width*p.width+13*p.width)+2*p.width
    assert.equal(parameters,p.width===32?34784:4870912)
    assert.equal(p.world_size*p.micro_batch_per_rank*p.accumulation*p.context,p.targets_per_update)
  }
  assert.equal((2+3+1)/3,2);assert.ok(Math.abs(Math.log2(259)-8.016808287686555)<1e-14)
  assert.equal(2827+16+259,3102)
  assert.deepEqual(warnings,[])
  result={passed:true,scope:'candidate Markdown, strict formulas, existing metadata links and declared saved measurements; not independent review or formal-site acceptance',
          file,bytes:raw.length,sha256:hash,headings:[count(1),count(2),count(3)],
          math:formulas.length,display_math:formulas.filter(f=>f[1]!==undefined).length,
          answers:6,sources:6,formal_content:258,navigation:7,warnings}
} catch(error) {
  result={passed:false,file,bytes:raw.length,sha256:hash,error:String(error),stack:error.stack,warnings}
}
console.warn=oldWarn
fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'})
console.log(JSON.stringify(result,null,2))
if(!result.passed)process.exitCode=1
