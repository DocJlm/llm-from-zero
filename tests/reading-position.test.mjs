import { test } from 'node:test'
import assert from 'node:assert/strict'
import {
  getReadingBookmarkKey, createReadingBookmarkSnapshot, readReadingBookmark, writeReadingBookmark
} from '../docs/.vitepress/theme/utils/readingBookmark.js'
import { describePosition, destination, normalizePosition } from '../docs/.vitepress/theme/utils/readingPosition.js'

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
