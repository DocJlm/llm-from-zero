import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import { parse, compileScript, compileTemplate } from '@vue/compiler-sfc'

const output='research/video-generation-ui-fix-v1.json'
assert.ok(!fs.existsSync(output))
const path='docs/.vitepress/theme/components/VideoGenerationLab.vue'
const data=fs.readFileSync(path),source=data.toString('utf8'),first=JSON.parse(fs.readFileSync('research/video-generation-interaction-calculations-v1.json'))
const sha=b=>crypto.createHash('sha256').update(b).digest('hex')
const newline=source.includes('\r\n')?'\r\n':'\n'
const reconstructed=source.replace(`function reset() {${newline}  copied.value=''${newline}`,`function reset() {${newline}`)
  .replace('显示值经过舍入；宽表可横向滚动，完整精度和来源见记录','显示数值经过舍入，完整精度和来源见记录')
assert.equal(sha(Buffer.from(reconstructed)),first.files.find(r=>r.path===path).sha256)
for(const row of first.files.filter(r=>r.path!==path))assert.equal(sha(fs.readFileSync(row.path)),row.sha256)
const {descriptor,errors}=parse(source,{filename:path});assert.deepEqual(errors,[])
const script=compileScript(descriptor,{id:'video-generation-lab'})
const compiled=compileTemplate({source:descriptor.template.content,filename:path,id:'video-generation-lab',compilerOptions:{bindingMetadata:script.bindings}})
assert.deepEqual(compiled.errors,[])
const report={passed:true,scope:'two-line UI-only repair; original calculations not rerun',
  changes:['reset clears copy feedback even when input values already equal defaults','footer explicitly says wide tables scroll horizontally'],
  exact_previous_source_reconstruction:true,calculation_module_and_data_unchanged:true,
  current_component:{path,bytes:data.length,sha256:sha(data)},previous_component:first.files.find(r=>r.path===path)}
fs.writeFileSync(output,JSON.stringify(report,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(report))
