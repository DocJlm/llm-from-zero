import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
const D='research/hunyuan-audio-formal-v1',sha=b=>crypto.createHash('sha256').update(b).digest('hex')
const related={
 'course/16-multimodal/audio-inputs.md':['model-hunyuan-audio','lab-beat-preservation'],
 'course/16-multimodal/speech-generation-dialogue.md':['paper-hunyuan-auk'],
 'course/16-multimodal/flow-matching.md':['paper-hunyuan-auk','lab-beat-preservation'],
 'course/16-multimodal/video-time-evidence.md':['paper-hunyuan-foley','lab-beat-preservation'],
 'course/16-multimodal/video-generation.md':['model-hunyuan-audio'],
 'models/hunyuan-video.md':['model-hunyuan-audio','paper-hunyuan-foley'],
 'labs/reference-voice.md':['lab-beat-preservation','paper-hunyuan-auk'],
 'resources/memory-ledger.md':['lab-beat-preservation']
}
const pending=[],records=[]
for(const [name,additions] of Object.entries(related)){
 const file='docs/zh-cn/'+name,before=fs.readFileSync(path.join(D,'before',file)),text=before.toString('utf8'),match=text.match(/^---\r?\n([\s\S]*?)\r?\n---/)
 assert.ok(match,name);const meta=matter(text).data;assert.ok(Array.isArray(meta.related));assert.ok(additions.every(id=>!meta.related.includes(id)))
 const ids=[...meta.related,...additions],nl=match[1].includes('\r\n')?'\r\n':'\n';let header
 if(match[1].trimStart().startsWith('{')){
  const value=JSON.stringify(ids,null,2).replaceAll('\n','\n  ').replaceAll('\n',nl)
  header=match[1].replace(/("related"\s*:\s*)\[[\s\S]*?\]/,(_,prefix)=>prefix+value)
 }else{
  assert.ok(ids.every(id=>/^[a-z0-9-]+$/.test(id)))
  header=match[1].replace(/^related:[^\r\n]*(?:\r?\n[ \t]+[^\r\n]*)*/m,'related:'+nl+ids.map(id=>'  - '+id).join(nl))
 }
 assert.notEqual(header,match[1]);const start=text.indexOf(match[1]),after=Buffer.from(text.slice(0,start)+header+text.slice(start+match[1].length),'utf8')
 const afterText=after.toString('utf8'),end=afterText.match(/^---\r?\n([\s\S]*?)\r?\n---/)[0].length
 assert.equal(text.slice(match[0].length),afterText.slice(end),'old prose changed')
 const changed=matter(afterText).data;assert.deepEqual({...changed,related:meta.related},meta);assert.deepEqual(changed.related,ids)
 const current=fs.readFileSync(file);assert.ok(current.equals(before)||current.equals(after),'unexpected concurrent edit '+file)
 pending.push([file,after]);records.push({path:file,before_sha256:sha(before),after_sha256:sha(after),related_added:additions,old_prose_unchanged:true,frontmatter_format:match[1].trimStart().startsWith('{')?'JSON':'YAML'})
}
for(const [file,bytes] of pending)fs.writeFileSync(file,bytes)
const result={pages:['models/hunyuan-audio','papers/hunyuan-foley','papers/hunyuan-auk','labs/beat-preservation'],components:['AudioClockLab','AudioEditEvidenceLab'],backlinks:records,new_neural_calls:0,Lab_source_or_results_changed:false}
fs.writeFileSync(path.join(D,'integration.json'),JSON.stringify(result,null,2)+'\n');console.log({pages:4,related_links_added:Object.values(related).flat().length,old_prose_preserved:8})
