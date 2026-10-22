import test from 'node:test'
import assert from 'node:assert/strict'
import {reuse} from '../docs/.vitepress/theme/utils/index-reuse.mjs'
test('all-full illustration matches each layer own selection',()=>{const s=reuse('FFFFFFFF');assert.equal(s.full,8);assert.equal(s.maxError,0)})
test('paired sets permit four index computations with unchanged local outputs',()=>{const s=reuse('FSFSFSFS');assert.equal(s.full,4);assert.equal(s.changed,0);assert.deepEqual(s.rows.map(x=>x.anchor),[0,0,2,2,4,4,6,6])})
test('quarter pattern changes four local outputs despite using same layer weights',()=>{const s=reuse('FSSSFSSS');assert.equal(s.full,2);assert.equal(s.changed,4);assert.ok(s.maxError>.5);assert.deepEqual(s.rows.map(x=>x.anchor),[0,0,0,0,4,4,4,4])})
test('initial shared layer and malformed patterns are rejected',()=>{for(const p of ['SFFFFFFF','FFF','FFFFFFFFF','FFXFFFFF'])assert.throws(()=>reuse(p))})
