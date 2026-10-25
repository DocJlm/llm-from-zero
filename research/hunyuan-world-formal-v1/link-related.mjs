import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
const D='research/hunyuan-world-formal-v1',sha=b=>crypto.createHash('sha256').update(b).digest('hex')
const related={
 'models/hunyuan-3d.md':['model-hunyuan-world','lab-doorway-world'],
 'models/hunyuan-video.md':['model-hunyuan-world','paper-worldplay'],
 'models/hunyuan-image.md':['model-hunyuan-world'],
 'labs/star-surface.md':['lab-doorway-world','paper-worldmirror'],
 'course/16-multimodal/video-time-evidence.md':['paper-worldplay','lab-doorway-world'],
 'resources/memory-ledger.md':['lab-doorway-world']
}
const pending=[],records=[]
for(const [name,additions] of Object.entries(related)){
 const file='docs/zh-cn/'+name,before=fs.readFileSync(path.join(D,'before',file)),text=before.toString('utf8'),match=text.match(/^---\r?\n([\s\S]*?)\r?\n---/)
 assert.ok(match);const meta=matter(text).data;assert.ok(Array.isArray(meta.related));assert.ok(additions.every(id=>!meta.related.includes(id)))
 const ids=[...meta.related,...additions],nl=match[1].includes('\r\n')?'\r\n':'\n';let header
 if(match[1].trimStart().startsWith('{'))header=match[1].replace(/("related"\s*:\s*)\[[\s\S]*?\]/,(_,prefix)=>prefix+JSON.stringify(ids,null,2).replaceAll('\n','\n  ').replaceAll('\n',nl))
 else header=match[1].replace(/^related:[^\r\n]*(?:\r?\n[ \t]+[^\r\n]*)*/m,'related:'+nl+ids.map(id=>'  - '+id).join(nl))
 assert.notEqual(header,match[1]);const start=text.indexOf(match[1]),after=Buffer.from(text.slice(0,start)+header+text.slice(start+match[1].length),'utf8')
 const afterText=after.toString('utf8'),end=afterText.match(/^---\r?\n([\s\S]*?)\r?\n---/)[0].length
 assert.equal(text.slice(match[0].length),afterText.slice(end));assert.deepEqual({...matter(afterText).data,related:meta.related},meta)
 assert.ok(fs.readFileSync(file).equals(before));pending.push([file,after]);records.push({path:file,before_sha256:sha(before),after_sha256:sha(after),related_added:additions,old_prose_unchanged:true})
}
for(const [file,bytes] of pending)fs.writeFileSync(file,bytes)
fs.writeFileSync(path.join(D,'integration.json'),JSON.stringify({pages:['models/hunyuan-world','papers/hunyuan-world1','papers/worldmirror','papers/worldplay','papers/hunyuan-world2','labs/doorway-world'],components:['HiddenBranchLab','PersistentWorldLab'],backlinks:records,Lab_source_or_results_changed:false},null,2)+'\n')
console.log({pages:6,related_links_added:Object.values(related).flat().length,old_prose_preserved:6})
