import {test} from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';
import {indexPath,fourStreams} from '../docs/.vitepress/theme/utils/hy4-paths.mjs';
const reference=JSON.parse(fs.readFileSync(new URL('../research/hunyuan-hy4-formal-v1/interactive-reference.json',import.meta.url)));
function equal(actual,expected){if(typeof expected==='number'){assert.ok(Math.abs(actual-expected)<1e-11,`${actual} != ${expected}`)}else if(Array.isArray(expected)){assert.equal(actual.length,expected.length);expected.forEach((x,i)=>equal(actual[i],x))}else if(expected&&typeof expected==='object'){assert.deepEqual(Object.keys(actual).sort(),Object.keys(expected).sort());for(const k of Object.keys(expected))equal(actual[k],expected[k])}else assert.equal(actual,expected)}
test('Hy4 record illustration: all96 configurations match independent reference',()=>{for(const row of reference.paths)equal(indexPath(row.input),row.expected)});
test('Hy4 four-stream illustration: all54 dynamic gate configurations match expanded equations',()=>{for(const row of reference.streams)equal(fourStreams(row.input),row.expected)});
test('Reuse keeps per-layer reads and current-query selection; valid prefix and sink invariants',()=>{
 const a=indexPath();assert.deepEqual(a.rows[0].selected,a.rows[1].selected);assert.notEqual(a.rows[0].output,a.rows[1].output);assert.notDeepEqual(a.rows[0].selected,indexPath({query:'box'}).rows[0].selected)
 for(const row of reference.paths){const x=indexPath(row.input);for(const layer of x.rows){assert.ok(layer.selected.every(j=>j<row.input.prefix));assert.equal(layer.selected.length,Math.min(row.input.k,row.input.prefix));assert.ok(Math.abs(layer.weights.reduce((s,v)=>s+v,0)+layer.sinkWeight-1)<1e-12)}assert.equal(x.mainKVLayers,6)}
 const tie=indexPath({query:'parcel',pattern:'full',k:3}).rows[5];assert.deepEqual(tie.selected,[2,4,5]);const lo=indexPath(),hi=indexPath({sink:2});assert.ok(hi.rows[0].sinkWeight>lo.rows[0].sinkWeight)
});
test('Independent sigmoid gates are not normalized; zero stream and identity bypass are retained',()=>{
 assert.ok(fourStreams({pre:'zero'}).readSum>1.9);assert.ok(fourStreams({pre:'open'}).readSum>3);assert.equal(fourStreams({input:'zero'}).output,0)
 for(const row of reference.streams){const r=fourStreams(row.input);r.x.forEach((v,i)=>assert.ok(Math.abs(r.after[i]-v-r.write[i]*r.update)<1e-12))}
});
test('Illustrations reject unsupported controls and return independent arrays',()=>{
 for(const arg of [{pattern:'__proto__'},{query:'constructor'},{k:0},{k:NaN},{prefix:7},{sink:Infinity}])assert.throws(()=>indexPath(arg));for(const arg of [{input:'__proto__'},{pre:'constructor'},{post:3},{scale:0}])assert.throws(()=>fourStreams(arg))
 const a=indexPath();a.rows[0].selected.push(99);assert.ok(!a.rows[1].selected.includes(99));assert.ok(!indexPath().rows[0].selected.includes(99));const b=fourStreams();b.x[0]=99;assert.equal(fourStreams().x[0],1)
});
