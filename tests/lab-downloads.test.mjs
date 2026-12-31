import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {webcrypto,createHash} from 'node:crypto'
import {packs} from './support/download-data.mjs'
import {skippedInputs,readInput} from './support/sparse-inputs.mjs'
import {normalizedSHA256,identifyDownload,fileSHA256,MAX_FILE_BYTES,noticeScope,archivedLicense} from '../docs/.vitepress/theme/utils/lab-downloads.mjs'

const read = p=>readFileSync(new URL('../'+p,import.meta.url))
const find = (s,name)=>identifyDownload(packs,s,name)
const sha = bytes=>createHash('sha256').update(bytes).digest('hex')
const byHash = new Map(packs.map(p=>[p.hash,p]))
const updates=JSON.parse(read('docs/.vitepress/application-versions.json'))
const voice=JSON.parse(read('docs/.vitepress/voice-version.json'))
const supplements=JSON.parse(read('docs/.vitepress/notice-versions.json'))
const previousToCurrent=new Map([...updates,voice,...supplements].map(row=>[row.previous,row.current]))

test('nine exact archived ZIPs locate the notice beside their licence without matching a name alone',()=>{
  const notes=JSON.parse(read('docs/.vitepress/archived-notices.json'))
  assert.equal(notes.notice,sha(read('THIRD_PARTY_NOTICES.md')))
  assert.equal(notes.book,sha(read('LICENSE.md')))
  const expected=new Map(notes.archives.map(r=>[r.sha256,r.member]))
  assert.equal(expected.size,9)
  const {history}=JSON.parse(read('scripts/pages-downloads.json'))
  const types=[]
  for(const {path,sha256} of history){
    const record=find(sha256.toUpperCase(),'renamed.zip')
    assert.equal(archivedLicense(record),expected.get(sha256)??null)
    if(expected.has(sha256))types.push(record.kind)
    assert.equal(archivedLicense(find('0'.repeat(64),path.split('/').at(-1))),null)
  }
  assert.equal(types.filter(t=>t==='member').length,3)
  assert.equal(types.filter(t=>t==='retired').length,6)
  for(const p of packs){
    for(const id of [p.hash,p.original,...p.inside.map(r=>r.hash),...p.older.map(r=>r.hash)]){
      if(id)assert.equal(archivedLicense(find(id)),expected.get(id)??null)
    }
  }
  for(const value of ['',null,undefined,'n/a'])assert.equal(archivedLicense(find(value)),null)
})

test('only the four exact earlier downloads receive the missing notice guidance',()=>{
  assert.equal(packs.filter(p=>p.beforeNotice).length,4)
  for(const s of supplements){
    const earlier=find(s.previous,'renamed.zip')
    const live=find(s.current)
    assert.equal(earlier.kind,'retired')
    assert.equal(earlier.renamed,true)
    assert.equal(noticeScope(earlier),'comparison')
    assert.equal(earlier.pkg.beforeNotice,earlier.hash)
    assert.equal(earlier.pkg,live.pkg)
    assert.equal(live.kind,'current')
    assert.ok(live.pkg.notes.includes('另见  '+s.member))
    const unknown=find('0'.repeat(64),live.name)
    assert.equal(unknown.kind,'unknown')
    assert.notEqual(unknown.hash,live.pkg.beforeNotice)
    assert.notEqual(live.pkg.original,live.pkg.beforeNotice)
  }
})

test('all three previous application ZIPs resolve to their replacements, not their contents',()=>{
  assert.equal(updates.length,3)
  for(const row of updates){
    const {name}=byHash.get(row.current)
    assert.equal(row.path.split('/').at(-1),name)
    assert.equal(find(row.current,name).kind,'current')
    const old=find(row.previous,name)
    assert.equal(old.kind,'retired')
    assert.equal(old.pkg.hash,row.current)
    assert.equal(old.renamed,false)
    assert.equal(noticeScope(old),'comparison')
    for(const hash of row.retired ?? []){
      const prior=find(hash,name)
      assert.equal(prior.kind,'retired')
      assert.equal(prior.pkg.hash,row.current)
      assert.equal(noticeScope(prior),'comparison')
    }
  }
})

test('only the immediate predecessors have unchanged installers and missing browser notices',()=>{
  const browser=updates.filter(row=>row.browserMember)
  assert.deepEqual(browser.map(row=>row.browserMember),['assistant-workbook/dist/browser-MIT.txt','browser-MIT.txt'])
  assert.equal(packs.filter(p=>p.beforeBrowser).length,2)
  for(const row of browser){
    const old=find(row.previous,'renamed.zip')
    assert.equal(old.renamed,true)
    assert.equal(old.kind,'retired')
    assert.equal(old.hash,old.pkg.beforeBrowser)
    assert.equal(old.pkg,find(row.current).pkg)
    assert.equal(old.pkg.browserMember,row.browserMember)
    assert.ok(old.pkg.notes.includes('另见  '+row.browserMember))
    for(const earlier of row.retired??[]) assert.notEqual(find(earlier).hash,old.pkg.beforeBrowser)
    for(const item of old.pkg.inside) assert.equal(find(item.hash).pkg,old.pkg)
  }
})

test('previous speech downloads point only to the records edition',()=>{
  const {name}=byHash.get(voice.current)
  assert.equal(name,'speech-generation.zip')
  for(const h of [voice.previous,...voice.retired]){
    const item=find(h,name)
    assert.equal(item.kind,'retired')
    assert.equal(item.pkg.hash,voice.current)
    assert.equal(noticeScope(item),'comparison')
  }
})

test('the Lab86 single step still explains why the version check was skipped',()=>{
  const page=read('docs/zh-cn/course/15-applications/limited-tools.md').toString()
  const section=page.split('{#replay-card-inputs}')[1].split('\n### 8.2')[0]
  for(const word of ['版本检查','暂存','try_cards.py','card-v2','调用缓存','执行器','call_id_conflict']) assert.ok(section.includes(word),word)
  const first=updates.find(row=>row.path.endsWith('/application-retrieval.zip'))
  assert.deepEqual(first.retired,['89ff2d57b988576bded83d40aaf05294a34854f112fab126f456bb5de7f945c1',
    '4bdabcee827f95533458ca5af7710d77e32d8192d26699ddad4c30b63f3408e4'])
})

test('Lab95 in the manual and the exercise introduction point to the same heading',()=>{
  const {fragment,lesson}=JSON.parse(read('docs/.vitepress/theme/data/course-labs.json')).find(r=>r.lab===95)
  assert.equal(lesson,1513)
  const chapter=read('docs/zh-cn/course/15-applications/untrusted-data-and-permissions.md').toString()
  assert.ok(chapter.includes('](#'+fragment+')'))
  assert.equal(chapter.split('\n').filter(line=>line.startsWith('### 8.1 ')&&line.endsWith('{#'+fragment+'}')).length,1)
})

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
  assert.equal(packs.filter(p=>p.notes.some(n=>n.includes('未放在同一目录'))).length,0)
})

test('show content guidance only for reviewed current bytes, including renamed downloads',()=>{
  const guidance = packs.filter(p=>noticeScope(find(p.hash,'renamed.zip'))==='source')
  assert.equal(guidance.length,8)
  const note = name=>guidance.find(p=>p.name===name).notes.join(' ')
  assert.match(note('scorer-package-v2.zip'),/truth\.jsonl.*7 条手写回答.*前 8 条/)
  assert.match(note('ptq-package-v1.zip'),/16 条输入.*不含 truth\.jsonl.*前 8 条/)
  assert.match(note('inference-cpu-record.zip'),/27 份响应体.*采集时的 client\.py/)
  assert.match(note('indexpool-v1.zip'),/不含 GLM 权重.*NumPy/)
  for (const pkg of packs) {
    const result=find(pkg.hash)
    assert.equal(noticeScope(result),guidance.includes(pkg)?'source':'package')
    assert.equal(noticeScope(find('0'.repeat(64),pkg.name)),'comparison')
    assert.equal(noticeScope({...result,hash:'0'.repeat(64)}),'comparison')
    for(const member of pkg.inside) assert.equal(noticeScope(find(member.hash)),'member')
  }
  assert.equal(noticeScope(find('0'.repeat(64),'other.zip')),null)
})

test('same name before revision, retired names, and ZIPs also inside a live package',()=>{
  const pathChanges=read('docs/public/notices/reader-versions.txt').toString()
  const revisions=[...pathChanges.matchAll(/路径修订版 +([a-f0-9]{64})\r?\n  原包 +([a-f0-9]{64})/g)]
  assert.equal(revisions.length,19)
  for(const [,now,old] of revisions){
    const active=byHash.get(previousToCurrent.get(now) ?? now)
    const original=find(old,active.name)
    assert.equal(original.kind,'original')
    assert.equal(noticeScope(original),'comparison')
    assert.equal(original.renamed,false)
    assert.equal(original.pkg.hash,active.hash)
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
      assert.equal(noticeScope(item),'comparison')
      assert.notEqual(item.name,item.pkg.name)
    }
  }
  assert.equal(alsoBundled,3)
})

test('original historical ZIPs still direct readers to the same guide after path changes',()=>{
  const {history}=JSON.parse(read('scripts/pages-downloads.json'))
  // Pin the four original identities independently of any later rewriting of the plan.
  const originals = new Map([
    ['small-lm-project-v1.zip','93b3648a43d508620bdfe7fae33b9530a5ddb67624167e0567f103ec96aeef0c'],
    ['small-lm-project-v2.zip','a14044348cff400b6103b7d0c926517691134f9800f2a10684e5924fd23b2a86'],
    ['capability-project-v1.zip','7fa25712941d1df044761f835501ca31dc54ca05c079f3260a017fdaf6ca54fe'],
    ['warehouse-source-v1.zip','2688138d79b05f80c368404134ab3ede483487ff626ea5f6f71027933eff7637']
  ])
  for(const [name,hash] of originals){
    const row=history.find(r=>r.path.endsWith('/'+name))
    const before=find(hash,name), after=find(row.sha256,name)
    assert.equal(row.previousSha256 ?? row.sha256,hash)
    assert.equal(before.kind,'retired')
    assert.equal(before.name,name)
    assert.equal(after.kind,'retired')
    assert.equal(before.pkg,after.pkg)
    assert.notEqual(before.pkg.hash,hash)
  }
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
  const bytes=readInput(path,skippedInputs([path],p=>p===path))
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
