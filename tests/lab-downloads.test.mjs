import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {webcrypto,createHash} from 'node:crypto'
import loader from '../docs/.vitepress/theme/data/lab-downloads.data.js'
import {normalizedSHA256,identifyDownload,fileSHA256,MAX_FILE_BYTES} from '../docs/.vitepress/theme/utils/lab-downloads.mjs'

const read = p=>readFileSync(new URL('../'+p,import.meta.url))
const packs = loader.load()
const find = (s,name)=>identifyDownload(packs,s,name)
const sha = bytes=>createHash('sha256').update(bytes).digest('hex')
const byHash = new Map(packs.map(p=>[p.hash,p]))

test('every current digest leads to a guide actually linking this ZIP',()=>{
  const chart=read('docs/public/labs/archive-checksums.txt').toString().trim().split(/\r?\n/)
  assert.equal(packs.length,chart.length)
  for(const row of chart){
    const [hex,path]=row.split('  ')
    const picked=find(hex.toUpperCase(),path.split('/').at(-1))
    assert.equal(picked.kind,'current')
    assert.equal(picked.renamed,false)
    assert.ok(picked.pkg.notes.length)
    const guide = picked.pkg.lesson.link.replace(/\/$/,'/index')
    assert.ok(read('docs'+guide+'.md').toString().includes('](/'+path+')'))
  }
  assert.match(packs.find(p=>p.name==='shop-count-v1.zip').notes[0],/包内 MIT/)
  assert.match(packs.find(p=>p.name==='parallel-pairs.zip').notes[0],/查来源记录/)
  assert.equal(packs.filter(p=>p.notes.some(n=>n.includes('未放在同一目录'))).length,4)
})

test('same name before revision, retired names, and ZIPs also inside a live package',()=>{
  const pathChanges=read('docs/public/notices/reader-versions.txt').toString()
  const revisions=[...pathChanges.matchAll(/路径修订版 +([a-f0-9]{64})\r?\n  原包 +([a-f0-9]{64})/g)]
  assert.equal(revisions.length,16)
  for(const [,now,old] of revisions){
    const active=byHash.get(now)
    const original=find(old,active.name)
    assert.equal(original.kind,'original')
    assert.equal(original.renamed,false)
    assert.equal(original.pkg.hash,now)
  }
  const {history}=JSON.parse(read('scripts/pages-downloads.json'))
  let alsoBundled=0
  for(const {path,sha256} of history){
    const item=find(sha256)
    assert.equal(item.name,path.split('/').at(-1))
    if(item.kind==='member'){
      alsoBundled++
      assert.equal(item.pkg.name,'two-counter-source-v2.zip')
      assert.ok(packs.some(p=>p.name===item.member.retired))
    }else{
      assert.equal(item.kind,'retired')
      assert.notEqual(item.name,item.pkg.name)
    }
  }
  assert.equal(alsoBundled,3)
})

test('both same-name wheels have distinct parent packages and installation guides',()=>{
  const header=read('docs/public/notices/experiment-packages.txt').toString().split('◆')[0]
  const matched=[...header.matchAll(/来自 (.+)\r?\n  wheel SHA-256  (\w+)/g)].map(([,name,h])=>{
    const result=find(h)
    assert.equal(result.kind,'member')
    assert.equal(result.pkg.name,name)
    return result
  })
  assert.equal(matched.length,2)
  assert.equal(matched[0].name,matched[1].name)
  assert.match(matched[0].pkg.lesson.link,/delivering-a-debuggable-assistant$/)
  assert.match(matched[1].pkg.lesson.link,/labs\/multimodal-evidence-assistant$/)
  const nested=packs.flatMap(p=>p.inside)
  assert.equal(nested.length,12)
  for(const f of nested)assert.equal(find(f.hash).member.path,f.path)
})

test('match only the complete digest, even when a file is renamed or labelled as a different known ZIP',async()=>{
  const path='docs/public/labs/answer-windows/answer-windows.zip'
  const bytes=read(path)
  const h=await fileSHA256(new Blob([bytes]),webcrypto.subtle)
  assert.equal(h,sha(bytes))
  assert.equal(find('  '+h.toUpperCase()+'\n','shop-count-v1.zip').name,'answer-windows.zip')
  assert.equal(find(h,'another.zip').renamed,true)
  for(const value of ['',h.slice(0,-1),h+'0','z'+h.slice(1),h+'  filename',h.slice(0,20)+' '+h.slice(20)]){
    assert.equal(normalizedSHA256(value),'')
    assert.equal(find(value).kind,'invalid')
  }
  bytes[0]^=1
  const changed=find(await fileSHA256(new Blob([bytes]),webcrypto.subtle),'answer-windows.zip')
  assert.equal(changed.kind,'unknown')
  assert.equal(changed.sameName.hash,h)
  assert.equal(find(changed.hash,'unknown.zip').sameName,undefined)
})

test('unsupported or oversized files are never read, and I/O failure is not reported as an unmatched digest',async()=>{
  const large={size:MAX_FILE_BYTES+1,arrayBuffer(){throw Error('unexpected read')}}
  assert.equal(await fileSHA256(large,webcrypto.subtle),'')
  assert.equal(await fileSHA256({...large,size:2},null),'')
  await assert.rejects(fileSHA256({...large,size:2},webcrypto.subtle),/unexpected read/)
  assert.equal(await fileSHA256(new Blob([]),webcrypto.subtle),sha(Buffer.alloc(0)))
})
