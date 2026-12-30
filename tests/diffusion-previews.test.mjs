import assert from 'node:assert/strict'
import test from 'node:test'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { buildMediaIndex } from '../docs/.vitepress/theme/data/media-index.data.js'
import { skippedInputs, readInput } from './support/sparse-inputs.mjs'
import { chainRoot, galleryRoot, describeFrame, compareTile, examples } from '../docs/.vitepress/theme/utils/diffusion-previews.mjs'

const read = key => JSON.parse(readFileSync('docs/.vitepress/diffusion-'+key+'.json'))
const summary = read('images')
const scores = read('scores')
const skipped = skippedInputs(['docs/public/'], path=>/\.(png|svg|wav|flac|mp4|rgb|f32)$/i.test(path))
const lookup = buildMediaIndex(new Map([...skipped].map(([path,bytes])=>[path.slice('docs/public/'.length),bytes])))
const digest = path => createHash('sha256').update(readInput('docs/public/'+path,skipped)).digest('hex')
const frame = name => describeFrame(galleryRoot + name, summary)

test('156 张过程图、24 张模板条图、864 张输出条图和 2 张对照图按位置核对', () => {
  const buckets = {}, locations = new Set(), used = new Set()
  for (const [hash, {paths}] of Object.entries(lookup.index)) {
    for (const path of paths) {
      const item = describeFrame(path, summary)
      if (!item) continue
      assert.equal(hash, digest(path))
      buckets[item.kind] = (buckets[item.kind] || 0)+1
      locations.add(hash)
      assert.ok(lookup.routes[path.startsWith(chainRoot) ? chainRoot : galleryRoot].credit.endsWith('/CREDITS.txt'))
      assert.ok(item.archives.every(i=>summary.archives[i].name.endsWith('.zip')))
      if (item.kind==='strip') {
        used.add(item.job)
        assert.equal(item.start, 128*item.index)
        assert.equal(item.condition.id, path.slice(-10,-4))
        assert.equal(item.member,'sample-galleries/'+item.job+'.npz')
      }
    }
  }
  assert.deepEqual(buckets,{chain:156,strip:864,target:24,panel:2})
  assert.equal(locations.size,1018)
  assert.deepEqual([...used].sort(),Object.keys(scores).sort())
  assert.deepEqual([1,2].map(n=>[...used].filter(j=>summary.jobs[j].archives.includes(n)).length),[24,32])
  assert.equal([...used].filter(j=>summary.jobs[j].archives.length===2).length,20)
})

test('一份末图可以同时指出两个数组名；轨迹字段与输入上传的名字无关', () => {
  const hash=digest(chainRoot+'ddim100-0-final.png')
  const items=lookup.index[hash].paths.map(path=>describeFrame(path,summary))
  assert.deepEqual(items.map(x=>x.field).sort(),['clean_9','final'])
  assert.ok(items.every(x=>x.seed===119000000 && x.member==='C02-ddim100/slot-00/states.npz'))
  assert.equal(describeFrame('renamed.png',summary),null)
  for (const path of ['ddim50-0-clean_9.png','ddim100-4-final.png','extra/ddim100-0-final.png']) {
    assert.throws(()=>describeFrame(chainRoot+path,summary),/Unknown/)
  }
  assert.equal(frame('c2s0p0-target.png').start,256)
  assert.deepEqual(frame('slot-2054.png').archives,[1])
  assert.deepEqual(frame('slot-2210.png').archives,[2])
  for (const name of ['c3s0p0-target.png','X-KL-c0s0p0.png','slot-1111.png']) {
    assert.throws(()=>frame(name),/Unknown/)
  }
})

test('每张四连图的四个选择对应原作业中四个不同槽，取整影响不跨过本次门槛', () => {
  let uniqueChange=0, accepted=0, pairs=0, ties=0
  const slots=new Set()
  for (const [job, rows] of Object.entries(scores)) {
    assert.equal(rows.length,96)
    summary.conditions.forEach(({id}, i)=>{
      const src=frame(job+'-'+id+'.png')
      for(let j=0;j<4;j++) {
        const r=compareTile(src,j,summary,scores)
        assert.equal(r.slot, i*128+j)
        slots.add(job+'/'+r.slot)
        const [a,b]=r.options
        for (const s of [a,b]) {
          assert.ok(s.distance<=s.next && s.first!==s.second)
          assert.ok(s.first>=0 && s.first<384 && s.second>=0 && s.second<384)
          assert.ok(['tie','out','in'].includes(s.status))
          if (s.status==='tie') assert.equal(s.distance,s.next)
          if (s.status==='in') assert.ok(s.distance<summary.radius)
        }
        assert.equal(a.status==='in',b.status==='in')
        if (a.status==='in') accepted++
        if (r.changed && !r.tied) uniqueChange++
        if (r.tied) ties++
        pairs++
      }
    })
  }
  assert.deepEqual([slots.size,pairs,uniqueChange,accepted,ties],[3456,3456,14,1,5])
})

test('两份内置示例随页面提供，按内容核对原图与内嵌字节', () => {
  const samplePaths = [galleryRoot+examples[0].name,chainRoot+'ddim100-0-final.png']
  assert.deepEqual(Object.keys(lookup.embedded).sort(),samplePaths.map(digest).sort())
  for (const path of samplePaths) {
    const url = lookup.embedded[digest(path)]
    const [mime,raw] = url.split(',')
    assert.equal(mime,'data:image/png;base64')
    assert.ok(Buffer.from(raw,'base64').equals(readFileSync('docs/public/'+path)))
  }
  assert.equal(lookup.embedded[digest(galleryRoot+examples[1].name)],undefined)
})

test('八组额外的现用素材对回实验自己的来源文件', () => {
  const selected = Object.keys(lookup.routes).filter(k=>/^labs\/(133|14[123]|15[0123])-/.test(k))
  assert.equal(selected.length,8)
  let positions=0
  for (const prefix of selected) {
    const note=lookup.routes[prefix].credit
    assert.ok(note.startsWith('/'+prefix))
    const content=readFileSync('docs/public'+note,'utf8')
    assert.match(content,/原创|本书|教学|独立/)
    const count=Object.values(lookup.index).flatMap(item=>item.paths).filter(name=>name.startsWith(prefix)).length
    assert.ok(count>0)
    positions+=count
  }
  assert.equal(positions,232)
})

test('三组免下载样例分别解释换位、并列和被接受但答错', () => {
  const [swap,tie,other]=examples.map(e=>compareTile(frame(e.name),e.tile,summary,scores))
  assert.equal(swap.slot,514)
  assert.deepEqual(swap.options.map(x=>[x.first,x.second,x.verdict]),
    [[221,240,'超出半径'],[240,221,'超出半径']])
  assert.equal(tie.slot,643)
  assert.ok(tie.options.every(x=>x.verdict==='并列，不接受'))
  assert.equal(other.slot,2)
  assert.ok(other.options.every(x=>x.verdict==='接受，条件不符'))
  for (const n of [-1,4,1.25,'1']) assert.throws(()=>compareTile(frame(examples[0].name),n,summary,scores))
})
