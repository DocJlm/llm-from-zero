import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';
import {scalarTrace,imageTokenBudget} from '../docs/.vitepress/theme/utils/minimax01.mjs';
const refs=JSON.parse(fs.readFileSync(new URL('./fixtures/minimax01-ui.json',import.meta.url),'utf8'));
test('MiniMax scalar blocks match independent Fraction prefix sums at60settings/240positions',()=>{
  assert.equal(refs.scalar.length,60);for(const r of refs.scalar)assert.deepEqual(scalarTrace(r.preset,r.decay,r.block),r.rows);
});
test('MiniMax image budget matches40 independently packed feature grids',()=>{
  assert.equal(refs.images.length,40);for(const r of refs.images)assert.deepEqual(imageTokenBudget(r.width,r.height),r);
});
test('MiniMax calculators reject incomplete,nonfinite and invalid inputs',()=>{
  for(const x of ['',NaN,Infinity,-1,1.1])assert.throws(()=>scalarTrace('hand',x,2),RangeError);
  for(const x of [0,5,1.5,true])assert.throws(()=>scalarTrace('hand',.5,x),RangeError);
  assert.throws(()=>scalarTrace('missing'),RangeError);
  for(const [w,h] of [[0,336],[336,0],['',336],[336,''],[13,14],[4097,14],[14,NaN],[Infinity,14],[14,14.5]])assert.throws(()=>imageTokenBudget(w,h),RangeError);
});
