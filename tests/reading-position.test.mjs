import { test } from 'node:test'
import assert from 'node:assert/strict'
import {
  getReadingBookmarkKey, createReadingBookmarkSnapshot, readReadingBookmark, writeReadingBookmark
} from '../docs/.vitepress/theme/utils/readingBookmark.js'
import { describePosition, destination, normalizePosition, reopenAnswer, readingSection, linkedHeadingInset } from '../docs/.vitepress/theme/utils/readingPosition.js'

function heading(top, title, { hidden = false, height = 36 } = {}) {
  return {
    textContent: title,
    closest: selector => selector === 'details:not([open])' && hidden ? {} : null,
    getBoundingClientRect: () => ({ top, height })
  }
}

test('link landing and the section saved for the library use the same reading line', () => {
  for (const top of [123.5, 124.4375, 128]) {
    const link = heading(top, '新一节 \u200b')
    const headings = [heading(-200, '上一节'), link, heading(491, '下一节')]
    assert.equal(readingSection(headings, 915), '新一节')
    const block = article([['H2', 'new', top, 36]]).children[0]
    const position = describePosition(block, 128)
    assert.equal(position.heading, 'new')
    assert.equal(destination({ children: [block] }, { position }, 915, 510, 1800), 510)
  }
  assert.equal(readingSection([heading(128.5, '还没读到')], 915), '')
})

test('the active title and stored anchor agree after a fractional search landing', () => {
  // Observed at the prefix-choice heading after desktop navigation.
  for (const top of [128.359375, 128.484375, 128.5, 129]) {
    const label = readingSection([heading(20, '前文'), heading(top, '只换一张签')], 915)
    const page = article([['H2', 'context', 20, 35], ['H3', 'prefix-choice', top, 36]])
    const pos = describePosition(page.children[1], 128)
    if (top >= 128.5) {
      assert.equal(label, '前文')
      assert.equal(pos, null)
    } else {
      assert.equal(label, '只换一张签')
      assert.equal(pos.heading, 'prefix-choice')
      assert.equal(pos.fraction, 0)
      assert.equal(destination(page, { position: pos, scrollY: 512 }, 915, 512, 900), 512)
    }
  }
})

test('a focused search result cannot lock in a heading below the reading line', () => {
  for (const top of [153.890625, 128.359375, 120.5, 757.4, 0]) {
    const inset = linkedHeadingInset(top, 915)
    const alignedTop = top - Math.round(top - inset)
    assert.equal(readingSection([heading(8, '上一节'), heading(alignedTop, '当前标题')], 915), '当前标题')
    assert.equal(inset, top === 120.5 ? top : 124)
  }
  assert.equal(linkedHeadingInset(108, 160), 80)
})

test('short screens and closed answers do not advance the saved section', () => {
  const list = [heading(79, '已读到'), heading(80, '折叠中', { hidden: true }),
    heading(80, '没有高度', { height: 0 }), heading(81, '下一节')]
  assert.equal(readingSection(list, 160), '已读到')
  assert.equal(readingSection(list, 162), '下一节')
  assert.equal(readingSection([], 915), '')
})


function article(rows) {
  const children = rows.map(([tagName, id, top, height]) => ({
    tagName, id, getBoundingClientRect: () => ({ top, height })
  }))
  children.forEach((el, i) => {
    el.previousElementSibling = children[i-1]
    el.nextElementSibling = children[i+1]
  })
  return { children }
}

const original = article([['H2','lens',-200,40],['P','',-135,100],['PRE','',-20,100],['P','',103,100]])
const position = describePosition(original.children[3], 128)
const saved = createReadingBookmarkSnapshot({
  path:'/read',getTitle:()=>'光学',getSection:()=>'镜头',getScrollY:()=>500,
  getProgress:()=>30,getPosition:()=>position,now:()=>42
})

test('position follows the second paragraph in the same section as examples and line breaks change',()=>{
  assert.deepEqual(position,{heading:'lens',tag:'P',ordinal:1,fraction:0.25,gap:0})
  assert.equal(destination(original,saved,900,500,3500),500)
  const changed=article([['H2','lens',0,42],['P','',50,120],['DIV','',200,840],['P','',1060,240]])
  assert.equal(destination(changed,saved,900,0,3500),992)
  assert.equal(destination(changed,saved,180,0,3500),1030)
  assert.equal(destination(changed,saved,900,0,600),600)
})

test('a fourth-level exercise can supply the label while older paragraph positions keep their ordinals', () => {
  const page = article([
    ['H3','comparison',-720,36],['P','',-676,56],
    ['H4','paired-hits',-600,36],['P','',-558,420],
    ['H4','fresh-index',28,36],['P','',98,120]
  ])
  const headings = [
    heading(-720,'比较检索结果'), heading(-600,'两张表差 10 题'),
    heading(28,'换了一批卡'), heading(95,'未展开的解答',{ hidden:true })
  ]
  const label = readingSection(headings, 915)
  assert.equal(label, '换了一批卡')
  const landmark = describePosition(page.children.at(-1), 128)
  assert.deepEqual(landmark, { heading:'comparison', tag:'P', ordinal:2, fraction:0.25, gap:0 })
  const old = { scrollY:600, section:'比较检索结果', position:landmark }
  assert.equal(destination(page, old, 915, 600, 2000), 600)
  assert.equal(destination(page, { ...old, section:label }, 915, 600, 2000), 600)
})

test('a missing paragraph cannot jump across a heading, a missing heading falls back to pixels',()=>{
  const changed=article([['H2','lens',560,40],['P','',630,80],['H3','camera',750,44],['P','',820,80]])
  assert.equal(destination(changed,saved,860,80,1200),512)
  assert.equal(destination(article([]),saved,860,0,1200),500)
  assert.equal(destination(changed,{...saved,scrollY:0},860,0,1200),0)
  assert.equal(destination(null,saved,860,0,120),120)
})

test('margin and heading descriptors survive an exact round trip',()=>{
  const page=article([['H2','h',10,40],['P','',70,50]])
  const gap=describePosition(page.children[1],128)
  assert.equal(gap.gap,8)
  assert.equal(destination(page,{...saved,position:gap},900,210,900),210)
  assert.deepEqual(describePosition(page.children[0],30),{heading:'h',tag:'H2',ordinal:0,fraction:0.5,gap:0})
  assert.equal(describePosition(page.children[1],45),null)
  assert.equal(describePosition(null,128),null)
})

test('saved v1 pixel bookmarks stay readable, corrupt landmarks never become selectors',()=>{
  const key=getReadingBookmarkKey('/read')
  const data=new Map()
  const storage={setItem:(k,v)=>data.set(k,v),getItem:k=>data.get(k)}
  assert.ok(writeReadingBookmark(storage,saved))
  assert.deepEqual(readReadingBookmark(storage,'/read'),saved)
  const old={...saved}
  delete old.position
  data.set(key,JSON.stringify(old))
  const fallback=readReadingBookmark(storage,'/read')
  assert.equal(fallback.position,null)
  assert.equal(destination(original,fallback,860,0,2000),500)
  for(const invalid of [{tag:'p#unsafe'},{fraction:2},{fraction:null},{gap:Infinity},{heading:[]},{ordinal:-1},{ordinal:0.5}]){
    const bad={...position,...invalid}
    assert.equal(normalizePosition(bad),null)
    data.set(key,JSON.stringify({...saved,position:bad}))
    assert.equal(readReadingBookmark(storage,'/read',300).scrollY,300)
    assert.equal(readReadingBookmark(storage,'/read').position,null)
  }
  assert.equal(readReadingBookmark(storage,'/other'),null)
  assert.equal(readReadingBookmark(null,'/read'),null)
  assert.equal(writeReadingBookmark(null,saved),false)
})

test('a foreign path, invalid JSON and future records are ignored',()=>{
  for(const text of ['{',JSON.stringify({...saved,path:'/wrong'}),JSON.stringify({...saved,version:2})]){
    assert.equal(readReadingBookmark({getItem:()=>text},'/read'),null)
  }
})

function solutions(open, top, height) {
  const page=article([['H2','tasks',-640,36],['DETAILS','',-520,72],['DETAILS','',-420,1700]])
  page.children.slice(1).forEach((box,i)=>{
    box.open=open
    box.children=article([
      ['SUMMARY','',-405,36],['H3','steps',-260,44],
      ['P','',-155,85],['P','',top,height],['P','',top+height+16,40]
    ]).children
    const texts=['展开完整解答','计算步骤','先写出分母','只算有回答的题目 '+i,'再算一次']
    box.children.forEach((child,j)=>{ child.textContent=texts[j] })
  })
  return page
}

test('a solution restores only the selected panel and follows its inner paragraph across reflow',()=>{
  const pos=describePosition(solutions(true,103,100).children[2],128)
  assert.equal(pos.ordinal,1)
  assert.equal(pos.inside.index,3)
  assert.equal(pos.inside.fraction,0.25)
  assert.ok(!JSON.stringify(pos).includes('题目'))
  const storage=new Map()
  const adapter={setItem:(k,v)=>storage.set(k,v),getItem:k=>storage.get(k)}
  writeReadingBookmark(adapter,{...saved,position:pos})
  const record=readReadingBookmark(adapter,'/read')
  assert.deepEqual(record.position,pos)
  const changed=solutions(false,1200,240)
  const inner=reopenAnswer(changed,record)
  assert.equal(inner,changed.children[2].children[3])
  assert.equal(changed.children[1].open,false)
  assert.equal(changed.children[2].open,true)
  assert.equal(destination(changed,record,860,0,2500,inner),1132)
  changed.children[2].open=false
  assert.equal(destination(changed,record,860,0,2500,inner),destination(changed,record,860,0,2500))
  assert.equal(changed.children[2].open,false)
})

test('a summary, a closed solution or the space after it cannot cause an automatic reveal',()=>{
  const box=solutions(true,103,100).children[2]
  for (const y of [-398,-341,1284]) assert.equal(describePosition(box,y).inside,undefined)
  const gap=describePosition(box,212)
  assert.equal(gap.inside.gap,9)
  const changed=solutions(false,500,140)
  const record={...saved,position:gap}
  assert.equal(destination(changed,record,860,0,2000,reopenAnswer(changed,record)),521)
  box.open=false
  assert.equal(describePosition(box,128).inside,undefined)
})

test('old, edited, missing and malformed answers cannot open a neighboring solution',()=>{
  const pos=describePosition(solutions(true,103,100).children[2],128)
  const {inside,...outer}=pos
  const page=solutions(false,1200,240)
  for(const invalid of [{index:0},{index:2.5},{index:10001},{fraction:1.1},{stamp:'x'},{gap:-1}]){
    assert.deepEqual(normalizePosition({...pos,inside:{...inside,...invalid}}),outer)
  }
  for (const candidate of [outer,{...pos,ordinal:0},{...pos,ordinal:2},{...pos,heading:'gone'},
    {...pos,inside:{...inside,index:8}}]) {
    assert.equal(reopenAnswer(page,{...saved,position:candidate}),undefined)
  }
  assert.equal(reopenAnswer(page,{...saved,scrollY:0,position:pos}),undefined)
  page.children[2].children[2].textContent='重写的另一题'
  assert.equal(reopenAnswer(page,{...saved,position:pos}),undefined)
  assert.ok(page.children.slice(1).every(box=>!box.open))
})
