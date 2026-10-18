import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {parse,compileScript,compileTemplate} from '@vue/compiler-sfc'
const output='research/unified-interaction-final-v1.json'
assert.ok(!fs.existsSync(output))
const identity=path=>{const b=fs.readFileSync(path);return {path,bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex')}}
const first=JSON.parse(fs.readFileSync('research/unified-interaction-calculations-v1.json'))
const component='docs/.vitepress/theme/components/UnifiedMultimodalLab.vue'
const archive='research/reading/unified-interactions-before-ui-v1/UnifiedMultimodalLab.vue.txt'
const current=fs.readFileSync(component,'utf8'),old=fs.readFileSync(archive,'utf8')
assert.equal(current.replace('错误：两组均值等权','错误：本地均值再等rank平均'),old)
for(const item of first.files){
  const actual=identity(item.path===component?archive:item.path)
  assert.equal(actual.bytes,item.bytes);assert.equal(actual.sha256,item.sha256)
}
const parsed=parse(current,{filename:component});assert.deepEqual(parsed.errors,[])
const script=compileScript(parsed.descriptor,{id:'unified-final'})
const template=compileTemplate({source:parsed.descriptor.template.content,filename:component,id:'unified-final',compilerOptions:{bindingMetadata:script.bindings}})
assert.deepEqual(template.errors,[])
const path='research/reading/multimodal-unified-course-candidate.md'
const prior=execFileSync('git',['show','cabe550e7144248406260f5714acbf9d28f38e62:'+path])
const priorBody=prior.subarray(prior.indexOf('\n# ')+1)
const now=fs.readFileSync(path),body=now.subarray(now.indexOf('\n# ')+1).toString('utf8')
const recovered=body.replace(/<UnifiedMultimodalLab mode="[^"]+" \/>\n\n/g,'')
assert.ok(Buffer.from(recovered).equals(priorBody))
const staticReport=JSON.parse(fs.readFileSync('research/unified-candidate-static-v16.json'))
assert.deepEqual(identity(path),staticReport.candidate)
for(const file of ['functional-v1','visual-v2','ui-label-recheck-v1']){
  assert.equal(JSON.parse(fs.readFileSync('output/playwright/unified1617/'+file+'.json')).passed,true)
}
const cleanup=JSON.parse(fs.readFileSync('output/playwright/unified1617/cleanup-v1.json','utf8').replace(/^\uFEFF/,''))
assert.equal(cleanup.listening,false);assert.equal(cleanup.browser_pid_present,false)
const result={passed:true,scope:'preserved source identities, one-label repair, final Vue compilation, previous body and saved browser receipts',
  component:identity(component),archived_component:identity(archive),candidate:identity(path),
  prior_body_bytes_recovered:priorBody.length,component_change:'only shortened naive reduction option label',
  calculations_rerun:false,full_browser_checks_rerun:false,formal_site_acceptance:false,cleanup_verified:true}
fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'})
console.log(JSON.stringify(result,null,2))
