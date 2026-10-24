import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import crypto from 'node:crypto'
import {faithfulCase,cardPixels,draftRound,DRAFT_MASK,TARGET_MASK} from '../docs/.vitepress/theme/utils/ocr-faithfulness.mjs'
const reference=JSON.parse(fs.readFileSync(new URL('../research/hunyuan-ocr-formal-v1/interactive-reference.json',import.meta.url),'utf8'))
test('288 card cases agree with independent equations, cell fields and original glyph pixels',()=>{
 assert.equal(reference.card_cases.length,288)
 for(const row of reference.card_cases){
  const got=faithfulCase(row.controls);assert.deepEqual(got,row.expected)
  const pixels=cardPixels(got.truth);assert.equal(pixels.length,row.pixelCount);assert.equal(crypto.createHash('sha256').update(JSON.stringify(pixels)).digest('hex'),row.pixelSHA256)
 }
})
test('a familiar word can have high character similarity while one cell is wrong',()=>{
 const r=faithfulCase();assert.equal(r.distance,1);assert.equal(r.correct,5);assert.equal(r.present,5);assert.ok(r.characterScore>.97)
})
test('presence ignores positions and cannot certify flattened output format',()=>{
 const swapped=faithfulCase({mutation:'normal',index:0,response:'swap'});assert.equal(swapped.present,6);assert.equal(swapped.correct,4)
 const bag=faithfulCase({response:'bag'});assert.equal(bag.present,6);assert.equal(bag.format,false);assert.equal(bag.correct,0)
})
test('one repeated value can satisfy two presence checks while a cell is omitted',()=>{
 const r=faithfulCase({mutation:'repeat',index:0,response:'dedup'});assert.equal(r.present,6);assert.equal(r.correct,5)
})
test('no-text has no presence denominator and empty output is not the blank protocol',()=>{
 const correct=faithfulCase({mutation:'empty',response:'copy'});assert.equal(correct.visible,0);assert.equal(correct.correct,6)
 const empty=faithfulCase({mutation:'empty',response:'empty'});assert.equal(empty.visible,0);assert.equal(empty.format,false);assert.equal(empty.correct,0);assert.ok(Number.isFinite(empty.characterScore))
})
test('36 draft rounds agree with independent prefix confirmation and pause arithmetic',()=>{
 assert.equal(reference.draft_cases.length,36)
 for(const row of reference.draft_cases)assert.deepEqual(draftRound(row.controls),row.expected)
})
test('unconfirmed EOS cannot end the answer; confirmed EOS ends at its first occurrence',()=>{
 const rejected=draftRound({scenario:'unconfirmed'});assert.deepEqual(rejected.committed,['A']);assert.equal(rejected.pending,'B');assert.equal(rejected.finished,false)
 const accepted=draftRound({scenario:'confirmed'});assert.deepEqual(accepted.committed,['A','B','EOS']);assert.equal(accepted.pending,null);assert.equal(accepted.discarded,1)
})
test('zero pause performs no verification; mid-block pause crops and keeps a pending choice',()=>{
 const zero=draftRound({scenario:'all',pause:0});assert.equal(zero.verified,0);assert.equal(zero.pending,'A')
 const one=draftRound({scenario:'all',pause:1});assert.equal(one.kvAdded,1);assert.equal(one.pending,'B');assert.equal(one.discarded,3);assert.equal(one.uniformSlots,2)
})
test('draft block is bidirectional while target remains causal, and invalid controls reject',()=>{
 assert.deepEqual(DRAFT_MASK,reference.draft_mask);assert.deepEqual(TARGET_MASK,reference.target_mask)
 assert.throws(()=>faithfulCase({index:6}));assert.throws(()=>faithfulCase({response:'unknown'}));assert.throws(()=>draftRound({pause:-1}));assert.throws(()=>draftRound({scenario:'unknown'}))
})
