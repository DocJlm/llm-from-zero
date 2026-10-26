import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';
import {filterPrograms,fimLayout,moveFimCut,editDistance,editState,diffusionCost} from '../docs/.vitepress/theme/utils/seed-code-lab.mjs'
const fixture=JSON.parse(fs.readFileSync(new URL('../docs/.vitepress/theme/data/seed-code-lab.json',import.meta.url),'utf8'))
const report=JSON.parse(fs.readFileSync(new URL('../labs/34-data-pipeline/seed-code-companion-v1/results/reference-v2/report.json',import.meta.url),'utf8'))
test('four frontend strategies agree with independently checked Python reference',()=>{
 for(const [mode,key] of [['style','style_ge7'],['all','all'],['oracle','contract_oracle'],['hash','matched_hash_sample']])for(const split of ['all','train','validation','test']){
  const x=filterPrograms(fixture.rows,{mode,split}),y=split==='all'?report.strategies[key].all:report.strategies[key].splits[split]
  assert.equal(x.total,y.total);assert.equal(x.kept,y.retained);assert.equal(x.correct,y.retained_correct);assert.equal(x.wrong,y.retained_wrong);assert.equal(x.droppedCorrect,y.dropped_correct);assert.equal(x.covered,y.groups_with_correct_retained);assert.equal(x.groups,y.groups_total);assert.equal(x.ratio,y.correct_fraction_retained)
 }
})
test('all thresholds preserve denominators and match sample quantities within each split',()=>{
 for(let threshold=0;threshold<=10;threshold++)for(const split of ['all','train','validation','test']){
  const a=filterPrograms(fixture.rows,{threshold,split}),b=filterPrograms(fixture.rows,{threshold,split,mode:'hash'});assert.equal(a.kept,b.kept);assert.equal(a.total,b.total);assert.equal(a.correct+a.wrong,a.kept)
  if(threshold===10){assert.equal(a.kept,0);assert.equal(a.ratio,null);assert.equal(b.ratio,null)}
 }
 assert.equal(filterPrograms(fixture.rows,{threshold:5}).kept,352);assert.equal(filterPrograms(fixture.rows,{threshold:9}).kept,176)
})
test('character FIM reconstructs every split including Unicode and empty pieces',()=>{
 for(const text of ['return price * count\n','温度 = temperature + 1\n','A🙂温度'])for(let i=0;i<=Array.from(text).length;i++)for(let j=i;j<=Array.from(text).length;j++){
  const x=fimLayout(text,i,j);assert.equal(x.prefix+x.middle+x.suffix,text);assert.equal(x.middle,Array.from(text).slice(i,j).join(''));assert.ok(x.prompt.endsWith('<[fim-middle]>'))
 }
 assert.equal(fimLayout('return price * count\n',9,11).middle,'ic');assert.equal(fimLayout('温度 = temperature + 1\n',9,11).middle,'er')
})
test('edit count and endpoint distance diverge; cost includes fixed overhead',()=>{
 for(const kind of ['insert','replace']){assert.equal(editState(kind,1).distance,1);assert.equal(editState(kind,2).distance,0);assert.equal(editState(kind,2).operations,2)}
 assert.equal(editDistance('kitten','sitting'),3);assert.equal(editDistance('🙂x','🙂y'),1)
 assert.equal(diffusionCost().total,50);assert.equal(diffusionCost({rounds:8,ms:5}).total,178)
 for(const block of [16,32,64])for(let rounds=1;rounds<=12;rounds++)for(let ms=1;ms<=8;ms++){const x=diffusionCost({block,rounds,ms});assert.equal(x.total,x.generation+18);assert.equal(x.predicted,128*rounds);assert.equal(x.final,128);assert.equal(x.measured,false)}
})
test('moving either FIM cut replaces both bounds atomically with a valid interval',()=>{
 let checked=0
 for(let start=0;start<=21;start++)for(let end=start;end<=21;end++)for(let value=0;value<=21;value++)for(const which of ['start','end']){
  const b=moveFimCut({start,end},which,value,21);assert.ok(b.start<=b.end);assert.ok(b.start>=0&&b.end<=21);assert.equal(b[which],value);assert.doesNotThrow(()=>fimLayout('return price * count\n',b.start,b.end));checked++
 }
 assert.equal(checked,11132);assert.deepEqual(moveFimCut({start:9,end:11},'end',0,21),{start:0,end:0});assert.throws(()=>moveFimCut({start:0,end:1},'x',0,21))
})
test('invalid control states are rejected instead of silently clamped',()=>{
 for(const threshold of [-1,11,NaN,7.5])assert.throws(()=>filterPrograms(fixture.rows,{threshold}))
 assert.throws(()=>filterPrograms(fixture.rows,{mode:'unknown'}));assert.throws(()=>filterPrograms(fixture.rows,{split:'unknown'}));assert.throws(()=>filterPrograms([]))
 assert.throws(()=>fimLayout('ab',2,1));assert.throws(()=>fimLayout('ab',0,3));assert.throws(()=>editState('insert',3));assert.throws(()=>editState('none',0));assert.throws(()=>diffusionCost({block:0}));assert.throws(()=>diffusionCost({rounds:0}));assert.throws(()=>diffusionCost({ms:NaN}))
})
